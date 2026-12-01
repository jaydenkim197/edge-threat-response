"""Evaluate a small prespecified knife-confidence grid on approved P430 development labels."""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

from edge_threat_response.detection_evaluation import evaluate_boxes
from edge_threat_response.detector_comparison import POLICY
from edge_threat_response.evaluation import file_sha256, read_json
from edge_threat_response.p430_evaluation import make_truth


# Declare a short grid before opening new predictions. The negative-frame cap is
# a development screen only. Event precision requires video with relation truth.
THRESHOLDS = (0.15, 0.20, 0.25, 0.28837335109710693, 0.35, 0.45)
MIN_PRECISION = 0.80
MAX_NEGATIVE_FRACTION = 0.05


def profile_scores(labels, run):
    raw = run / "detections.jsonl"
    receipt = read_json(run / "summary.json")
    predictions = [json.loads(line) for line in raw.read_text(encoding="utf-8").splitlines() if line]
    by_id = {row["source_id"]: row for row in predictions}
    ids = [row["image_sha256"] for split in labels.values() for row in split]
    if len(by_id) != len(predictions) or set(by_id) != set(ids) or file_sha256(raw) != receipt["detections_sha256"]:
        raise ValueError(f"Incomplete, duplicated or altered predictions: {run}")

    def points(split, thresholds):
        records = labels[split]
        truth = make_truth(records)
        rows = [by_id[row["image_sha256"]] for row in records]
        negatives = sum(not record["boxes"] for record in records)
        objects = sum(len(record["boxes"]) for record in records)
        result = []
        for threshold in thresholds:
            score, detail = evaluate_boxes(truth, rows, {**POLICY, "confidence": threshold})
            count = score["counts"]
            precision = count["tp"] / (count["tp"] + count["fp"]) if count["tp"] + count["fp"] else 0
            recall = count["tp"] / objects
            f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0
            flagged = count["negative_images_with_fp"]
            small = sum(len(info["matches"]) for info, row in zip(detail, records, strict=True) if row["small"])
            result.append(dict(split=split, threshold=threshold, precision=precision, recall=recall, f1=f1,
                               images=len(rows), negatives=negatives, negative_frames_flagged=flagged, small_tp=small,
                               tp=count["tp"], fp=count["fp"], fn=count["fn"],
                               eligible=precision >= MIN_PRECISION and flagged <= negatives * MAX_NEGATIVE_FRACTION))
        return result

    tune = points("tune", THRESHOLDS)
    operating = max(tune, key=lambda row: (row["eligible"], row["f1"], row["tp"], -row["fp"]))
    dev, = points("dev_check", (operating["threshold"],))
    return {"detection_sha256": receipt["detections_sha256"], "input_sha256": receipt["provenance"]["input"]["sha256"],
            "detector_config_sha256": receipt["provenance"]["detector_config"]["sha256"],
            "inference_p95_ms": receipt["inference_ms"]["p95"], "tune": tune, "selected_tune": operating, "dev_check": dev}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--labels", type=Path, required=True)
    parser.add_argument("--profile", nargs=2, action="append", metavar=("ID", "RUN_DIR"), required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    labels = read_json(args.labels)
    if set(labels) != {"tune", "dev_check"}:
        raise ValueError("Expected the reviewed tuning and development-check categories.")
    results = {name: profile_scores(labels, Path(run)) for name, run in args.profile}
    if len(results) != len(args.profile) or len({r["input_sha256"] for r in results.values()}) != 1:
        raise ValueError("Profiles must have distinct IDs and share the same input archive.")
    selected = max(results, key=lambda name: (results[name]["dev_check"]["eligible"],
                                              results[name]["dev_check"]["f1"], -results[name]["inference_p95_ms"]))
    output = {"scope": "development only, knife boxes at IoU 0.50", "labels_sha256": file_sha256(args.labels),
              "confidence_grid": THRESHOLDS, "development_screen": {"min_precision": MIN_PRECISION,
              "max_negative_frame_fraction": MAX_NEGATIVE_FRACTION}, "a_proposal": selected, "profiles": results}
    args.output_dir.mkdir(parents=True)
    (args.output_dir / "scores.json").write_text(json.dumps(output, indent=2) + "\n", encoding="utf-8")
    rows = [{"profile": name, **point} for name, result in results.items() for point in (*result["tune"], result["dev_check"])]
    with (args.output_dir / "comparison.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(json.dumps({"a_proposal": selected, "dev_check": {name: item["dev_check"] for name, item in results.items()}}))


if __name__ == "__main__":
    main()
