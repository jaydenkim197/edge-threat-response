"""Render a private, offline CCTV demonstration from a completed file-runtime run."""
from __future__ import annotations

import argparse
import json
import math
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from edge_threat_response.config import load_pipeline_config
from edge_threat_response.domain import AlertState
from edge_threat_response.evaluation import file_sha256, read_json
from edge_threat_response.replay import load_detection_replay


def read_rows(path):
    with path.open(encoding="utf-8") as stream:
        rows = [json.loads(line) for line in stream if line.strip()]
    if any(not isinstance(row, dict) for row in rows):
        raise ValueError(f"Expected JSON objects in {path.name}.")
    return rows


def load_run(video_path, run_dir):
    summary = read_json(run_dir / "summary.json")
    provenance = summary.get("provenance", {}).get("input", {})
    if provenance.get("sha256") != file_sha256(video_path):
        raise ValueError("The input video does not match the runtime SHA-256.")
    detection_path = run_dir / "detections.jsonl"
    if summary.get("detections_sha256") != file_sha256(detection_path):
        raise ValueError("The detection log does not match the runtime SHA-256.")
    frames = load_detection_replay(detection_path)
    decisions = read_rows(run_dir / "decisions.jsonl")
    event_path = run_dir / "events.jsonl"
    events = read_rows(event_path) if event_path.is_file() else []
    if len(frames) != len(decisions) or summary.get("frame_count") != len(frames):
        raise ValueError("Runtime summary, detections and decisions disagree on frame coverage.")
    if summary.get("event_count") != len(events):
        raise ValueError("Runtime summary and event log disagree on event coverage.")
    mode = summary["mode"]
    events_by_id = {event["event_id"]: event for event in events}
    if len(events_by_id) != len(events):
        raise ValueError("Duplicate event ID in the runtime log.")
    samples = {}
    matched_events = set()
    previous_state = AlertState.CLEAR
    previous_timestamp = -1.0
    for frame, decision in zip(frames, decisions, strict=True):
        identity = (frame.source_id, frame.frame_index, frame.timestamp_s)
        if tuple(decision[key] for key in ("source_id", "frame_index", "timestamp_s")) != identity:
            raise ValueError("Detection and decision frame identity does not match.")
        if frame.timestamp_s <= previous_timestamp:
            raise ValueError("Analysis sample timestamps must strictly increase.")
        previous_timestamp = frame.timestamp_s
        state = AlertState(decision["state_after"])
        if (decision["mode"] != mode or decision["frame_status"] != frame.status.value
                or AlertState(decision["state_before"]) != previous_state):
            raise ValueError("Decision mode, frame status or state transition is inconsistent.")
        event_id = decision["event_id"]
        entered_confirmed = previous_state is not AlertState.CONFIRMED and state is AlertState.CONFIRMED
        if (decision["entered_confirmed"] is not entered_confirmed
                or (mode != "B5" and bool(event_id) != entered_confirmed)
                or (mode == "B5" and event_id and state is not AlertState.CONFIRMED)):
            raise ValueError("Decision event and CONFIRMED transition are inconsistent.")
        event = None
        if event_id:
            event = events_by_id.get(event_id)
            if (event is None or event_id in matched_events or event["policy"] != mode
                    or event["state"] != AlertState.CONFIRMED.value
                    or tuple(event[key] for key in ("source_id", "frame_index", "timestamp_s")) != identity):
                raise ValueError("Decision alert has no corresponding event at the same source frame.")
            matched_events.add(event_id)
        samples[frame.frame_index] = (frame, state, event)
        previous_state = state
    if len(matched_events) != len(events):
        raise ValueError("Event log contains an alert absent from the decisions.")
    return mode, samples


def draw_overlay(cv2, image, timestamp_s, frame_index, mode, sample, recent_event, thresholds):
    height, width = image.shape[:2]
    canvas_width, canvas_height, banner_height = 1280, 720, 57
    display_area = canvas_height - 2 * banner_height
    scale = min(canvas_width / width, display_area / height)
    display_width, display_height = round(width * scale), round(height * scale)
    pad_x = (canvas_width - display_width) // 2
    pad_y = (canvas_height - display_height) // 2
    resized = cv2.resize(image, (display_width, display_height), interpolation=cv2.INTER_AREA)
    view = cv2.copyMakeBorder(
        resized, pad_y, canvas_height - display_height - pad_y,
        pad_x, canvas_width - display_width - pad_x, cv2.BORDER_CONSTANT, value=(23, 25, 30),
    )
    colors = {"person": (115, 225, 115), "knife": (35, 166, 255)}
    subtitle = "No recent analysis sample"
    if sample is not None:
        frame, state, _ = sample
        age = timestamp_s - frame.timestamp_s
        kind = "analysis frame" if frame.frame_index == frame_index else "last sample"
        subtitle = f"{mode} {state.value} | {kind} {frame.timestamp_s:.3f}s | {frame.status.value}"
        if age <= 0.5:
            for detection in frame.detections:
                color = colors.get(detection.label)
                if color is None or detection.confidence < thresholds.get(detection.label, 0):
                    continue
                left, top, right, bottom = detection.bbox.to_list()
                x1, x2 = (pad_x + round(value * display_width / width) for value in (left, right))
                y1, y2 = (pad_y + round(value * display_height / height) for value in (top, bottom))
                cv2.rectangle(view, (x1, y1), (x2, y2), color, 2)
                cv2.putText(view, f"{detection.label} {detection.confidence:.2f}",
                            (max(5, x1), max(pad_y + 16, y1 - 5)), cv2.FONT_HERSHEY_SIMPLEX,
                            0.55, color, 2, cv2.LINE_AA)
        else:
            subtitle += " | boxes hidden (stale)"
    title = f"OFFLINE DEMO | source {timestamp_s:.3f}s | frame {frame_index}"
    if thresholds:
        title += f" | shown: person >= {thresholds['person']:.2f}, knife >= {thresholds['knife']:.3g}"
    for y, line in ((21, title), (44, subtitle)):
        cv2.putText(view, line, (10, y), cv2.FONT_HERSHEY_SIMPLEX, 0.56,
                    (245, 245, 245), 1, cv2.LINE_AA)
    if recent_event is not None and timestamp_s - recent_event["timestamp_s"] <= 2.0:
        event_id = recent_event["event_id"]
        alert = f"LOGGED ALERT at {recent_event['timestamp_s']:.3f}s | {event_id}"
        evidence = f"Evidence frame {recent_event['frame_index']} | snapshot: {recent_event['snapshot_status']}"
        cv2.rectangle(view, (0, canvas_height - banner_height), (canvas_width, canvas_height), (30, 46, 110), -1)
        for y, line in ((canvas_height - 34, alert), (canvas_height - 11, evidence)):
            cv2.putText(view, line, (10, y), cv2.FONT_HERSHEY_SIMPLEX, 0.56,
                        (255, 255, 255), 1, cv2.LINE_AA)
    return view


def render(video_path, run_dir, output, *, start_s, end_s, pipeline_config=None):
    import cv2

    if output.suffix.lower() != ".mp4" or output.exists():
        raise ValueError("Use a new .mp4 output file.")
    thresholds = {}
    if pipeline_config is not None:
        summary = read_json(run_dir / "summary.json")
        if summary["provenance"]["pipeline_config"]["sha256"] != file_sha256(pipeline_config):
            raise ValueError("The overlay policy does not match the runtime configuration SHA-256.")
        config = load_pipeline_config(pipeline_config)
        thresholds = {"person": config.person_confidence_threshold, "knife": config.knife_confidence_threshold}
    mode, samples = load_run(video_path, run_dir)
    capture = cv2.VideoCapture(str(video_path))
    writer = None
    try:
        fps = float(capture.get(cv2.CAP_PROP_FPS))
        if not capture.isOpened() or not math.isfinite(fps) or fps <= 0:
            raise ValueError("Could not open source video with a valid nominal FPS.")
        output.parent.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=output.parent) as directory:
            temporary = Path(directory) / "demo.mp4"
            sample = recent_event = None
            frame_index = written = matched_samples = 0
            last_timestamp = -1.0
            first_written = last_written = None
            while True:
                ok, image = capture.read()
                if not ok:
                    break
                timestamp_s = capture.get(cv2.CAP_PROP_POS_MSEC) / 1000.0
                if not math.isfinite(timestamp_s) or timestamp_s < 0 or timestamp_s <= last_timestamp:
                    raise ValueError(f"Source timestamps failed at decoded frame {frame_index}.")
                last_timestamp = timestamp_s
                if end_s is not None and timestamp_s >= end_s:
                    break
                if frame_index in samples:
                    sample = samples[frame_index]
                    logged_frame, _, event = sample
                    if not math.isclose(logged_frame.timestamp_s, timestamp_s, abs_tol=.002, rel_tol=0):
                        raise ValueError(f"Source and analysis timestamps differ at frame {frame_index}.")
                    matched_samples += 1
                    if event is not None:
                        recent_event = event
                if timestamp_s >= start_s:
                    view = draw_overlay(cv2, image, timestamp_s, frame_index, mode, sample, recent_event, thresholds)
                    if writer is None:
                        size = (view.shape[1], view.shape[0])
                        if os.name == "nt":
                            writer = cv2.VideoWriter(str(temporary), cv2.CAP_MSMF,
                                                     cv2.VideoWriter_fourcc(*"avc1"), fps, size)
                        if writer is None or not writer.isOpened():
                            if writer is not None:
                                writer.release()
                            writer = cv2.VideoWriter(str(temporary), cv2.VideoWriter_fourcc(*"mp4v"), fps, size)
                        if not writer.isOpened():
                            raise RuntimeError("Could not open the MP4 video encoder.")
                        first_written = timestamp_s
                    writer.write(view)
                    last_written = timestamp_s
                    written += 1
                frame_index += 1
            if not written:
                raise ValueError("No video frames in the requested interval.")
            expected = sum(end_s is None or frame.timestamp_s < end_s for frame, _, _ in samples.values())
            if matched_samples != expected:
                raise ValueError("Decoded video does not cover the expected runtime samples.")
            writer.release()
            writer = None
            playback = cv2.VideoCapture(str(temporary))
            try:
                fourcc = int(playback.get(cv2.CAP_PROP_FOURCC))
                codec = fourcc.to_bytes(4, "little").decode("ascii", errors="replace").strip("\x00")
                decoded = 0
                while playback.read()[0]:
                    decoded += 1
            finally:
                playback.release()
            if decoded != written:
                raise RuntimeError(f"MP4 playback decoded {decoded} of {written} written frames.")
            if output.exists():
                raise FileExistsError(output)
            temporary.rename(output)
            return {
                "output": str(output), "mode": mode, "frames": written, "output_fps_cfr": fps,
                "first_source_timestamp_s": first_written, "last_source_timestamp_s": last_written,
                "verified_samples_in_decoded_prefix": matched_samples, "size": list(size), "codec": codec,
                **({"display_thresholds": thresholds} if thresholds else {}),
                "scope": "offline video, no audio; overlay timestamps are from source decode and runtime logs",
            }
    finally:
        if writer is not None:
            writer.release()
        capture.release()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--run-dir", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--start-s", type=float, default=0.0)
    parser.add_argument("--end-s", type=float)
    parser.add_argument("--pipeline-config", type=Path, help="Use the original policy to display only operating-point boxes.")
    args = parser.parse_args(argv)
    if not math.isfinite(args.start_s) or args.start_s < 0:
        parser.error("Start time must be finite and nonnegative.")
    if args.end_s is not None and (not math.isfinite(args.end_s) or args.end_s <= args.start_s):
        parser.error("End time must be finite and greater than start time.")
    try:
        receipt = render(args.input, args.run_dir, args.output, start_s=args.start_s, end_s=args.end_s,
                         pipeline_config=args.pipeline_config)
    except (OSError, ValueError, RuntimeError, KeyError) as exc:
        parser.error(str(exc))
    print(json.dumps(receipt, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
