"""Score sparse fixed-camera object annotations and onset pair evidence."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import csv
import json
import math
from pathlib import Path

from edge_threat_response.detection_evaluation import iou
from edge_threat_response.domain import BBox, FrameStatus
from edge_threat_response.evaluation import file_sha256, read_json
from edge_threat_response.replay import load_detection_replay, write_jsonl


LABELS = ("person", "knife")
MATCH_IOU = 0.5
TIME_TOLERANCE_S = 0.002


def validated_box(coordinates, width, height):
    if not isinstance(coordinates, list) or len(coordinates) != 4:
        raise ValueError("An annotated box needs four pixel coordinates.")
    box = BBox(*coordinates)
    if not (0 <= box.x_min < box.x_max <= width and 0 <= box.y_min < box.y_max <= height):
        raise ValueError("An annotated box is outside the evaluated source frame.")
    return box


def score_frame_boxes(boxes, detections):
    """Confidence-first one-to-one matching for one class on one frame."""
    unmatched = set(range(len(boxes)))
    scored = []
    for index, detection in sorted(enumerate(detections), key=lambda item: (-item[1].confidence, item[0])):
        eligible = [(iou(detection.bbox, boxes[target]), -target) for target in unmatched]
        overlap, negative_index = max(eligible, default=(0.0, 0))
        matched = -negative_index if overlap >= MATCH_IOU else None
        if matched is not None:
            unmatched.remove(matched)
        scored.append({
            "prediction_index": index, "confidence": detection.confidence,
            "bbox_xyxy": detection.bbox.to_list(), "truth_index": matched, "iou": overlap,
        })
    return scored


def sampled_ap50(predictions, truth_count):
    if not truth_count:
        return None
    ordered = sorted(predictions, key=lambda item: -item["confidence"])
    precision, recall = [], []
    hits = 0
    for rank, item in enumerate(ordered, start=1):
        hits += item["truth_index"] is not None
        precision.append(hits / rank)
        recall.append(hits / truth_count)
    return sum(max((p for p, r in zip(precision, recall, strict=True) if r >= i / 100), default=0.0)
               for i in range(101)) / 101


def analysis_slot(timestamp, sample_hz):
    return math.floor(math.nextafter(timestamp * sample_hz, math.inf))


def frame_for(row, predictions, sample_hz, video_fps, frame_count):
    index, timestamp = row["frame_index"], row["timestamp_s"]
    if (type(index) is not int or not 0 <= index < frame_count
            or not math.isclose(index / video_fps, timestamp, abs_tol=TIME_TOLERANCE_S, rel_tol=0)):
        raise ValueError("Ground-truth row does not identify an actual edit-timeline frame.")
    slot = analysis_slot(timestamp, sample_hz)
    if index and analysis_slot((index - 1) / video_fps, sample_hz) == slot:
        raise ValueError(f"Ground-truth frame {index} is outside the frozen analysis grid.")
    frame = predictions.get(index)
    if frame is not None and not math.isclose(
        frame.timestamp_s, timestamp, abs_tol=TIME_TOLERANCE_S, rel_tol=0,
    ):
        raise ValueError(f"Prediction timestamp differs from the ground truth at frame {index}.")
    return frame, slot


def box_metrics(truth, predictions, thresholds, candidate_floors, sample_hz):
    details = []
    width, height = truth["width"], truth["height"]
    seen = set()
    for data in truth["box_frames"]:
        frame, slot = frame_for(data, predictions, sample_hz, truth["fps"], truth["frames"])
        index = data["frame_index"]
        if index in seen:
            raise ValueError(f"Repeated object ground-truth frame {index}.")
        seen.add(index)
        for label in LABELS:
            evaluable = data[f"{label}_evaluable"]
            if type(evaluable) is not bool:
                raise ValueError(f"Expected a boolean {label} evaluation flag.")
            row = {
                "frame_index": index, "timestamp_s": data["timestamp_s"], "slot": slot,
                "label": label, "evaluable": evaluable, "scenario": data.get("scenario"),
                "frame_status": frame.status.value if frame is not None else FrameStatus.MISSING.value,
            }
            if evaluable:
                targets = [validated_box(box, width, height) for box in data[f"{label}_boxes_xyxy"]]
                detections = [item for item in frame.detections if item.label == label] if frame else []
                ranked = score_frame_boxes(targets, detections)
                operating = [item for item in ranked if item["confidence"] >= thresholds[label]]
                hits = {item["truth_index"] for item in operating if item["truth_index"] is not None}
                row.update(
                    truth_boxes_xyxy=[box.to_list() for box in targets], ranked_predictions=ranked,
                    counts={"tp": len(hits), "fp": len(operating) - len(hits), "fn": len(targets) - len(hits)},
                    missed_truth_indices=sorted(set(range(len(targets))) - hits),
                )
            details.append(row)
    summary = {}
    for label in LABELS:
        rows = [item for item in details if item["label"] == label and item["evaluable"]]
        totals = {key: sum(row["counts"][key] for row in rows) for key in ("tp", "fp", "fn")}
        tp, fp, fn = (totals[key] for key in ("tp", "fp", "fn"))
        sequence = [prediction for row in rows for prediction in row["ranked_predictions"]]
        summary[label] = {
            "reviewed_frames": len(rows), "excluded_frames": len(seen) - len(rows), "truth_objects": tp + fn,
            "detector_error_or_missing_frames": sum(row["frame_status"] != FrameStatus.VALID.value for row in rows),
            "operating_confidence": thresholds[label], "candidate_confidence_floor": candidate_floors[label],
            **totals, "precision": tp / (tp + fp) if tp + fp else None,
            "recall": tp / (tp + fn) if tp + fn else None, "truncated_ap50": sampled_ap50(sequence, tp + fn),
        }
    return summary, details


def decision_rows(path, predictions, source_id, mode):
    if not path.is_file():
        return {}
    with path.open(encoding="utf-8") as stream:
        rows = [json.loads(line) for line in stream if line.strip()]
    result = {}
    for row in rows:
        index = row["frame_index"]
        frame = predictions.get(index)
        if (index in result or row["source_id"] != source_id or row["mode"] != mode or frame is None
                or row["timestamp_s"] != frame.timestamp_s or row["frame_status"] != frame.status.value):
            raise ValueError("Decisions do not have the expected detection frame identities.")
        result[index] = row
    if result.keys() != predictions.keys():
        raise ValueError("Decision evidence is missing for one or more analysis frames.")
    return result


def association_matches(pair, person, knife):
    linked_person, linked_knife = pair.get("person"), pair["knife"]
    return (pair["associated"] and linked_person is not None
            and iou(BBox(*linked_person["bbox_xyxy"]), person) >= MATCH_IOU
            and iou(BBox(*linked_knife["bbox_xyxy"]), knife) >= MATCH_IOU)


def longest_miss_run(rows):
    maximum = count = 0
    previous_slot = -2
    for row in rows:
        if row["knife_match"] is False and row["person_bbox_xyxy"] is not None:
            count = count + 1 if row["slot"] == previous_slot + 1 else 1
            maximum = max(maximum, count)
        else:
            count = 0
        previous_slot = row["slot"]
    return maximum


def onset_metrics(truth, predictions, decisions, thresholds, sample_hz):
    width, height = truth["width"], truth["height"]
    grouped = defaultdict(list)
    seen = set()
    events = {event["event_id"]: event for event in truth["events"]}
    for data in sorted(truth["evidence"], key=lambda row: row["frame_index"]):
        event = events[data["event_id"]]
        frame, slot = frame_for(data, predictions, sample_hz, truth["fps"], truth["frames"])
        index, timestamp = data["frame_index"], data["timestamp_s"]
        if (event["event_id"], index) in seen:
            raise ValueError("Repeated evidence frame for one possession event.")
        seen.add((event["event_id"], index))
        onset_delta = timestamp - event["start_s"]
        if not 0 <= onset_delta <= 2.0 + 1e-9 or timestamp >= event["end_s"]:
            continue
        row = {
            "event_id": event["event_id"], "frame_index": index, "timestamp_s": timestamp,
            "onset_delta_s": onset_delta, "slot": slot,
            "frame_status": frame.status.value if frame is not None else FrameStatus.MISSING.value,
        }
        targets = {}
        for label in LABELS:
            key = f"{label}_bbox_xyxy"
            row[key] = data.get(key)
            targets[label] = validated_box(data[key], width, height) if data.get(key) is not None else None
            detections = [
                item for item in frame.detections if item.label == label and item.confidence >= thresholds[label]
            ] if frame else []
            target = targets[label]
            best = max((iou(item.bbox, target) for item in detections), default=0.0) if target else None
            row[f"{label}_best_iou"] = best
            row[f"{label}_match"] = None if best is None else best >= MATCH_IOU
        row["pair_diagnostic"] = "unreviewed"
        if all(targets.values()):
            if row["knife_match"] is False:
                row["pair_diagnostic"] = "knife_missing"
            elif row["person_match"] is False:
                row["pair_diagnostic"] = "person_missing"
            elif index not in decisions:
                row["pair_diagnostic"] = "both_detected_association_unavailable"
            elif any(association_matches(pair, targets["person"], targets["knife"])
                     for pair in decisions[index]["evidence"]["associations"]):
                row["pair_diagnostic"] = "correct_pair"
            else:
                row["pair_diagnostic"] = "both_detected_no_correct_pair"
        grouped[event["event_id"]].append(row)
    result = {}
    for event_id in events:
        rows = grouped[event_id]
        knife_hits = [row for row in rows if row["knife_match"] is True]
        knife_misses = [row for row in rows if row["knife_match"] is False]
        miss_count = longest_miss_run(rows)
        result[event_id] = {
            "reviewed_samples": len(rows), "visible_knife_samples": len(knife_hits) + len(knife_misses),
            "knife_matched_samples": len(knife_hits),
            "first_correct_knife_s_from_onset_in_reviewed_samples": knife_hits[0]["onset_delta_s"] if knife_hits else None,
            "longest_consecutive_observed_miss_slots": miss_count,
            "longest_consecutive_observed_miss_slot_span_s": miss_count / sample_hz if rows else None,
            "pair_counts": dict(Counter(row["pair_diagnostic"] for row in rows)),
        }
    return result, [row for rows in grouped.values() for row in rows]


def evaluate(truth_path, run_dir, detector_config, pipeline_config, output_dir, *, replay_dir=None):
    truth = read_json(truth_path)
    runtime = read_json(run_dir / "summary.json")
    provenance = runtime["provenance"]
    detections_path = run_dir / "detections.jsonl"
    if truth["schema_version"] != 1 or truth["video_sha256"] != provenance["input"]["sha256"]:
        raise ValueError("Ground truth and runtime must identify the same source video.")
    if runtime["detections_sha256"] != file_sha256(detections_path):
        raise ValueError("The detection log differs from the runtime SHA-256.")
    detector_hash, pipeline_hash = file_sha256(detector_config), file_sha256(pipeline_config)
    if detector_hash != provenance["detector_config"]["sha256"]:
        raise ValueError("Detector config does not match the runtime SHA-256.")
    if "pipeline_config" in provenance and pipeline_hash != provenance["pipeline_config"]["sha256"]:
        raise ValueError("Pipeline config does not match the runtime SHA-256.")
    logs = load_detection_replay(detections_path)
    if logs[0].source_id != truth["source_id"] or len(logs) != runtime["frame_count"]:
        raise ValueError("Detection identity or coverage differs from the runtime or source.")
    sample_hz = provenance["sampling"]["sample_hz"]
    if not 0 < sample_hz <= truth["fps"]:
        raise ValueError("The runtime analysis cadence is incompatible with the edit frame rate.")
    if provenance.get("max_frames") is not None:
        raise ValueError("Use a runtime run without an artificial analysis frame limit.")
    thresholds = read_json(pipeline_config)["confidence"]
    config = read_json(detector_config)
    candidate_floors = {
        label: component["predict_arguments"]["conf"] for component in config["components"]
        for label in component["class_map"].values()
    }
    for label in LABELS:
        if candidate_floors[label] > thresholds[label]:
            raise ValueError(f"Detector {label} output floor exceeds the requested operating point.")
    predictions = {frame.frame_index: frame for frame in logs}
    mode = runtime.get("mode")
    decisions_path = run_dir / "decisions.jsonl"
    if replay_dir is not None:
        replay = read_json(replay_dir / "summary.json")
        if (replay["input_sha256"] != runtime["detections_sha256"] or replay["config_sha256"] != pipeline_hash
                or replay["mode"] not in {"B3", "B5"} or replay["frame_count"] != len(logs)):
            raise ValueError("Association replay does not match the detection stream and pipeline configuration.")
        mode = replay["mode"]
        decisions_path = replay_dir / "frames.jsonl"
        if not decisions_path.is_file():
            raise ValueError("Association replay is missing frames.jsonl.")
    decisions = decision_rows(decisions_path, predictions, truth["source_id"], mode)
    objects, object_rows = box_metrics(truth, predictions, thresholds, candidate_floors, sample_hz)
    onset, onset_rows = onset_metrics(truth, predictions, decisions, thresholds, sample_hz)
    report = {
        "source_id": truth["source_id"], "video_sha256": truth["video_sha256"],
        "truth_sha256": file_sha256(truth_path), "detector_config_sha256": detector_hash,
        "pipeline_config_sha256": pipeline_hash, "detections_sha256": runtime["detections_sha256"],
        "annotation_status": truth["annotation_status"], "sample_hz": sample_hz, "iou": MATCH_IOU,
        "object_scores": objects, "onset_diagnostics": onset, "association_mode": mode,
        "scope": {
            "objects": "sparse independently selected frames and reviewed classes only",
            "ap": "101-point interpolated AP50 using logged candidates; thresholds, top-k and NMS truncate recall",
            "onset": "visually annotated samples in first 2 seconds, exact sampled frames, at operating confidence",
            "gaps": "counts of adjacent observed miss slots; unreviewed samples break runs; slot span is count / Hz",
        },
    }
    output_dir.mkdir(parents=True, exist_ok=True)
    if any(output_dir.iterdir()):
        raise ValueError("Use a new or empty output directory.")
    with (output_dir / "summary.json").open("x", encoding="utf-8") as stream:
        json.dump(report, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write("\n")
    rows = [{"label": label, **objects[label]} for label in LABELS]
    with (output_dir / "object-scores.csv").open("x", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    write_jsonl(output_dir / "object-frames.jsonl", object_rows)
    write_jsonl(output_dir / "onset-frames.jsonl", onset_rows)
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--truth", type=Path, required=True)
    parser.add_argument("--run-dir", type=Path, required=True)
    parser.add_argument("--detector-config", type=Path, required=True)
    parser.add_argument("--pipeline-config", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--replay-dir", type=Path, help="B3 or B5 replay mode directory when the detector ran without decisions.")
    args = parser.parse_args(argv)
    try:
        report = evaluate(args.truth, args.run_dir, args.detector_config, args.pipeline_config,
                          args.output_dir, replay_dir=args.replay_dir)
    except (OSError, ValueError, KeyError) as exc:
        parser.error(str(exc))
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
