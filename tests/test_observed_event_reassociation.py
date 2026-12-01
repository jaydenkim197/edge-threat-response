import unittest
from dataclasses import replace
import json
from pathlib import Path

from edge_threat_response.config import PipelineConfig, load_pipeline_config
from edge_threat_response.domain import AlertState, BBox, Detection, FrameDetections, FrameStatus
from edge_threat_response.pipeline import ThreatPipeline


CONFIG_PATH = Path(__file__).resolve().parents[1] / "configs/replay/p430-cctv-b5-d1.json"


def holder(x, *, grip=(34, 57, .9), other=(6, 16, .9)):
    return Detection("person", .95, BBox(x, 0, x + 40, 100),
                     wrists=tuple((x + point[0], *point[1:]) for point in (grip, other)))


def knife(x, *, width=8, height=5):
    return Detection("knife", .95, BBox(x, 55, x + width, 55 + height))


def holding(x):
    return holder(x), knife(x + 30)


def run(scenes, *, enabled=True, bridge=False):
    config = replace(load_pipeline_config(CONFIG_PATH), reassociate_observed_events=enabled,
                     bridge_confirmed_event_gaps=bridge)
    pipeline = ThreatPipeline(config)
    return [pipeline.process(FrameDetections(i, i / 4, "fixture", FrameStatus.VALID, detections))
            for i, detections in enumerate(scenes)]


def event_frames(results):
    return [result.frame.frame_index for result in results if result.event is not None]


def reassociations(results):
    return [(result.frame.frame_index, item) for result in results for item in result.evidence.pair_tracks
            if "event_reassociated_from_knife_track_id" in item]


class ObservedEventReassociationTests(unittest.TestCase):
    def test_track_id_churn_with_short_knife_dropout_does_not_repeat_notification(self):
        scenes = [holding(0), holding(0), (holder(12),), holding(25), holding(28)]
        baseline = run(scenes, enabled=False)
        candidate = run(scenes)
        self.assertEqual([1, 4], event_frames(baseline))
        self.assertEqual([1], event_frames(candidate))
        self.assertEqual(candidate[3].evidence.associations, baseline[3].evidence.associations)
        self.assertEqual(candidate[4].evidence.associations, baseline[4].evidence.associations)
        [(frame, link)] = reassociations(candidate)
        self.assertEqual(4, frame)
        self.assertEqual("wrist_near", link["cue"])
        self.assertEqual(2, link["positive_votes"])
        this_pair = link["person_track_id"], link["knife_track_id"]
        first_new = next(item for item in candidate[3].evidence.pair_tracks
                         if (item["person_track_id"], item["knife_track_id"]) == this_pair)
        self.assertEqual(1, first_new["positive_votes"])
        self.assertNotEqual(link["knife_track_id"], link["event_reassociated_from_knife_track_id"])

    def test_visible_release_wrist_motion_and_missing_holder_break_continuity(self):
        for independent_observation in (
            (holder(0, grip=(9, 12, .9)), knife(30)),
            (holder(12, grip=(9, 12, .9)),),
            (holder(12, grip=(34, 57, .05)),),
            (),
        ):
            with self.subTest(observation=independent_observation):
                scenes = [holding(0), holding(0), independent_observation, holding(25), holding(28)]
                candidate = run(scenes)
                self.assertEqual([1, 4], event_frames(candidate))
                self.assertEqual([], reassociations(candidate))

    def test_same_pair_rearms_after_observed_release(self):
        released = holder(0, grip=(9, 12, .9)), knife(30)
        candidate = run([holding(0)] * 2 + [released] * 4 + [holding(0)] * 2)
        self.assertEqual([1, 7], event_frames(candidate))
        self.assertEqual([], reassociations(candidate))

    def test_long_loss_remains_an_independent_reacquisition(self):
        scenes = [holding(0)] * 2 + [(holder(x),) for x in (5, 10, 15, 20)] + [holding(25), holding(28)]
        self.assertEqual([1, 7], event_frames(run(scenes)))

    def test_new_holder_or_incompatible_knife_appearance_is_not_merged(self):
        sequences = (
            [holding(0), holding(0), (holder(12),), holding(200), holding(200)],
            [holding(0), holding(0), (holder(12),), (holder(25), knife(54, width=16)),
             (holder(28), knife(57, width=16))],
            [holding(0), holding(0), (holder(12),), (holder(25), knife(61)), (holder(28), knife(64))],
        )
        for scenes in sequences:
            with self.subTest(scenes=scenes):
                candidate = run(scenes)
                self.assertEqual([1, 4], event_frames(candidate))
                self.assertEqual([], reassociations(candidate))

    def test_competing_visible_knife_tracks_do_not_get_merged(self):
        scenarios = (
            [(holder(x, other=(6, 57, .9)), knife(x + 30), knife(x + 2)) for x in (25, 28)],
            [holding(25), (*holding(28), knife(30))],
        )
        for on_return in scenarios:
            with self.subTest(observation=on_return):
                scenes = [holding(0), holding(0), (holder(12),), *on_return]
                baseline, candidate = run(scenes, enabled=False), run(scenes)
                self.assertEqual(event_frames(baseline), event_frames(candidate))
                self.assertGreater(len(event_frames(candidate)), 1)
                self.assertEqual([], reassociations(candidate))

    def test_geometry_only_alert_does_not_anchor_continuity(self):
        geometry = replace(holder(0), wrists=()), knife(30)
        scenes = [geometry, geometry, (holder(12),), holding(25), holding(28)]
        candidate = run(scenes)
        self.assertEqual([1, 4], event_frames(candidate))
        self.assertEqual([], reassociations(candidate))

    def test_reassociation_does_not_change_pipeline_decision_state_or_evidence(self):
        scenes = [holding(0), holding(0), (holder(12),), holding(25), holding(28)]
        baseline, candidate = run(scenes, enabled=False), run(scenes)
        self.assertTrue(all(left.transition == right.transition for left, right in zip(baseline, candidate)))
        self.assertIs(AlertState.CONFIRMED, candidate[-1].transition.after)


class ConfirmedEventBridgeTests(unittest.TestCase):
    def test_config_requires_observed_event_reassociation(self):
        data = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
        options = data["pair_tracking"]
        options["bridge_confirmed_event_gaps"] = True
        with self.assertRaisesRegex(ValueError, "requires observed-event reassociation"):
            PipelineConfig.from_dict(data)
        options["reassociate_observed_events"] = True
        self.assertTrue(PipelineConfig.from_dict(data).bridge_confirmed_event_gaps)

    def test_later_unique_live_hand_support_bridges_a_125_second_gap_after_ambiguous_alert(self):
        ambiguous = holder(0, other=(31, 56, .9)), knife(30)
        scenes = ([ambiguous, ambiguous, holding(0), holding(0)]
                  + [(holder(x),) for x in (5, 10, 15, 20)] + [holding(25), holding(28)])
        self.assertEqual(1.25, (8 - 3) / 4)
        v1, v2 = run(scenes), run(scenes, bridge=True)
        self.assertEqual([1, 9], event_frames(v1))
        self.assertEqual([1], event_frames(v2))
        [(frame, detail)] = reassociations(v2)
        self.assertEqual((9, 2), (frame, detail["positive_votes"]))
        self.assertEqual([item.transition for item in v1], [item.transition for item in v2])

    def test_extended_bridge_requires_two_post_alert_observations(self):
        ambiguous = holder(0, other=(31, 56, .9)), knife(30)
        for fourth in ((holder(0),), ambiguous):
            with self.subTest(fourth=fourth):
                scenes = ([ambiguous, ambiguous, holding(0), fourth]
                          + [(holder(x),) for x in (5, 10, 15, 20)] + [holding(25), holding(28)])
                self.assertEqual([1, 9], event_frames(run(scenes, bridge=True)))

    def test_extended_bridge_rejects_missing_wrist_release_competing_hand_and_new_knife(self):
        prior = [holding(0)] * 4
        quiet_after = [(holder(x),) for x in (10, 15, 20)]
        replacements = [holding(25), holding(28)]
        scenarios = (
            ((holder(5, grip=(34, 57, .05)),), replacements),
            ((holder(0, grip=(9, 12, .9)), knife(30)), replacements),
            ((holder(5),), [holding(25), (holder(28, other=(31, 56, .9)), knife(58))]),
            ((holder(5),), [(holder(25), knife(55, width=16)), (holder(28), knife(58, width=16))]),
            ((holder(5),), [holding(25), (*holding(28), knife(30))]),
        )
        for interruption, reacquisition in scenarios:
            with self.subTest(interruption=interruption, reacquisition=reacquisition):
                results = run([*prior, interruption, *quiet_after, *reacquisition], bridge=True)
                self.assertEqual([1, 9], event_frames(results))
                self.assertEqual([], reassociations(results))

    def test_confirmation_beyond_original_track_lifetime_does_not_merge(self):
        scenes = ([holding(0)] * 4 + [(holder(i),) for i in range(5, 26, 3)]
                  + [holding(27), holding(30)])
        self.assertEqual((2.0, 2.25), ((11 - 3) / 4, (12 - 3) / 4))
        self.assertEqual([1, 12], event_frames(run(scenes, bridge=True)))
