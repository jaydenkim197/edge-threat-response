"""Score fixed-camera hand-possession alerts against independently inspected frames."""
from __future__ import annotations

import argparse
import csv
import json
import math
from pathlib import Path

from edge_threat_response.detection_evaluation import iou
from edge_threat_response.domain import BBox, FrameStatus
from edge_threat_response.evaluation import (
    Alert, Interval, MatchingPolicy, Recording, TruthEvent, file_sha256, read_json, score_recording,
)
from edge_threat_response.replay import load_detection_replay


def load_evidence(document, supplements):
    rows = list(document["evidence"])
    for supplement in supplements:
        extra = read_json(supplement)
        if any(extra[key] != document[key] for key in ("source_id", "video_sha256")):
            raise ValueError("Supplement refers to a different recording")
        rows.extend(extra["evidence"])
    evidence = {}
    dimensions = BBox(0, 0, document["width"], document["height"])
    event_intervals = {row["event_id"]: Interval(row["start_s"], row["end_s"]) for row in document["events"]}
    for row in rows:
        index = row["frame_index"]
        event_id = row["event_id"]
        key = event_id, index
        visibility = row.get("visibility", "visible")
        if (key in evidence or type(index) is not int or not 0 <= index < document["frames"]
                or abs(row["timestamp_s"] - index / document["fps"]) > .001
                or not event_intervals[event_id].contains(row["timestamp_s"])
                or visibility not in {"visible", "not_visible", "ambiguous"}):
            raise ValueError(f"Invalid or duplicate evidence annotation {key}")
        boxes = ()
        if visibility == "visible":
            boxes = tuple(BBox(*row[f"{label}_bbox_xyxy"]) for label in ("knife", "person"))
            if any(not dimensions.contains((box.x_min, box.y_min)) or not dimensions.contains((box.x_max, box.y_max)) for box in boxes):
                raise ValueError(f"Evidence box is outside the original image: {key}")
        evidence[key] = visibility, boxes
    return evidence


def load_run(truth, runtime_dir, replay_dir, selected_modes):
    runtime_dir, replay_dir = Path(runtime_dir), Path(replay_dir)
    input_path = runtime_dir / "detections.jsonl"
    raw_summary = read_json(runtime_dir / "summary.json")
    if not selected_modes:
        selected_modes = (raw_summary.get("mode"),)
        if selected_modes[0] not in {"B0", "B1", "B2", "B3", "B5"}:
            raise ValueError(f"No supported runtime alert policy in {runtime_dir}")
    detections_hash = file_sha256(input_path)
    if (raw_summary["detections_sha256"] != detections_hash
            or raw_summary["provenance"]["input"]["sha256"] != truth["video_sha256"]):
        raise ValueError("Run detections or video fail provenance verification")
    frames = load_detection_replay(input_path)
    slots = [math.floor(math.nextafter(frame.timestamp_s * 4, math.inf)) for frame in frames]
    if (len(frames) != raw_summary["frame_count"] or slots != list(range(math.ceil(truth["duration_s"] * 4)))
            or frames[0].timestamp_s != 0
            or frames[-1].timestamp_s < truth["duration_s"] - .3
            or raw_summary["provenance"]["sampling"]["sample_hz"] != 4
            or any(frame.source_id != truth["source_id"] or frame.status is not FrameStatus.VALID for frame in frames)):
        raise ValueError("Run requires the complete, valid 4 Hz comparison timeline")
    by_frame = {frame.frame_index: frame for frame in frames}
    modes, paced_lags = {}, {}
    provenance = {"detector_config_sha256": raw_summary["provenance"]["detector_config"]["sha256"],
                  "detections_sha256": detections_hash, "weights": raw_summary["provenance"]["weights"], "modes": {}}
    for mode in selected_modes:
        summary = read_json(replay_dir / mode / "summary.json")
        events_path = replay_dir / mode / "events.jsonl"
        events = [json.loads(line) for line in events_path.read_text(encoding="utf-8").splitlines()] if events_path.is_file() else []
        if (summary["input_sha256"] != detections_hash or summary["frame_count"] != len(frames)
                or summary["event_count"] != len(events) or summary["mode"] != mode or summary["action_error_count"]):
            raise ValueError(f"Replay provenance or action failure: {replay_dir}/{mode}")
        config = Path(summary["config"])
        if file_sha256(config) != summary["config_sha256"]:
            raise ValueError("Replay configuration changed")
        knife_threshold = read_json(config)["confidence"]["knife"]
        alerts = []
        for row in events:
            frame = by_frame[row["frame_index"]]
            if (row["source_id"] != frame.source_id or row["timestamp_s"] != frame.timestamp_s
                    or row["state"] != "CONFIRMED" or row["policy"] != mode
                    or any(row[key] != summary[key] for key in ("run_id", "config_id", "model_version"))):
                raise ValueError("Event is inconsistent with its sampled frame and replay")
            knife = person = None
            if mode in {"B0", "B1"}:
                # Knife-only policies notify on a global frame signal. Use the leading current knife as evidence.
                knives = [d for d in frame.detections if d.label == "knife" and d.confidence >= knife_threshold]
                knife = max(knives, key=lambda detection: detection.confidence).bbox if knives else None
            else:
                pair = row["selected_association"]
                if pair is not None and pair["associated"]:
                    knife = BBox(*pair["knife"]["bbox_xyxy"])
                    person = BBox(*pair["person"]["bbox_xyxy"])
                    if not all(item in [d.to_dict() for d in frame.detections] for item in (pair["knife"], pair["person"])):
                        raise ValueError("Event evidence is absent from the detection data")
            alerts.append(Alert(row["event_id"], row["timestamp_s"], frame.frame_index, knife, person))
        modes[mode] = tuple(alerts)
        provenance["modes"][mode] = {"pipeline_sha256": summary["config_sha256"],
                                      "events_sha256": file_sha256(events_path) if events_path.is_file() else None}
        if (raw_summary.get("mode") == mode and raw_summary.get("file_playback_1x")
                and raw_summary["provenance"]["pipeline_config"]["sha256"] == summary["config_sha256"]):
            paced_path = runtime_dir / "events.jsonl"
            paced = [json.loads(line) for line in paced_path.read_text(encoding="utf-8").splitlines()] if paced_path.exists() else []
            identity = lambda row: {key: value for key, value in row.items() if not key.startswith("snapshot_")}
            if list(map(identity, paced)) != list(map(identity, events)) or raw_summary["action_error_count"]:
                raise ValueError(f"Paced event stream does not match replay: {runtime_dir}")
            latency_path = runtime_dir / "latency.jsonl"
            latency = [json.loads(line) for line in latency_path.read_text(encoding="utf-8").splitlines()]
            if [(row["frame_index"], row["timestamp_s"]) for row in latency] != [(f.frame_index, f.timestamp_s) for f in frames]:
                raise ValueError(f"Paced latency is not aligned to detection frames: {runtime_dir}")
            by_output = {row["frame_index"]: row["source_due_to_output_ms"] / 1000 for row in latency}
            if any(not isinstance(lag, (int, float)) or not math.isfinite(lag) or lag < 0 for lag in by_output.values()):
                raise ValueError("Invalid paced output latency")
            paced_lags[mode] = {row["event_id"]: by_output[row["frame_index"]] for row in paced}
            provenance["modes"][mode]["paced_latency_sha256"] = file_sha256(latency_path)
    return tuple((f.frame_index, f.timestamp_s) for f in frames), modes, provenance, paced_lags


def evaluate(args):
    truth = read_json(args.truth)
    if (truth.get("schema_version") != 1 or not truth.get("events")
            or any(type(truth[key]) is not int or truth[key] <= 0 for key in ("width", "height", "frames"))
            or type(truth["fps"]) not in (int, float) or not math.isfinite(truth["fps"]) or truth["fps"] <= 0
            or abs(truth["duration_s"] - truth["frames"] / truth["fps"]) > .001):
        raise ValueError("Expected the annotated P430 recording and nonempty event ground truth")
    evidence = load_evidence(truth, args.supplement)
    policy = MatchingPolicy.load(args.policy)
    thresholds = read_json(args.policy)["evidence_iou"]
    if any(type(thresholds[label]) not in (int, float) or not 0 < thresholds[label] <= 1 for label in ("knife", "person")):
        raise ValueError("Evidence IoU thresholds must be in (0,1]")
    events = tuple(TruthEvent(row["event_id"], Interval(row["start_s"], row["end_s"])) for row in truth["events"])
    ignore = tuple(Interval(start / truth["fps"], end / truth["fps"]) for start, end in truth["ignored_title_frames"])
    intervals = sorted([*(event.interval for event in events), *ignore], key=lambda item: item.start_s)
    if (len({event.event_id for event in events}) != len(events)
            or intervals[0].start_s < 0 or intervals[-1].end_s > truth["duration_s"]
            or any(previous.end_s > current.start_s for previous, current in zip(intervals, intervals[1:]))):
        raise ValueError("Event or excluded title intervals overlap or exceed the video bounds")
    recording = Recording(truth["source_id"], truth["source_id"], truth["source_id"], "pilot", "mixed",
                          Interval(0, truth["duration_s"]), events, ignore)
    reports, review = {}, {}
    source_timeline = None
    pipeline_identity = None
    weight_identity = None
    selected_modes = () if args.modes == "runtime" else tuple(args.modes.split(","))
    if len(set(selected_modes)) != len(selected_modes) or not set(selected_modes) <= {"B0", "B1", "B2", "B3", "B5"}:
        raise ValueError("Expected distinct modes selected from B0,B1,B2,B3,B5")
    for variant_id, runtime_dir, replay_dir in args.run:
        if variant_id in reports:
            raise ValueError("Duplicate comparison variant")
        timeline, modes, provenance, paced_lags = load_run(truth, runtime_dir, replay_dir, selected_modes)
        if source_timeline is not None and timeline != source_timeline:
            raise ValueError("Comparison variants have different frame indices or timestamps")
        source_timeline = timeline
        configs = {item["pipeline_sha256"] for item in provenance["modes"].values()}
        if len(configs) != 1 or (pipeline_identity is not None and configs != pipeline_identity and not args.compare_deployments):
            raise ValueError("Comparison variants do not share the same pipeline configuration")
        pipeline_identity = configs
        weights = {part["component_id"]: part["sha256"] for part in provenance["weights"]}
        if weight_identity is not None and weights != weight_identity and not args.compare_deployments:
            raise ValueError("Comparison variants used different weights")
        weight_identity = weights
        results = {}
        for mode, alerts in modes.items():
            def spatial_match(event, alert):
                if alert.knife is None or (mode in {"B2", "B3", "B5"} and alert.person is None):
                    return False
                key = event.event_id, alert.frame_index
                if key not in evidence:
                    review[key] = {"event_id": event.event_id, "frame_index": alert.frame_index, "timestamp_s": alert.timestamp_s}
                    return None
                visibility, boxes = evidence[key]
                if visibility != "visible":
                    return False if visibility == "not_visible" else None
                return iou(alert.knife, boxes[0]) >= thresholds["knife"] and (
                    alert.person is None or iou(alert.person, boxes[1]) >= thresholds["person"])

            result = score_recording(recording, alerts, policy, spatial_match=spatial_match)
            if mode in paced_lags:
                lags = paced_lags[mode]
                for match in result["matches"]:
                    lag = lags[match["prediction_event_id"]]
                    match["source_due_to_output_s"] = lag
                    match["visible_start_to_paced_output_s"] = match["event_start_to_confirmation_s"] + lag
                timely = {match["truth_event_id"] for match in result["matches"]
                          if 0 <= match["visible_start_to_paced_output_s"] <= 2.0 + 1e-9}
                starts = {event.event_id: event.interval.start_s for event in events}
                possible = {event_id for alert in result["unverified_alerts"] for event_id in alert["possible_truth_event_ids"]
                            if 0 <= alert["timestamp_s"] - starts[event_id] + lags[alert["prediction_event_id"]] <= 2.0 + 1e-9}
                lower, upper = len(timely) / result["truth_events"], len(timely | possible) / result["truth_events"]
                result["paced_timely_events"] = len(timely)
                result["metrics"].update(paced_recall_at_2s=lower if lower == upper else None,
                                         paced_recall_at_2s_lower=lower, paced_recall_at_2s_upper=upper)
            results[mode] = result
        reports[variant_id] = {"provenance": provenance, "scores": results}
    return reports, sorted(review.values(), key=lambda row: row["frame_index"]), truth


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--truth", required=True, type=Path)
    parser.add_argument("--policy", required=True, type=Path)
    parser.add_argument("--run", nargs=3, metavar=("ID", "RUNTIME_DIR", "REPLAY_DIR"), action="append", required=True)
    parser.add_argument("--supplement", type=Path, action="append", default=[])
    parser.add_argument("--modes", default="B0,B1,B2,B3", help="Comma-separated replay modes, or 'runtime' for each run's live mode.")
    parser.add_argument("--compare-deployments", action="store_true", help="Allow explicit A or pipeline changes across input variants.")
    parser.add_argument("--output-dir", required=True, type=Path)
    args = parser.parse_args()
    reports, review, truth = evaluate(args)
    args.output_dir.mkdir(parents=True)
    output = {"schema_version": 1, "scope": "exploratory edited P430 capture, single-session and independently annotated visible evidence",
              "truth_sha256": file_sha256(args.truth), "policy_sha256": file_sha256(args.policy),
              "supplement_sha256": [file_sha256(path) for path in args.supplement],
              "comparison_scope": "deployment variants" if args.compare_deployments else "fixed pipeline and weights",
              "variants": reports}
    for name, data in (("evaluation.json", output), ("review-needed.json", {"source_id": truth["source_id"],
                       "video_sha256": truth["video_sha256"], "frames": review})):
        (args.output_dir / name).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    rows = []
    for variant, result in reports.items():
        for mode, score in result["scores"].items():
            metrics = score["metrics"]
            rows.append({"variant": variant, "mode": mode, **{key: score[key] for key in (
                "truth_events", "timely_events", "late_events", "tp", "fp", "fn", "total_evaluable_alerts",
                "false_alerts_exact", "duplicate_alerts", "background_false_alerts", "wrong_evidence_alerts", "ignored_alerts", "scored_duration_s")},
                "unverified_alerts": len(score["unverified_alerts"]), "paced_timely_events": score.get("paced_timely_events"),
                "paced_recall_at_2s": metrics.get("paced_recall_at_2s"), **{key: metrics[key] for key in (
                    "recall_at_2s", "recall_at_2s_lower", "recall_at_2s_upper", "event_precision",
                    "event_precision_lower", "event_precision_upper", "false_alerts_per_scored_hour")}})
    with (args.output_dir / "comparison.csv").open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(json.dumps({"comparison": rows, "spatial_review_frames_needed": len(review)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
