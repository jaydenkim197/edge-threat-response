from __future__ import annotations

import math
from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from tempfile import NamedTemporaryFile
from threading import Event
from typing import Any, Callable, Generator, Iterable, Iterator, Protocol, runtime_checkable

from .domain import FrameDetections
from .ports import SnapshotResult


@dataclass(frozen=True)
class FramePacket:
    frame_index: int
    timestamp_s: float
    source_id: str
    image: Any
    captured_at_monotonic: float | None = None


@runtime_checkable
class SampledFileSource(Protocol):
    @property
    def sample_hz(self) -> float | None: ...

    def prefetch_packets(self, stop: Event) -> Generator[FramePacket, None, None]: ...


class IterableFrameSource:
    def __init__(self, frames: Iterable[FramePacket]) -> None:
        self.frames = tuple(frames)

    def __iter__(self) -> Iterator[FramePacket]:
        return iter(self.frames)


def _source_sample_slot(timestamp_s: float, sample_hz: float) -> int:
    position = math.nextafter(timestamp_s * sample_hz, math.inf)
    if not math.isfinite(position):
        raise ValueError("Source timestamp and sampling rate exceed the supported range.")
    return math.floor(position)


class OpenCVFrameSource:
    IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}

    def __init__(
        self, path: str | Path, *, source_id: str | None = None, sample_hz: float | None = None,
        from_s: float | None = None, until_s: float | None = None,
    ) -> None:
        self.path = Path(path)
        if not self.path.is_file():
            raise ValueError(f"Input media does not exist: {self.path}")
        if sample_hz is not None and (
            not math.isfinite(sample_hz) or sample_hz <= 0 or self.path.suffix.lower() in self.IMAGE_SUFFIXES
        ):
            raise ValueError("Source-time sampling requires a video file and a positive finite rate.")
        if from_s is not None or until_s is not None:
            if sample_hz is None or any(value is not None and (not math.isfinite(value) or value < 0)
                                        for value in (from_s, until_s)):
                raise ValueError("File windows require sampled video and finite, nonnegative source times.")
            if until_s is not None and until_s <= (from_s or 0.0):
                raise ValueError("File window end must follow its start.")
        self.source_id = source_id or self.path.stem
        self.sample_hz = sample_hz
        self.from_s, self.until_s = from_s, until_s
        self.stats = {}

    def __iter__(self) -> Iterator[FramePacket]:
        return self._packets()

    def prefetch_packets(self, stop: Event) -> Generator[FramePacket, None, None]:
        return self._packets(retrieve_selected_only=True, stop=stop)

    def _packets(
        self, *, retrieve_selected_only: bool = False, stop: Event | None = None,
    ) -> Generator[FramePacket, None, None]:
        try:
            import cv2
        except ImportError as exc:
            raise RuntimeError("OpenCV is required for image/video input.") from exc
        if self.path.suffix.lower() in self.IMAGE_SUFFIXES:
            image = cv2.imread(str(self.path))
            if image is None:
                raise RuntimeError(f"OpenCV could not decode image: {self.path}")
            yield FramePacket(0, 0.0, self.source_id, image)
            return

        capture = cv2.VideoCapture(str(self.path))
        try:
            if not capture.isOpened():
                raise RuntimeError(f"OpenCV could not open video: {self.path}")
            self.stats = {"decoded_frames": 0, "last_decoded_timestamp_s": None}
            windowed = self.from_s is not None or self.until_s is not None
            grab_only = windowed or retrieve_selected_only
            if windowed:
                self.stats.update(window_from_s=self.from_s, window_until_s=self.until_s)
            if self.sample_hz is None:
                fps = float(capture.get(cv2.CAP_PROP_FPS))
                if fps <= 0:
                    fps = 30.0
            next_slot = 0
            last_timestamp_ms = -1.0
            frame_index = 0
            while stop is None or not stop.is_set():
                if grab_only:
                    ok, image = capture.grab(), None
                else:
                    ok, image = capture.read()
                if not ok:
                    break
                timestamp_ms = float(capture.get(cv2.CAP_PROP_POS_MSEC))
                timestamp_s = timestamp_ms / 1000.0
                if self.until_s is not None and timestamp_s >= self.until_s:
                    break
                self.stats.update(decoded_frames=frame_index + 1, last_decoded_timestamp_s=timestamp_s)
                if self.sample_hz is None:
                    timestamp_s = timestamp_s if timestamp_ms > 0 else frame_index / fps
                    yield FramePacket(frame_index, timestamp_s, self.source_id, image)
                else:
                    if not math.isfinite(timestamp_ms) or timestamp_ms < 0 or timestamp_ms <= last_timestamp_ms:
                        raise ValueError(f"Source-time sampling requires increasing decoder timestamps (frame {frame_index}).")
                    last_timestamp_ms = timestamp_ms
                    slot = _source_sample_slot(timestamp_s, self.sample_hz)
                    if slot >= next_slot and (self.from_s is None or timestamp_s >= self.from_s):
                        # Skip empty slots rather than repeat frames or alter source timestamps.
                        next_slot = slot + 1
                        if grab_only:
                            ok, image = capture.retrieve()
                            if not ok:
                                raise RuntimeError(f"Could not retrieve selected video frame {frame_index}.")
                        yield FramePacket(frame_index, timestamp_s, self.source_id, image)
                frame_index += 1
        finally:
            capture.release()


class PrefetchedFileSamples:
    """One scheduled sample at a time, with decoding and release on one worker."""

    def __init__(self, source: SampledFileSource) -> None:
        if source.sample_hz is None:
            raise ValueError("File prefetch requires source-time sampling.")
        self._stop = Event()
        self._source = source.prefetch_packets(self._stop)
        self._worker = ThreadPoolExecutor(max_workers=1, thread_name_prefix="etr-file-decode")
        self._pending: Future[FramePacket] | None = None
        self.max_lookahead_depth = 0

    def __enter__(self) -> PrefetchedFileSamples:
        return self

    def __exit__(self, *_exc: object) -> None:
        self._stop.set()
        if self._pending is not None:
            self._pending.cancel()
            self._pending = None
        with self._worker:
            # Finish or cancel any running grab before releasing its capture.
            self._worker.submit(self._source.close).result()

    def __iter__(self) -> Iterator[FramePacket]:
        return self

    def __next__(self) -> FramePacket:
        pending = self._pending or self._worker.submit(next, self._source)
        self._pending = None
        return pending.result()

    def prefetch(self) -> None:
        if self._pending is None:
            self._pending = self._worker.submit(next, self._source)
            self.max_lookahead_depth = 1


class RTSPFrameSource:
    """Bounded latest-frame input; timestamps are host decode-arrival times.

    No credentials or complete RTSP URL are returned in metadata/errors.
    A transport failure ends the run explicitly instead of becoming file EOF.
    """
    def __init__(self, url: str, *, source_id: str, capture_factory=None):
        from urllib.parse import urlsplit
        parsed = urlsplit(url)
        if parsed.scheme != "rtsp" or not parsed.hostname or not source_id.strip():
            raise ValueError("RTSP URL and explicit source ID required")
        self._url, self.source_id, self.capture_factory = url, source_id, capture_factory
        self.stats = {"decoded_frames": 0, "dropped_frames": 0, "max_queue_depth": 0,
                      "timestamp_boundary": "host monotonic time at completed decode"}

    def __iter__(self):
        import os
        import queue
        import threading
        import time
        factory = self.capture_factory
        if factory is None:
            os.environ.setdefault("OPENCV_FFMPEG_LOGLEVEL", "-8")
            import cv2
            cv2.setLogLevel(0)
            factory = lambda: cv2.VideoCapture(self._url, cv2.CAP_FFMPEG,
                                               [cv2.CAP_PROP_OPEN_TIMEOUT_MSEC, 20000,
                                                cv2.CAP_PROP_READ_TIMEOUT_MSEC, 5000])
        pending = queue.Queue(maxsize=1)
        stop, done = threading.Event(), threading.Event()
        failure = []

        def producer():
            capture = None
            try:
                capture = factory()
                if not capture.isOpened(): raise RuntimeError("RTSP open failed; check private connection settings")
                started, index = time.monotonic(), 0
                while not stop.is_set():
                    ok, image = capture.read()
                    if not ok: raise RuntimeError("RTSP read failed or stream disconnected")
                    captured = time.monotonic()
                    packet = FramePacket(index, captured-started, self.source_id, image, captured)
                    index += 1
                    self.stats["decoded_frames"] = index
                    try: pending.put_nowait(packet)
                    except queue.Full:
                        try:
                            pending.get_nowait()
                            self.stats["dropped_frames"] += 1
                        except queue.Empty: pass
                        pending.put_nowait(packet)
                    self.stats["max_queue_depth"] = 1
            except Exception:
                # Third-party exceptions may include the credential-bearing URL.
                failure.append("RTSP capture failed; connection details are omitted")
            finally:
                if capture is not None: capture.release()
                done.set()

        worker = threading.Thread(target=producer, name="rtsp-latest-frame", daemon=True)
        worker.start()
        try:
            while True:
                try: packet = pending.get(timeout=.1)
                except queue.Empty:
                    if done.is_set(): raise RuntimeError(failure[0] if failure else "RTSP stream ended")
                    continue
                yield packet
        finally:
            stop.set()
            worker.join(timeout=6)


class CurrentFrameSnapshot:
    """Save the triggering frame, optionally using an already started JPEG."""

    def __init__(
        self,
        output_dir: str | Path,
        *,
        writer: Callable[[Path, Any], bool] | None = None,
    ) -> None:
        self.output_dir = Path(output_dir)
        self.writer = writer
        self._packet: FramePacket | None = None
        self._jpeg: Future[tuple[bool, Any]] | None = None

    @staticmethod
    def encode_jpeg(image: Any) -> tuple[bool, Any]:
        import cv2

        return cv2.imencode(".jpg", image)

    def bind(
        self, packet: FramePacket, *, jpeg: Future[tuple[bool, Any]] | None = None
    ) -> None:
        self._packet = packet
        self._jpeg = jpeg

    def capture(self, event_id: str, frame: FrameDetections) -> SnapshotResult:
        packet = self._packet
        if packet is None or (
            packet.frame_index != frame.frame_index or packet.source_id != frame.source_id
        ):
            return SnapshotResult(status="failed", error="bound frame does not match event")
        self.output_dir.mkdir(parents=True, exist_ok=True)
        path = self.output_dir / f"{event_id}.jpg"
        if self._jpeg is not None:
            encoded, data = self._jpeg.result()
            if not encoded:
                return SnapshotResult(status="failed", error="JPEG encoding failed")
            temporary = None
            try:
                with NamedTemporaryFile(dir=self.output_dir, suffix=".tmp", delete=False) as handle:
                    temporary = Path(handle.name)
                    handle.write(memoryview(data))
                temporary.replace(path)
            finally:
                if temporary is not None:
                    temporary.unlink(missing_ok=True)
            return SnapshotResult(status="captured", path=str(path.resolve()))

        writer = self.writer
        if writer is None:
            try:
                import cv2
            except ImportError as exc:
                return SnapshotResult(status="failed", error=f"OpenCV unavailable: {exc}")
            writer = lambda target, image: bool(cv2.imwrite(str(target), image))
        if not writer(path, packet.image):
            return SnapshotResult(status="failed", error="snapshot writer returned false")
        return SnapshotResult(status="captured", path=str(path.resolve()))
