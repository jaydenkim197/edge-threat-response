"""Run a canonical detector on a hash-bound P430 development image archive."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile

from edge_threat_response.detect_cli import DetectorConfig, _provenance, _validate_local_weights, build_detector
from edge_threat_response.jetson_memory import prepare_jetson_memory
from edge_threat_response.media import FramePacket
from edge_threat_response.runtime import run_detection_stream


def approved_frames(pack, partitions):
    import cv2
    import numpy as np

    with ZipFile(pack) as archive:
        plan = json.loads(archive.read("plan.json"))
        if plan.get("scope") != "development_only":
            raise ValueError("Expected an approved development-only archive.")
        ids = [identity for split in partitions for identity in plan["partitions"][split]]
        if not ids or len(ids) != len(set(ids)):
            raise ValueError("Repeated or empty development identity list.")
        for identity in ids:
            content = archive.read(f"frames/{identity}.jpg")
            if hashlib.sha256(content).hexdigest() != identity:
                raise ValueError(f"Development JPEG hash mismatch: {identity}")
            image = cv2.imdecode(np.frombuffer(content, dtype=np.uint8), cv2.IMREAD_COLOR)
            if image is None or image.shape != (1080, 1920, 3):
                raise ValueError(f"Unexpected development image layout: {identity}")
            yield FramePacket(0, 0.0, identity, image)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--archive-sha256", required=True)
    parser.add_argument("--detector-config", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    config = DetectorConfig.load(args.detector_config)
    _validate_local_weights(config)
    provenance = _provenance(args.archive, args.detector_config, config)
    if provenance["input"]["sha256"] != args.archive_sha256:
        raise ValueError("Development archive SHA-256 differs from the approved archive.")
    provenance["native_memory"] = prepare_jetson_memory()
    partitions = ("tune", "dev_check")
    provenance["partitions"] = partitions
    detector = build_detector(config)
    try:
        summary = run_detection_stream(approved_frames(args.archive, partitions), detector,
                                       output_dir=args.output_dir, provenance=provenance)
    finally:
        if config.parallel_cuda:
            detector.close()
    print(json.dumps(summary, ensure_ascii=False))
    return 0 if summary["frame_status_counts"] == {"valid": summary["frame_count"]} else 2


if __name__ == "__main__":
    raise SystemExit(main())
