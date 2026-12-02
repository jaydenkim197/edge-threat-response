"""Replay two B5 policies at audited edits without changing the stored detections."""

from __future__ import annotations

import argparse
from collections import Counter
from dataclasses import replace
import csv
import json
import math
from pathlib import Path

from evaluate_cctv_events import load_evidence

from edge_threat_response.config import load_pipeline_config
from edge_threat_response.detection_evaluation import iou
from edge_threat_response.domain import AblationMode, FrameStatus
from edge_threat_response.evaluation import (
    Alert, Interval, MatchingPolicy, Recording, TruthEvent, file_sha256, read_json, score_recording,
)
from edge_threat_response.pipeline import ThreatPipeline
from edge_threat_response.replay import load_detection_replay, write_jsonl


def load_input(truth, run_dir):
    path = run_dir / "detections.jsonl"
    summary = read_json(run_dir / "summary.json")
    provenance = summary["provenance"]
    frames = load_detection_replay(path)
    actual = file_sha256(path)
    slots = [math.floor(math.nextafter(frame.timestamp_s * 4, math.inf)) for frame in frames]
    if (
        actual != summary["detections_sha256"]
        or provenance["input"]["sha256"] != truth["video_sha256"]
        or provenance["sampling"]["sample_hz"] != 4
        or slots != list(range(math.ceil(truth["duration_s"] * 4)))
        or len(frames) != summary["frame_count"]
        or any(
            f.source_id != truth["source_id"] or f.status is not FrameStatus.VALID
            or not 0 <= f.frame_index < truth["frames"]
            or abs(f.timestamp_s - f.frame_index / truth["fps"]) > .002
            for f in frames
        )
    ):
        raise ValueError("Expected the complete archived 4 Hz timeline bound to the reviewed edit.")
    return frames, actual, provenance


def sequence_ranges(truth, plan):
    if plan["schema_version"] != 1 or any(plan[key] != truth[key] for key in ("source_id", "video_sha256")):
        raise ValueError("Boundary plan refers to a different recording.")
    cuts = plan["cuts"]
    starts = [row["frame_index"] for row in cuts]
    if (
        any(type(index) is not int or not 0 < index < truth["frames"] for index in starts)
        or starts != sorted(set(starts))
        or any(not row["reason"].strip() for row in cuts)
        or not {end for _, end in truth["ignored_title_frames"]} <= set(starts)
    ):
        raise ValueError("Cuts must be ordered, justified, and include each existing post-title start.")
    bounds = [0, *starts, truth["frames"]]
    return tuple(zip(bounds, bounds[1:]))


def truth_views(truth, ranges):
    fps = truth["fps"]
    original_events, split_events, crosswalk = [], [], []
    for row in truth["events"]:
        event_id = row["event_id"]
        start, end = row["start_frame"], row["end_frame_exclusive"]
        if (
            type(start) is not int or type(end) is not int or not 0 <= start < end <= truth["frames"]
            or abs(row["start_s"] - start / fps) > .001 or abs(row["end_s"] - end / fps) > .001
        ):
            raise ValueError(f"Frozen truth frame bounds differ from its time bounds for {event_id}")
        original_events.append(TruthEvent(event_id, Interval(row["start_s"], row["end_s"])))
        fragments = [(first, max(start, first), min(end, last)) for first, last in ranges if start < last and first < end]
        if sum(right - left for _, left, right in fragments) != end - start:
            raise ValueError(f"Sequence partition lost truth exposure for {event_id}")
        for sequence, left, right in fragments:
            fragment_id = event_id if len(fragments) == 1 else f"{event_id}@F{sequence}"
            split_events.append(TruthEvent(fragment_id, Interval(left / fps, right / fps)))
            crosswalk.append({
                "event_id": fragment_id, "original_event_id": event_id, "sequence_start_frame": sequence,
                "first_frame": left, "end_frame_exclusive": right, "start_clipped_by_cut": left > start,
            })
    if not original_events or len({event.event_id for event in original_events}) != len(original_events):
        raise ValueError("Expected nonempty, unique archived truth events.")
    return {"archived-event-linkage": tuple(original_events), "sequence-visible": tuple(split_events)}, crosswalk


def run_policy(frames, ranges, config, destination):
    counts = Counter()
    decisions, alerts, events = [], [], []
    for start, end in ranges:
        pipe = ThreatPipeline(config)
        for frame in frames:
            if not start <= frame.frame_index < end:
                continue
            current = pipe.process(replace(frame, source_id=f"{frame.source_id}-F{start}"))
            if not counts[start] and current.transition.before.value != "CLEAR":
                raise ValueError("Sequence startup retained pre-cut state.")
            if current.action_errors:
                raise ValueError(f"Replay action failed at frame {frame.frame_index}.")
            counts[start] += 1
            decisions.append(current.to_dict())
            if current.event is not None:
                association = current.event.selected_association
                if association is None or association.person is None or not association.associated:
                    raise ValueError("B5 alert lacks an observed associated pair.")
                alerts.append(Alert(current.event.event_id, frame.timestamp_s, frame.frame_index,
                                    association.knife.bbox, association.person.bbox))
                events.append(current.event.to_dict())
    if [row["frame_index"] for row in decisions] != [frame.frame_index for frame in frames]:
        raise ValueError("Replay changed or omitted a sample index.")
    write_jsonl(destination / "frames.jsonl", decisions)
    write_jsonl(destination / "events.jsonl", events)
    return tuple(alerts), {str(start): counts[start] for start, _ in ranges}


def compare(args):
    truth = read_json(args.truth)
    frames, input_hash, provenance = load_input(truth, args.runtime)
    ranges = sequence_ranges(truth, read_json(args.boundaries))
    views, crosswalk = truth_views(truth, ranges)
    original_by_fragment = {row["event_id"]: row["original_event_id"] for row in crosswalk}
    evidence = load_evidence(truth, args.supplement)
    policy = MatchingPolicy.load(args.policy)
    thresholds = read_json(args.policy)["evidence_iou"]
    if policy.early_tolerance_s != 0 or policy.late_tolerance_s != 0:
        raise ValueError("A tolerance beyond an episode could match across an edit boundary.")
    if any(not 0 < thresholds[label] <= 1 for label in ("knife", "person")):
        raise ValueError("Evidence IoU thresholds must be in (0,1].")
    ignore = tuple(Interval(start / truth["fps"], end / truth["fps"]) for start, end in truth["ignored_title_frames"])
    source_id = truth["source_id"]
    output = {
        "schema_version": 1, "scope": "same-session edited development regression, offline decisions only",
        "archived_event_linkage": "Diagnostic scored with unchanged archived event IDs. Cross-cut matches or duplicates assume archived linkage.",
        "sequence_visible": "One evaluated visible episode per sequence. A fragment already visible after a cut times from sequence entry.",
        "input_detections_sha256": input_hash, "video_sha256": truth["video_sha256"],
        "truth_sha256": file_sha256(args.truth), "boundary_plan_sha256": file_sha256(args.boundaries),
        "policy_sha256": file_sha256(args.policy), "supplement_sha256": [file_sha256(path) for path in args.supplement],
        "detector_config_sha256": provenance["detector_config"]["sha256"], "weights": provenance["weights"],
        "sequence_ranges_frames": ranges, "truth_crosswalk": crosswalk, "variants": {},
    }
    review = {}

    def spatial_match(event, alert):
        original_id = original_by_fragment.get(event.event_id, event.event_id)
        key = original_id, alert.frame_index
        if key not in evidence:
            review[key] = {"event_id": original_id, "frame_index": alert.frame_index, "timestamp_s": alert.timestamp_s}
            return None
        visibility, boxes = evidence[key]
        if visibility != "visible":
            return False if visibility == "not_visible" else None
        return iou(alert.knife, boxes[0]) >= thresholds["knife"] and iou(alert.person, boxes[1]) >= thresholds["person"]

    rows = []
    args.output_dir.mkdir(parents=True, exist_ok=False)
    for name, path in (("pickup", args.pickup), ("unknown-history", args.unknown_history)):
        config = load_pipeline_config(path)
        if config.mode is not AblationMode.B5:
            raise ValueError("Both replay configurations must be B5.")
        destination = args.output_dir / name
        alerts, counts = run_policy(frames, ranges, config, destination)
        variant = {"config_sha256": file_sha256(path), "slots_per_sequence": counts,
                   "alerts_sha256": file_sha256(destination / "events.jsonl"), "scores": {}}
        output["variants"][name] = variant
        for view, events in views.items():
            recording = Recording(source_id, source_id, source_id, "development", "mixed",
                                  Interval(0, truth["duration_s"]), events, ignore)
            score = score_recording(recording, alerts, policy, spatial_match=spatial_match)
            variant["scores"][view] = score
            rows.append({"variant": name, "view": view, **{key: score[key] for key in (
                "truth_events", "tp", "fp", "fn", "timely_events", "duplicate_alerts", "background_false_alerts",
                "wrong_evidence_alerts", "total_evaluable_alerts", "scored_duration_s",
            )}, "unverified_alerts": len(score["unverified_alerts"]), **{key: score["metrics"][key] for key in (
                "recall_at_2s", "recall_at_2s_lower", "recall_at_2s_upper", "event_precision",
                "event_precision_lower", "event_precision_upper",
            )}})
    pending_review = sorted(review.values(), key=lambda row: row["frame_index"])
    for filename, payload in (("evaluation.json", output), ("review-needed.json", pending_review)):
        (args.output_dir / filename).write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    with (args.output_dir / "comparison.csv").open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for option in ("truth", "policy", "boundaries", "runtime", "pickup", "unknown-history", "output-dir"):
        parser.add_argument("--" + option, type=Path, required=True)
    parser.add_argument("--supplement", type=Path, action="append", default=[])
    compare(parser.parse_args())
