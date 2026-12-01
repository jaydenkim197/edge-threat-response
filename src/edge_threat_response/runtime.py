from __future__ import annotations

import hashlib
import json
import math
import statistics
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack, nullcontext
from datetime import datetime, timezone
from pathlib import Path
from itertools import islice
from typing import ContextManager, Iterable

from .config import PipelineConfig
from .detector import CanonicalDetector, DetectorInference
from .domain import AblationMode, FrameDetections, FrameStatus
from .media import CurrentFrameSnapshot, FramePacket, PrefetchedFileSamples, SampledFileSource
from .pipeline import FrameResult, ThreatPipeline
from .ports import AlarmPort, JsonlEventRecorder, MockAlarm, RecordingAlarm
from .relations import RelationProvider


def frame_from_inference(packet: FramePacket, result: DetectorInference) -> FrameDetections:
    return FrameDetections(
        frame_index=packet.frame_index,
        timestamp_s=packet.timestamp_s,
        source_id=packet.source_id,
        status=result.status,
        detections=result.detections if result.status is FrameStatus.VALID else (),
        error=result.error if result.status is FrameStatus.DETECTOR_ERROR else None,
    )


def process_live_frame(
    packet: FramePacket,
    detector: CanonicalDetector,
    pipeline: ThreatPipeline,
    snapshot: CurrentFrameSnapshot,
    *,
    encoder: ThreadPoolExecutor | None = None,
    relation: RelationProvider | None = None,
) -> tuple[DetectorInference, FrameResult]:
    jpeg = None
    if encoder is not None and pipeline.b3_may_enter_confirmed_next():
        jpeg = encoder.submit(snapshot.encode_jpeg, packet.image)
    try:
        inference = detector.infer(packet.image)
        snapshot.bind(packet, jpeg=jpeg)
        if relation is not None and hasattr(relation, "bind"):
            relation.bind(packet)
        return inference, pipeline.process(frame_from_inference(packet, inference))
    finally:
        if jpeg is not None and not jpeg.cancel():
            # Reap unused work before the next frame. Event failures are recorded by the pipeline.
            jpeg.exception()


def run_detection_stream(
    frames: Iterable[FramePacket],
    detector: CanonicalDetector,
    *,
    output_dir: Path,
    max_frames: int | None = None,
    provenance: dict[str, object] | None = None,
) -> dict[str, object]:
    if max_frames is not None and max_frames < 1:
        raise ValueError("max_frames must be positive.")
    _prepare_output(output_dir)
    inference_samples, processing_samples = [], []
    detection_count = 0
    statuses: Counter[str] = Counter()
    detection_path = output_dir / "detections.jsonl"
    latency_path = output_dir / "latency.jsonl"
    with detection_path.open("x",encoding="utf-8") as detections, latency_path.open("x",encoding="utf-8") as latencies:
        for packet in islice(frames,max_frames):
            started = time.perf_counter()
            inference = detector.infer(packet.image)
            frame = frame_from_inference(packet,inference)
            processing_ms = (time.perf_counter()-started)*1000
            _write_row(detections,_frame_to_dict(frame))
            _write_row(latencies,{"frame_index":packet.frame_index,"timestamp_s":packet.timestamp_s,
                                  "inference_ms":inference.inference_ms,"frame_processing_ms":processing_ms,
                                  "component_latencies_ms":dict(inference.component_latencies_ms),
                                  **({"host_decode_to_output_ms": (time.monotonic()-packet.captured_at_monotonic)*1000} if packet.captured_at_monotonic is not None else {})})
            inference_samples.append(inference.inference_ms)
            processing_samples.append(processing_ms)
            statuses[frame.status.value] += 1
            detection_count += len(frame.detections)
    summary = _runtime_summary(detection_path,detection_count,inference_samples,processing_samples,statuses)
    if hasattr(frames, "stats"):
        summary["capture"] = dict(frames.stats)
    if provenance is not None:
        summary["provenance"] = provenance
    _write_json(output_dir / "summary.json", summary)
    return summary


def run_live_pipeline(
    frames: Iterable[FramePacket],
    detector: CanonicalDetector,
    config: PipelineConfig,
    *,
    output_dir: Path,
    max_frames: int | None = None,
    pace_hz: float | None = None,
    prefetch_file: bool = False,
    provenance: dict[str, object] | None = None,
    relation: RelationProvider | None = None,
    relation_threshold: float = .5,
    parallel_jpeg: bool = False,
    alarm_context: ContextManager[AlarmPort] | None = None,
) -> dict[str, object]:
    if max_frames is not None and max_frames < 1:
        raise ValueError("max_frames must be positive.")
    if pace_hz is not None and (not math.isfinite(pace_hz) or pace_hz <= 0):
        raise ValueError("Paced playback requires a positive finite sampling rate.")
    if prefetch_file and (pace_hz is None or not isinstance(frames, SampledFileSource) or frames.sample_hz != pace_hz):
        raise ValueError("File prefetch requires a video file sampled at its paced playback rate.")
    if parallel_jpeg and config.mode is not AblationMode.B3:
        raise ValueError("Parallel JPEG requires the B3 pipeline.")
    _prepare_output(output_dir)
    recorder = JsonlEventRecorder(output_dir / "events.jsonl")
    snapshot = CurrentFrameSnapshot(output_dir / "snapshots")
    inference_samples, processing_samples = [], []
    playback_samples: list[tuple[float, float]] = []
    playback_started, first_source_time, warmup_ms = None, None, None
    detection_count = event_count = action_error_count = 0
    statuses: Counter[str] = Counter()
    detection_path = output_dir / "detections.jsonl"
    encoder_context = (
        ThreadPoolExecutor(max_workers=1, thread_name_prefix="etr-jpeg")
        if parallel_jpeg else nullcontext()
    )
    file_context = PrefetchedFileSamples(frames) if prefetch_file else nullcontext()
    with (detection_path.open("x",encoding="utf-8") as detections,
          (output_dir/"decisions.jsonl").open("x",encoding="utf-8") as decisions,
          (output_dir/"latency.jsonl").open("x",encoding="utf-8") as latencies,
          encoder_context as encoder,
          (alarm_context if alarm_context is not None else nullcontext()) as alarm_driver,
          file_context as file_samples,
          ExitStack() as source_cleanup):
        alarm = MockAlarm() if alarm_driver is None else RecordingAlarm(alarm_driver)
        pipeline = ThreatPipeline(
            config, alarm=alarm, recorder=recorder, snapshot=snapshot,
            relation=relation, relation_threshold=relation_threshold,
        )
        packets = iter(frames if file_samples is None else file_samples)
        close_source = getattr(packets, "close", None)
        if close_source is not None:
            source_cleanup.callback(close_source)
        for packet in islice(packets,max_frames):
            due = None
            if pace_hz is not None:
                if playback_started is None:
                    warmup_started = time.perf_counter()
                    warmup = detector.infer(packet.image)
                    if warmup.status is not FrameStatus.VALID:
                        raise RuntimeError(f"Paced playback detector warm-up failed: {warmup.error}")
                    warmup_ms = (time.perf_counter() - warmup_started) * 1000
                    playback_started = time.perf_counter()
                    first_source_time = packet.timestamp_s
                due = playback_started + (packet.timestamp_s - first_source_time)
                if file_samples is not None and (max_frames is None or len(processing_samples) + 1 < max_frames):
                    file_samples.prefetch()
                wait_s = due - time.perf_counter()
                if wait_s > 0:
                    time.sleep(wait_s)
            started = time.perf_counter()
            inference, decision = process_live_frame(
                packet, detector, pipeline, snapshot, encoder=encoder, relation=relation,
            )
            frame = decision.frame
            processing_ms = (time.perf_counter()-started)*1000
            _write_row(detections,_frame_to_dict(frame))
            _write_row(decisions,decision.to_dict())
            playback = {}
            if due is not None:
                finish_lag_ms = (time.perf_counter() - due) * 1000
                playback_samples.append((packet.timestamp_s, finish_lag_ms))
                playback = {"source_due_to_start_ms": (started - due) * 1000,
                            "source_due_to_output_ms": finish_lag_ms}
            _write_row(latencies,{"frame_index":packet.frame_index,"timestamp_s":packet.timestamp_s,
                                  "inference_ms":inference.inference_ms,"frame_processing_ms":processing_ms,
                                  "component_latencies_ms":dict(inference.component_latencies_ms),
                                  **playback,
                                  **({"host_decode_to_actions_ms": (time.monotonic()-packet.captured_at_monotonic)*1000} if packet.captured_at_monotonic is not None else {})})
            inference_samples.append(inference.inference_ms)
            processing_samples.append(processing_ms)
            statuses[frame.status.value] += 1
            detection_count += len(frame.detections)
            event_count += int(decision.event is not None)
            action_error_count += len(decision.action_errors)
    summary = _runtime_summary(detection_path,detection_count,inference_samples,processing_samples,statuses)
    if hasattr(frames, "stats"):
        summary["capture"] = dict(frames.stats)
    if provenance is not None:
        summary["provenance"] = provenance
    if pace_hz is not None:
        summary["file_playback_1x"] = _paced_playback_summary(
            playback_samples, pace_hz, warmup_ms, summary.get("capture", {}), time.perf_counter() - playback_started,
            lookahead_depth=None if file_samples is None else file_samples.max_lookahead_depth,
        )
    if parallel_jpeg:
        summary["parallel_jpeg"] = True
    if alarm_context is not None:
        summary["alarm_output"] = "external_driver_commands"
    summary.update(
        {
            "mode": config.mode.value,
            "event_count": event_count,
            "snapshot_count": len(tuple((output_dir / "snapshots").glob("*.jpg"))),
            "alarm_signals": [signal.__dict__ for signal in alarm.signals],
            "action_error_count": action_error_count,
        }
    )
    _write_json(output_dir / "summary.json", summary)
    return summary


def _paced_playback_summary(samples, sample_hz, warmup_ms, capture, elapsed_s, *, lookahead_depth=None):
    interval_ms = 1000 / sample_hz
    slots = {math.floor(math.nextafter(timestamp * sample_hz, math.inf)) for timestamp, _ in samples}
    end = capture.get("last_decoded_timestamp_s")
    expected_last_slot = math.floor(math.nextafter((end if end is not None else samples[-1][0]) * sample_hz, math.inf))
    expected_slots = expected_last_slot - min(slots) + 1
    windows = {}
    for timestamp, lag in samples:
        windows.setdefault(math.floor((timestamp - samples[0][0]) / 60), []).append(lag)
    timing_scope = ("first decoded sample and one model warmup precede timing; includes subsequent decode, detector, "
                    "decision, actions and detection/decision log flushes; excludes media rendering")
    if "appsink_max_buffers" in capture:
        timing_scope = ("first sampled packet and one model warmup precede timing; decoder may fill its bounded appsink "
                        "during warmup; includes concurrent decode, detector, decision, actions and detection/decision "
                        "log flushes; excludes media rendering")
    return {
        "sample_hz": sample_hz, "source_clock": capture.get("source_clock", "OpenCV file timestamps; scheduled at 1x"),
        "timing_scope": timing_scope,
        "warmup_ms": warmup_ms, "wall_elapsed_s": elapsed_s, "first_sample_s": samples[0][0], "last_sample_s": samples[-1][0],
        "scheduled_slot_count": expected_slots, "processed_slot_count": len(slots),
        "missing_slots": expected_slots - len(slots), "application_queue_max_depth": lookahead_depth or 0,
        **({"file_prefetch": True} if lookahead_depth is not None else {}),
        **({"appsink_raw_frame_capacity": capture["appsink_max_buffers"],
            "sampled_packet_lookahead_capacity": int(lookahead_depth is not None)}
           if "appsink_max_buffers" in capture else {}),
        "samples_over_one_period": sum(lag > interval_ms for _, lag in samples),
        "output_lag_ms": _distribution([lag for _, lag in samples]),
        "minute_windows": [{"start_s": samples[0][0] + minute * 60, "sample_count": len(lags),
                            "samples_over_one_period": sum(lag > interval_ms for lag in lags),
                            "output_lag_ms": _distribution(lags)} for minute, lags in windows.items()],
    }


def _frame_to_dict(frame: FrameDetections) -> dict[str, object]:
    return {
        "frame_index": frame.frame_index,
        "timestamp_s": frame.timestamp_s,
        "source_id": frame.source_id,
        "status": frame.status.value,
        "detections": [item.to_dict() for item in frame.detections],
        "error": frame.error,
    }


def _runtime_summary(
    detection_path: Path,
    detection_count: int,
    inference_samples: list[float],
    processing_samples: list[float],
    statuses: Counter[str],
) -> dict[str, object]:
    if not inference_samples:
        raise ValueError("Frame source yielded no frames.")
    return {
        "schema_version": 1,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "frame_count": len(inference_samples),
        "frame_status_counts": dict(sorted(statuses.items())),
        "detection_count": detection_count,
        "inference_ms": _distribution(inference_samples),
        "frame_processing_ms": _distribution(processing_samples),
        "timing_scope": "decoded frame to inference/decision/actions; excludes decode and per-frame diagnostic log writes; not GPIO latency",
        "log_scope": "completed rows flushed per frame; no cross-file transaction or power-loss fsync guarantee",
        "detections_path": str(detection_path.resolve()),
        "detections_sha256": _sha256_file(detection_path),
    }


def _prepare_output(output_dir: Path) -> None:
    if output_dir.exists() and any(output_dir.iterdir()):
        raise ValueError("Output must be new or empty; preserve existing evidence.")
    output_dir.mkdir(parents=True,exist_ok=True)


def _write_row(handle, row) -> None:
    handle.write(json.dumps(row,ensure_ascii=False)+"\n")
    handle.flush()


def _distribution(values: list[float]) -> dict[str,float]:
    ordered = sorted(values)
    return {"mean":statistics.fmean(values),"median":statistics.median(ordered),
            "p95":ordered[math.ceil(.95*len(ordered))-1],"max":max(ordered)}


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _write_json(path: Path, value: object) -> None:
    path.write_text(
        json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )
