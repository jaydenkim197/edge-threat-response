"""Sample a local HEVC MP4 through the Jetson GStreamer hardware decoder."""
from __future__ import annotations

import math
import sys
import sysconfig
from pathlib import Path
from threading import Event
from time import monotonic
from typing import Generator, Iterator

from .media import FramePacket, _source_sample_slot


_ELEMENTS = ("filesrc", "qtdemux", "h265parse", "nvv4l2decoder", "nvvidconv", "appsink")
_GRAPH = (
    "filesrc name=source ! qtdemux name=demux demux.video_0 ! h265parse "
    "! video/x-h265,stream-format=byte-stream,alignment=au ! nvv4l2decoder "
    "! nvvidconv ! video/x-raw,format=BGRx "
    "! appsink name=decoded sync=false qos=false max-buffers=2 drop=false enable-last-sample=false"
)
_SOURCE_CLOCK = "GStreamer HEVC file presentation times in stream coordinates; scheduled at 1x"


def _load_gstreamer():
    try:
        try:
            import gi
        except ModuleNotFoundError as exc:
            system = Path("/usr/lib/python3/dist-packages")
            suffix = sysconfig.get_config_var("EXT_SUFFIX")
            if exc.name != "gi" or not suffix or not (system / "gi" / f"_gi{suffix}").is_file():
                raise
            location = str(system)
            if location not in sys.path:
                sys.path.append(location)
            import gi
        gi.require_version("Gst", "1.0")
        gi.require_version("GstVideo", "1.0")
        from gi.repository import Gst, GstVideo

        Gst.init(None)
    except (ImportError, ValueError) as exc:
        raise RuntimeError("NVDEC file input requires ABI-compatible PyGObject and GStreamer 1.0/GstVideo bindings.") from exc
    return Gst, GstVideo


def _check_bus(gst, bus) -> None:
    message = bus.pop_filtered(gst.MessageType.ERROR)
    if message is not None:
        error, debug = message.parse_error()
        detail = f" ({debug})" if debug else ""
        raise RuntimeError(f"NVDEC file decode failed at {message.src.get_name()}: {error}{detail}")


def _pull_sample(gst, sink, bus, stop: Event | None):
    if stop is None:
        return sink.emit("try-pull-sample", 5 * gst.SECOND)
    deadline = monotonic() + 5.0
    # Poll only while waiting so consumer failure can close a stalled decoder promptly.
    while not stop.is_set():
        sample = sink.emit("try-pull-sample", gst.SECOND // 10)
        if sample is not None:
            return sample
        _check_bus(gst, bus)
        if sink.get_property("eos") or monotonic() >= deadline:
            break
    return None


def _selected_bgr(gst, gst_video, sample):
    try:
        import cv2
        import numpy as np
    except ImportError as exc:
        raise RuntimeError("OpenCV and NumPy are required for NVDEC file frame conversion.") from exc

    caps = sample.get_caps()
    info = gst_video.VideoInfo.new_from_caps(caps)
    if info is None or info.finfo.name != "BGRx" or min(info.width, info.height) <= 0:
        raise RuntimeError(f"Expected a valid system-memory BGRx frame, received {caps.to_string()}.")
    width, height = info.width, info.height
    buffer = sample.get_buffer()
    meta = gst_video.buffer_get_video_meta(buffer)
    layout = meta if meta is not None else info
    stride, offset = layout.stride[0], layout.offset[0]
    mapped, mapping = buffer.map(gst.MapFlags.READ)
    if not mapped:
        raise RuntimeError("Could not map the selected NVDEC video buffer.")
    try:
        data = memoryview(mapping.data)
        row_bytes = width * 4
        if stride < row_bytes or offset < 0 or offset + stride * (height - 1) + row_bytes > len(data):
            raise RuntimeError("Selected NVDEC frame has an invalid stride or byte range.")
        bgrx = np.ndarray((height, width, 4), dtype=np.uint8, buffer=data, offset=offset,
                          strides=(stride, 4, 1))
        return cv2.cvtColor(bgrx, cv2.COLOR_BGRA2BGR)
    finally:
        buffer.unmap(mapping)


class NvdecHevcFileSource:
    """Decode in order with no seeks or drops and convert only sampled frames to owned BGR."""

    def __init__(self, path: str | Path, *, source_id: str | None = None, sample_hz: float,
                 from_s: float | None = None, until_s: float | None = None) -> None:
        self.path = Path(path).resolve()
        if self.path.suffix.lower() != ".mp4" or not self.path.is_file():
            raise ValueError("NVDEC file input requires an existing local HEVC MP4.")
        if not math.isfinite(sample_hz) or sample_hz <= 0:
            raise ValueError("NVDEC file input requires a positive finite sampling rate.")
        if any(value is not None and (not math.isfinite(value) or value < 0) for value in (from_s, until_s)):
            raise ValueError("File windows require finite, nonnegative source times.")
        if until_s is not None and until_s <= (from_s or 0.0):
            raise ValueError("File window end must follow its start.")
        self.source_id = source_id or self.path.stem
        self.sample_hz, self.from_s, self.until_s = sample_hz, from_s, until_s
        self.stats: dict[str, object] = {}

    def __iter__(self) -> Iterator[FramePacket]:
        return self._packets()

    def prefetch_packets(self, stop: Event) -> Generator[FramePacket, None, None]:
        return self._packets(stop=stop)

    def _packets(self, *, stop: Event | None = None) -> Generator[FramePacket, None, None]:
        gst, gst_video = _load_gstreamer()
        for name in _ELEMENTS:
            if gst.ElementFactory.find(name) is None:
                raise RuntimeError(f"NVDEC file input requires the GStreamer element {name}.")
        try:
            pipeline = gst.parse_launch(_GRAPH)
        except Exception as exc:
            raise RuntimeError(f"Could not construct the GStreamer NVDEC file pipeline: {exc}") from exc

        unexpected_video_pads = []

        def note_video_pad(_demux, pad):
            name = pad.get_name()
            if name.startswith("video_") and name != "video_0":
                unexpected_video_pads.append(name)

        self.stats = {"decoded_frames": 0, "last_decoded_timestamp_s": None,
                      "decode_backend": "gstreamer_nvv4l2decoder_hevc", "source_clock": _SOURCE_CLOCK,
                      "appsink_max_buffers": 2}
        if self.from_s is not None or self.until_s is not None:
            self.stats.update(window_from_s=self.from_s, window_until_s=self.until_s)
        try:
            pipeline.get_by_name("source").set_property("location", str(self.path))
            pipeline.get_by_name("demux").connect("pad-added", note_video_pad)
            sink = pipeline.get_by_name("decoded")
            bus = pipeline.get_bus()
            if pipeline.set_state(gst.State.PLAYING) == gst.StateChangeReturn.FAILURE:
                _check_bus(gst, bus)
                raise RuntimeError("The GStreamer NVDEC pipeline could not start playback.")
            previous_pts, next_slot, frame_index = -1, 0, 0
            while stop is None or not stop.is_set():
                _check_bus(gst, bus)
                sample = _pull_sample(gst, sink, bus, stop)
                if stop is not None and stop.is_set():
                    break
                if unexpected_video_pads:
                    raise RuntimeError("NVDEC file input supports exactly one video track in the MP4.")
                if sample is None:
                    _check_bus(gst, bus)
                    if sink.get_property("eos"):
                        break
                    raise RuntimeError("Timed out waiting for a decoded NVDEC file frame.")

                pts = sample.get_buffer().pts
                segment = sample.get_segment()
                if pts == gst.CLOCK_TIME_NONE or segment is None or segment.format != gst.Format.TIME:
                    raise RuntimeError(f"Missing a valid NVDEC file PTS or time segment at frame {frame_index}.")
                source_pts = segment.to_stream_time(gst.Format.TIME, pts)
                if source_pts == gst.CLOCK_TIME_NONE or source_pts <= previous_pts:
                    raise RuntimeError(f"NVDEC file presentation times must strictly increase at frame {frame_index}.")
                previous_pts = source_pts
                timestamp_s = source_pts / gst.SECOND
                if self.until_s is not None and timestamp_s >= self.until_s:
                    break
                self.stats.update(decoded_frames=frame_index + 1, last_decoded_timestamp_s=timestamp_s)
                slot = _source_sample_slot(timestamp_s, self.sample_hz)
                if slot >= next_slot and (self.from_s is None or timestamp_s >= self.from_s):
                    next_slot = slot + 1
                    image = _selected_bgr(gst, gst_video, sample)
                    del sample  # The consumer only retains the independent packed BGR image.
                    yield FramePacket(frame_index, timestamp_s, self.source_id, image)
                else:
                    del sample
                frame_index += 1
            _check_bus(gst, bus)
        finally:
            sample = None  # Return any last raw buffer before shutting down the pipeline.
            pipeline.set_state(gst.State.NULL)
