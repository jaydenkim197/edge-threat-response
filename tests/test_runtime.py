import json
import sys
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from threading import Event, current_thread, enumerate as all_threads
from types import SimpleNamespace
from unittest.mock import Mock, patch

from edge_threat_response.config import load_pipeline_config
from edge_threat_response.detector import CallableBackend, MappedDetector, RawDetection
from edge_threat_response.media import CurrentFrameSnapshot, FramePacket, IterableFrameSource, OpenCVFrameSource
from edge_threat_response.runtime import _distribution, run_detection_stream, run_live_pipeline


ROOT = Path(__file__).resolve().parents[1]
PIPELINE_CONFIG = ROOT / "configs/replay/development-v2.example.json"


class RuntimeIntegrationTests(unittest.TestCase):
    def test_max_frames_does_not_consume_an_extra_input(self):
        seen=[]
        def frames():
            for index in range(2):
                seen.append(index)
                yield FramePacket(index,index/10,"fixture",object())
        detector=MappedDetector("empty",CallableBackend(lambda image:()),{0:"knife"})
        with tempfile.TemporaryDirectory() as temp:
            result=run_detection_stream(frames(),detector,output_dir=Path(temp),max_frames=1)
            self.assertEqual([0],seen)
            self.assertEqual(1,result["frame_count"])
            self.assertGreaterEqual(result["frame_processing_ms"]["p95"],0)

    def test_percentile_uses_nearest_rank_definition(self):
        self.assertEqual({"mean":10.5,"median":10.5,"p95":19,"max":20},_distribution(list(range(1,21))))
        self.assertEqual(3,_distribution([3])["p95"])

    def test_paced_file_keeps_original_slots_and_measures_late_completion(self):
        now = [10.0]
        costs = iter((0.6, 0.3, 0.1, 0.05))

        def advance(seconds):
            now[0] += seconds

        def predictions(image):
            advance(next(costs))
            return ()

        detector = MappedDetector("empty", CallableBackend(predictions), {0: "knife"})
        frames = IterableFrameSource(FramePacket(index, index / 4, "fixture", None) for index in (0, 2, 5))
        with tempfile.TemporaryDirectory() as temporary, \
                patch("edge_threat_response.runtime.time.perf_counter", side_effect=lambda: now[0]), \
                patch("edge_threat_response.runtime.time.sleep", side_effect=advance):
            output = Path(temporary)
            result = run_live_pipeline(frames, detector, load_pipeline_config(PIPELINE_CONFIG),
                                       output_dir=output, pace_hz=4)
            playback = result["file_playback_1x"]
            ticks = [json.loads(line) for line in (output / "latency.jsonl").read_text().splitlines()]
            self.assertEqual([0, 2, 5], [tick["frame_index"] for tick in ticks])
            self.assertEqual((6, 3, 3), (playback["scheduled_slot_count"], playback["processed_slot_count"], playback["missing_slots"]))
            self.assertEqual(1, playback["samples_over_one_period"])
            self.assertAlmostEqual(300, ticks[0]["source_due_to_output_ms"])
            self.assertAlmostEqual(50, ticks[-1]["source_due_to_output_ms"])
            self.assertAlmostEqual(600, playback["warmup_ms"])

    def test_prefetch_overlaps_decode_and_preserves_sample_order_and_logs(self):
        config = load_pipeline_config(PIPELINE_CONFIG)
        timestamps = [0.0, 100.0, 250.0, 251.0, 499.0, 520.0, 1001.0]
        selected = [0, 2, 5, 6]
        second_ready = Event()
        resumed = [False]
        captured_on, released_on = [], []
        now = [30.0]

        def advance(seconds):
            now[0] += seconds

        def predictions(image):
            if image == 0:
                if resumed[0]:
                    self.assertTrue(second_ready.wait(2), "next sample did not decode during inference")
                    self.assertEqual(2, prefetched.retrieve.call_count)
                else:
                    self.assertFalse(second_ready.is_set(), "lookahead started during warmup")
                    resumed[0] = True
            return ()

        def retrieve(index):
            captured_on.append(current_thread())
            if index == 2:
                second_ready.set()
            return True, index

        sequential = Mock()
        sequential.isOpened.return_value = True
        sequential.read.side_effect = [(True, i) for i in range(len(timestamps))] + [(False, None)]
        sequential.get.side_effect = timestamps
        prefetched = Mock()
        prefetched.isOpened.return_value = True
        prefetched.grab.side_effect = [True] * len(timestamps) + [False]
        prefetched.get.side_effect = timestamps
        retrieve_indices = iter(selected)
        prefetched.retrieve.side_effect = lambda: retrieve(next(retrieve_indices))
        prefetched.release.side_effect = lambda: released_on.append(current_thread())
        fake_cv2 = SimpleNamespace(VideoCapture=Mock(side_effect=[sequential, prefetched]), CAP_PROP_POS_MSEC=0)
        with tempfile.TemporaryDirectory() as temporary, patch.dict(sys.modules, {"cv2": fake_cv2}), \
                patch("edge_threat_response.runtime.time.perf_counter", side_effect=lambda: now[0]), \
                patch("edge_threat_response.runtime.time.sleep", side_effect=advance):
            root = Path(temporary)
            media = root / "input.mp4"
            media.touch()
            source = lambda: OpenCVFrameSource(media, sample_hz=4)
            plain_detector = MappedDetector("empty", CallableBackend(lambda image: ()), {0: "knife"})
            detector = MappedDetector("empty", CallableBackend(predictions), {0: "knife"})
            plain = run_live_pipeline(source(), plain_detector, config, output_dir=root / "plain", pace_hz=4)
            run = run_live_pipeline(source(), detector, config, output_dir=root / "prefetched", pace_hz=4,
                                    prefetch_file=True)
            for name in ("detections.jsonl", "decisions.jsonl"):
                self.assertEqual((root / "plain" / name).read_bytes(), (root / "prefetched" / name).read_bytes())
            ticks = [json.loads(line) for line in (root / "prefetched" / "latency.jsonl").read_text().splitlines()]
            self.assertEqual(list(zip(selected, (0.0, .25, .52, 1.001))),
                             [(tick["frame_index"], tick["timestamp_s"]) for tick in ticks])
            self.assertEqual(0, run["file_playback_1x"]["samples_over_one_period"])
            self.assertEqual(1, run["file_playback_1x"]["application_queue_max_depth"])
            self.assertTrue(run["file_playback_1x"]["file_prefetch"])
            self.assertNotIn("file_prefetch", plain["file_playback_1x"])
            self.assertEqual(4, prefetched.retrieve.call_count)
            prefetched.read.assert_not_called()
            self.assertEqual([captured_on[0]], released_on)
            self.assertTrue(all(t is captured_on[0] for t in captured_on))
            self.assertNotIn(captured_on[0], all_threads())

    def test_prefetch_propagates_decode_failure_and_releases_worker(self):
        config = load_pipeline_config(PIPELINE_CONFIG)
        detector = MappedDetector("empty", CallableBackend(lambda image: ()), {0: "knife"})
        capture = Mock()
        capture.isOpened.return_value = True
        capture.grab.side_effect = [True, True]
        capture.get.side_effect = [500.0, 750.0]
        capture.retrieve.side_effect = [(True, object()), (False, None)]
        released_on = []
        capture.release.side_effect = lambda: released_on.append(current_thread())
        fake_cv2 = SimpleNamespace(VideoCapture=Mock(return_value=capture), CAP_PROP_POS_MSEC=0)
        with tempfile.TemporaryDirectory() as temporary, patch.dict(sys.modules, {"cv2": fake_cv2}):
            output = Path(temporary) / "out"
            media = Path(temporary) / "input.mp4"
            media.touch()
            with self.assertRaisesRegex(RuntimeError, "Could not retrieve selected video frame 1"):
                run_live_pipeline(OpenCVFrameSource(media, sample_hz=4), detector, config, output_dir=output,
                                  pace_hz=4, prefetch_file=True)
            self.assertEqual(0, json.loads((output / "detections.jsonl").read_text())["frame_index"])
            self.assertFalse((output / "summary.json").exists())
        capture.release.assert_called_once_with()
        self.assertNotIn(released_on[0], all_threads())

    def test_prefetch_keeps_frame_limit_and_closes_on_consumer_error(self):
        config = load_pipeline_config(PIPELINE_CONFIG)
        detector = MappedDetector("empty", CallableBackend(lambda image: ()), {0: "knife"})
        for broken_consumer in (False, True):
            with self.subTest(broken_consumer=broken_consumer), tempfile.TemporaryDirectory() as temporary:
                next_started = Event()
                released_on = []
                main_thread = current_thread()
                capture = Mock()
                capture.isOpened.return_value = True
                capture.grab.side_effect = [True, True]
                capture.get.side_effect = [0.0, 250.0]
                capture.release.side_effect = lambda: released_on.append(current_thread())

                def retrieve():
                    if capture.retrieve.call_count == 2:
                        next_started.set()
                    return True, object()

                def consumer(*args, **kwargs):
                    self.assertTrue(next_started.wait(2))
                    raise RuntimeError("injected consumer failure")

                capture.retrieve.side_effect = retrieve
                media = Path(temporary) / "input.mp4"
                media.touch()
                source = OpenCVFrameSource(media, sample_hz=4)
                output = Path(temporary) / "out"
                fake_cv2 = SimpleNamespace(VideoCapture=Mock(return_value=capture), CAP_PROP_POS_MSEC=0)
                with patch.dict(sys.modules, {"cv2": fake_cv2}):
                    if broken_consumer:
                        with patch("edge_threat_response.runtime.process_live_frame", side_effect=consumer), \
                                self.assertRaisesRegex(RuntimeError, "injected consumer failure"):
                            run_live_pipeline(source, detector, config, output_dir=output, pace_hz=4, prefetch_file=True)
                    else:
                        result = run_live_pipeline(source, detector, config, output_dir=output, pace_hz=4,
                                                   prefetch_file=True, max_frames=1)
                        self.assertEqual(1, result["frame_count"])
                        self.assertEqual(0, result["file_playback_1x"]["application_queue_max_depth"])
                self.assertEqual(2 if broken_consumer else 1, capture.retrieve.call_count)
                capture.release.assert_called_once_with()
                self.assertIsNot(main_thread, released_on[0])
                self.assertNotIn(released_on[0], all_threads())

    def test_existing_output_is_preserved_before_reading_frames(self):
        config = load_pipeline_config(PIPELINE_CONFIG)
        detector = MappedDetector("empty",CallableBackend(lambda image:()),{0:"knife"})
        def forbidden_frames():
            raise AssertionError("Do not consume frames before validating the output")
            yield
        for live in (False,True):
            with self.subTest(live=live), tempfile.TemporaryDirectory() as temp:
                output = Path(temp)
                (output/"events.jsonl").write_bytes(b"previous evidence\n")
                with self.assertRaisesRegex(ValueError,"empty|existing|non-empty"):
                    if live:
                        run_live_pipeline(forbidden_frames(),detector,config,output_dir=output)
                    else:
                        run_detection_stream(forbidden_frames(),detector,output_dir=output)
                self.assertEqual(b"previous evidence\n",(output/"events.jsonl").read_bytes())

    def test_frame_evidence_is_flushed_before_source_interruption(self):
        config = load_pipeline_config(PIPELINE_CONFIG)
        detector = MappedDetector("empty",CallableBackend(lambda image:()),{0:"knife"})
        for live in (False,True):
            with self.subTest(live=live), tempfile.TemporaryDirectory() as temp:
                output = Path(temp)
                seen = {}
                def interrupted_frames():
                    yield FramePacket(0,0,"fixture",object())
                    path=output/"detections.jsonl"
                    seen["during"] = path.read_text() if path.exists() else ""
                    raise RuntimeError("injected source interruption")
                with self.assertRaisesRegex(RuntimeError,"source interruption"):
                    if live:
                        run_live_pipeline(interrupted_frames(),detector,config,output_dir=output)
                    else:
                        run_detection_stream(interrupted_frames(),detector,output_dir=output)
                self.assertEqual(0,json.loads(seen["during"])["frame_index"])
                self.assertEqual(1,len((output/"latency.jsonl").read_text().splitlines()))
                if live:
                    self.assertEqual(1,len((output/"decisions.jsonl").read_text().splitlines()))
                self.assertFalse((output/"summary.json").exists())

    def test_writes_canonical_detection_jsonl(self):
        detector = MappedDetector(
            "knife",
            CallableBackend(lambda image: (RawDetection(0, 0.9, (1, 1, 3, 4)),)),
            {0: "knife"},
        )
        frames = IterableFrameSource((FramePacket(0, 0.0, "fixture", object()),))
        with tempfile.TemporaryDirectory() as temporary_directory:
            output = Path(temporary_directory)

            summary = run_detection_stream(frames, detector, output_dir=output)

            row = json.loads((output / "detections.jsonl").read_text(encoding="utf-8"))
            self.assertEqual("valid", row["status"])
            self.assertEqual("knife", row["detections"][0]["label"])
            self.assertEqual(1, summary["detection_count"])
            self.assertTrue(summary["detections_sha256"])

    def test_live_pipeline_binds_real_frame_to_snapshot(self):
        def predictions(image):
            return (
                RawDetection(0, 0.95, (0, 0, 100, 200)),
                RawDetection(1, 0.90, (40, 80, 60, 120)),
            )

        detector = MappedDetector(
            "unified-fixture", CallableBackend(predictions), {0: "person", 1: "knife"}
        )
        frames = IterableFrameSource(
            FramePacket(index, index / 10, "fixture", f"image-{index}")
            for index in range(3)
        )
        config = load_pipeline_config(PIPELINE_CONFIG)
        with tempfile.TemporaryDirectory() as temporary_directory:
            output = Path(temporary_directory)
            # Replace OpenCV at the port boundary while retaining the same binding behavior.
            written = []
            original_init = CurrentFrameSnapshot.__init__

            def fixture_init(instance, output_dir, writer=None):
                original_init(
                    instance,
                    output_dir,
                    writer=lambda path, image: written.append((path, image)) is None,
                )

            with patch.object(CurrentFrameSnapshot, "__init__", fixture_init):
                summary = run_live_pipeline(frames, detector, config, output_dir=output)

            self.assertEqual(1, summary["event_count"])
            self.assertEqual(1, len(written))
            event = json.loads((output / "events.jsonl").read_text(encoding="utf-8"))
            self.assertEqual("captured", event["snapshot_status"])

    def test_parallel_jpeg_starts_before_detection_and_saves_only_trigger_frame(self):
        speculated = {index: Event() for index in (1, 3)}

        def encode(image):
            speculated[image].set()
            return True, f"jpeg-of-{image}".encode()

        def predictions(image):
            if image in speculated:
                self.assertTrue(speculated[image].wait(timeout=2))
            if image == 1:
                return ()
            return (
                RawDetection(0, .95, (0, 0, 100, 200)),
                RawDetection(1, .90, (40, 80, 60, 120)),
            )

        config = replace(load_pipeline_config(PIPELINE_CONFIG), temporal_k=2, temporal_n=2)
        detector = MappedDetector("parallel-fixture", CallableBackend(predictions), {0: "person", 1: "knife"})
        frames = (FramePacket(i, i / 4, "fixture", i) for i in range(4))
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp)
            with patch.object(CurrentFrameSnapshot, "encode_jpeg", side_effect=encode) as jpeg:
                summary = run_live_pipeline(frames, detector, config, output_dir=output, parallel_jpeg=True)
            self.assertEqual([1, 3], [call.args[0] for call in jpeg.call_args_list])
            event = json.loads((output / "events.jsonl").read_text(encoding="utf-8"))
            self.assertEqual(3, event["frame_index"])
            self.assertEqual(1, summary["snapshot_count"])
            self.assertEqual(0, summary["action_error_count"])
            self.assertTrue(summary["parallel_jpeg"])
            self.assertEqual([Path(event["snapshot_path"])], list((output / "snapshots").iterdir()))
            self.assertEqual(b"jpeg-of-3", Path(event["snapshot_path"]).read_bytes())

    def test_parallel_jpeg_failure_still_records_and_activates_alarm(self):
        config = replace(load_pipeline_config(PIPELINE_CONFIG), temporal_k=1, temporal_n=1)
        predictions = (
            RawDetection(0, .95, (0, 0, 100, 200)),
            RawDetection(1, .90, (40, 80, 60, 120)),
        )
        detector = MappedDetector("parallel-fixture", CallableBackend(lambda _: predictions), {0: "person", 1: "knife"})
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp)
            with patch.object(CurrentFrameSnapshot, "encode_jpeg", side_effect=OSError("encoder failure")):
                summary = run_live_pipeline(
                    [FramePacket(0, 0, "fixture", object())], detector, config,
                    output_dir=output, parallel_jpeg=True,
                )
            event = json.loads((output / "events.jsonl").read_text(encoding="utf-8"))
            self.assertEqual("failed", event["snapshot_status"])
            self.assertEqual(0, summary["snapshot_count"])
            self.assertEqual(1, summary["action_error_count"])
            self.assertTrue(summary["alarm_signals"][0]["active"])


if __name__ == "__main__":
    unittest.main()
