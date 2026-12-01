import json
import tempfile
import unittest
from pathlib import Path
from threading import Event, current_thread
from types import SimpleNamespace
from unittest.mock import Mock, call, patch

from edge_threat_response.config import load_pipeline_config
from edge_threat_response.detector import CallableBackend, MappedDetector
from edge_threat_response.nvdec_file import NvdecHevcFileSource, _selected_bgr
from edge_threat_response.runtime import run_live_pipeline


SECOND = 1_000_000_000
CLOCK_TIME_NONE = (1 << 64) - 1
PIPELINE_CONFIG = Path(__file__).resolve().parents[1] / "configs/replay/development-v2.example.json"


def _sample(source_pts):
    return SimpleNamespace(
        get_buffer=lambda: SimpleNamespace(pts=source_pts + SECOND),
        get_segment=lambda: SimpleNamespace(format="TIME", to_stream_time=lambda _, pts: pts - SECOND),
    )


def _capture(samples, *, eos=True, pad_names=("video_0", "audio_0")):
    source, demux, sink, bus = Mock(), Mock(), Mock(), Mock()
    sink.emit.side_effect = samples
    sink.get_property.return_value = eos
    bus.pop_filtered.return_value = None
    pipeline = Mock()
    pipeline.get_bus.return_value = bus
    elements = {"source": source, "demux": demux, "decoded": sink}
    pipeline.get_by_name.side_effect = elements.__getitem__

    def set_state(state):
        if state == "PLAYING":
            _, callback = demux.connect.call_args.args
            for name in pad_names:
                callback(demux, SimpleNamespace(get_name=lambda: name))
        return "SUCCESS"

    pipeline.set_state.side_effect = set_state
    gst = SimpleNamespace(
        CLOCK_TIME_NONE=CLOCK_TIME_NONE, SECOND=SECOND, Format=SimpleNamespace(TIME="TIME"),
        State=SimpleNamespace(PLAYING="PLAYING", NULL="NULL"),
        StateChangeReturn=SimpleNamespace(FAILURE="FAILURE"), MessageType=SimpleNamespace(ERROR="ERROR"),
        ElementFactory=SimpleNamespace(find=Mock(return_value=object())),
        parse_launch=Mock(return_value=pipeline),
    )
    return gst, pipeline, sink, bus


class NvdecHevcFileTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.media = Path(self.temp.name) / "file with spaces.mp4"
        self.media.touch()

    def test_absolute_pts_window_and_empty_slots_convert_selected_frames_only(self):
        samples = [_sample(t) for t in (0, 100_000_000, 250_000_000, 350_000_000, 765_000_000, 1_000_000_000)]
        gst, pipeline, sink, _ = _capture(samples)
        source = NvdecHevcFileSource(self.media, source_id="fixture", sample_hz=4, from_s=.2, until_s=1)
        with patch("edge_threat_response.nvdec_file._load_gstreamer", return_value=(gst, None)), \
                patch("edge_threat_response.nvdec_file._selected_bgr", side_effect=("a", "b")) as convert:
            results = list(source)
        self.assertEqual([(2, .25, "fixture", "a"), (4, .765, "fixture", "b")],
                         [(f.frame_index, f.timestamp_s, f.source_id, f.image) for f in results])
        self.assertEqual([call(gst, None, samples[2]), call(gst, None, samples[4])], convert.call_args_list)
        self.assertEqual(6, sink.emit.call_count)
        self.assertEqual((5, .765), (source.stats["decoded_frames"], source.stats["last_decoded_timestamp_s"]))
        self.assertEqual(2, source.stats["appsink_max_buffers"])
        self.assertEqual([call("PLAYING"), call("NULL")], pipeline.set_state.call_args_list)

    def test_invalid_timestamps_fail_and_close_pipeline(self):
        invalid = SimpleNamespace(get_buffer=lambda: SimpleNamespace(pts=CLOCK_TIME_NONE), get_segment=lambda: None)
        for sample, error in ((invalid, "Missing a valid NVDEC file PTS"), (_sample(0), "strictly increase")):
            with self.subTest(error=error):
                gst, pipeline, _, _ = _capture([_sample(0), sample])
                source = NvdecHevcFileSource(self.media, sample_hz=4)
                with patch("edge_threat_response.nvdec_file._load_gstreamer", return_value=(gst, None)), \
                        patch("edge_threat_response.nvdec_file._selected_bgr", return_value=object()), \
                        self.assertRaisesRegex(RuntimeError, error):
                    list(source)
                self.assertEqual(call("NULL"), pipeline.set_state.call_args)

    def test_bus_error_has_priority_over_eos_and_pipeline_stops(self):
        gst, pipeline, _, bus = _capture([None])
        error = SimpleNamespace(parse_error=lambda: ("decode error", "extra context"),
                                src=SimpleNamespace(get_name=lambda: "decoder"))
        bus.pop_filtered.side_effect = [None, error]
        with patch("edge_threat_response.nvdec_file._load_gstreamer", return_value=(gst, None)), \
                self.assertRaisesRegex(RuntimeError, "decoder: decode error"):
            list(NvdecHevcFileSource(self.media, sample_hz=4))
        self.assertEqual(call("NULL"), pipeline.set_state.call_args)

    def test_multiple_video_tracks_are_rejected(self):
        gst, pipeline, _, _ = _capture([_sample(0)], pad_names=("video_0", "video_1"))
        with patch("edge_threat_response.nvdec_file._load_gstreamer", return_value=(gst, None)), \
                self.assertRaisesRegex(RuntimeError, "exactly one video track"):
            list(NvdecHevcFileSource(self.media, sample_hz=4))
        self.assertEqual(call("NULL"), pipeline.set_state.call_args)

    def test_max_frames_explicitly_closes_iterator_in_paced_runtime(self):
        detector = MappedDetector("empty", CallableBackend(lambda image: ()), {0: "knife"})
        config = load_pipeline_config(PIPELINE_CONFIG)
        for prefetch in (False, True):
            with self.subTest(prefetch=prefetch):
                gst, pipeline, sink, _ = _capture([_sample(0), _sample(250_000_000)])
                source = NvdecHevcFileSource(self.media, sample_hz=4)
                with patch("edge_threat_response.nvdec_file._load_gstreamer", return_value=(gst, None)), \
                        patch("edge_threat_response.nvdec_file._selected_bgr", return_value=object()):
                    result = run_live_pipeline(source, detector, config, output_dir=Path(self.temp.name)/str(prefetch),
                                               max_frames=1, pace_hz=4, prefetch_file=prefetch)
                self.assertEqual(1, sink.emit.call_count)
                self.assertEqual([call("PLAYING"), call("NULL")], pipeline.set_state.call_args_list)
                self.assertEqual(1, result["frame_count"])
                playback = result["file_playback_1x"]
                self.assertIn("GStreamer HEVC", playback["source_clock"])
                self.assertIn("bounded appsink", playback["timing_scope"])
                self.assertEqual(0, playback["application_queue_max_depth"])
                self.assertEqual(int(prefetch), playback["sampled_packet_lookahead_capacity"])
                self.assertEqual(2, playback["appsink_raw_frame_capacity"])

    def test_prefetched_nvdec_overlaps_inference_and_keeps_absolute_timeline(self):
        samples = [_sample(0), _sample(100_000_000), _sample(250_000_000), _sample(500_000_000)]
        gst, pipeline, sink, _ = _capture([*samples, None])
        source = NvdecHevcFileSource(self.media, sample_hz=4)
        next_ready = Event()
        first_seen = False
        converted = []

        def convert(_gst, _video, sample):
            converted.append(current_thread())
            if sample is samples[2]:
                next_ready.set()
            return sample

        def infer(image):
            nonlocal first_seen
            if image is samples[0]:
                if first_seen:
                    self.assertTrue(next_ready.wait(2))
                    self.assertEqual(2, len(converted))
                else:
                    self.assertFalse(next_ready.is_set())
                    first_seen = True
            return ()

        detector = MappedDetector("empty", CallableBackend(infer), {0: "knife"})
        output = Path(self.temp.name)/"prefetch"
        with patch("edge_threat_response.nvdec_file._load_gstreamer", return_value=(gst, None)), \
                patch("edge_threat_response.nvdec_file._selected_bgr", side_effect=convert):
            result = run_live_pipeline(source, detector, load_pipeline_config(PIPELINE_CONFIG),
                                       output_dir=output, pace_hz=4, prefetch_file=True)
        rows = [json.loads(line) for line in (output/"detections.jsonl").read_text().splitlines()]
        self.assertEqual([(0, 0.), (2, .25), (3, .5)], [(row["frame_index"], row["timestamp_s"]) for row in rows])
        self.assertEqual({"valid": 3}, result["frame_status_counts"])
        self.assertEqual(1, result["file_playback_1x"]["application_queue_max_depth"])
        self.assertEqual(0, result["file_playback_1x"]["missing_slots"])
        self.assertEqual([call("PLAYING"), call("NULL")], pipeline.set_state.call_args_list)
        self.assertTrue(all(item is converted[0] for item in converted))
        self.assertIsNot(current_thread(), converted[0])
        self.assertFalse(converted[0].is_alive())
        self.assertEqual([call("try-pull-sample", SECOND//10)] * 5, sink.emit.call_args_list)

    def test_cancelled_prefetch_unblocks_stalled_pull_and_closes_once(self):
        gst, pipeline, sink, _ = _capture([])
        stop = Event()
        first = _sample(0)

        def pull(_action, timeout):
            self.assertEqual(SECOND//10, timeout)
            if sink.emit.call_count == 1:
                return first
            stop.set()
            return None

        sink.emit.side_effect = pull
        source = NvdecHevcFileSource(self.media, sample_hz=4)
        with patch("edge_threat_response.nvdec_file._load_gstreamer", return_value=(gst, None)), \
                patch("edge_threat_response.nvdec_file._selected_bgr", return_value=object()):
            packets = source.prefetch_packets(stop)
            self.assertEqual(0, next(packets).frame_index)
            self.assertEqual([], list(packets))
            packets.close()
        self.assertEqual([call("PLAYING"), call("NULL")], pipeline.set_state.call_args_list)

    def test_selected_bgr_copies_padded_video_buffer_into_owned_contiguous_array(self):
        try:
            import cv2  # noqa: F401
            import numpy  # noqa: F401
        except ImportError:
            self.skipTest("OpenCV or NumPy unavailable")
        data = bytearray([0, 0, 1, 2, 3, 99, 4, 5, 6, 99, 0, 0, 7, 8, 9, 99, 10, 11, 12, 99])
        mapping = SimpleNamespace(data=data)
        buffer = Mock()
        buffer.map.return_value = True, mapping
        buffer.unmap.side_effect = lambda _: data.__setitem__(slice(None), bytes(len(data)))
        sample = SimpleNamespace(get_caps=lambda: object(), get_buffer=lambda: buffer)
        info = SimpleNamespace(width=2, height=2, finfo=SimpleNamespace(name="BGRx"), stride=[8], offset=[0])
        gst = SimpleNamespace(MapFlags=SimpleNamespace(READ="read"))
        gst_video = SimpleNamespace(VideoInfo=SimpleNamespace(new_from_caps=lambda _: info),
                                    buffer_get_video_meta=lambda _: SimpleNamespace(stride=[10], offset=[2]))
        array = _selected_bgr(gst, gst_video, sample)
        self.assertEqual([[[1, 2, 3], [4, 5, 6]], [[7, 8, 9], [10, 11, 12]]], array.tolist())
        self.assertTrue(array.flags.c_contiguous and array.flags.owndata)
        buffer.unmap.assert_called_once_with(mapping)
