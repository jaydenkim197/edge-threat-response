import unittest
from dataclasses import replace
from pathlib import Path

from edge_threat_response.config import load_pipeline_config
from edge_threat_response.domain import AblationMode, AlertState, BBox, Detection, FrameDetections, FrameStatus
from edge_threat_response.pipeline import ThreatPipeline


CONFIG = Path(__file__).resolve().parents[1] / "configs/replay/p430-cctv.json"


def person(x, wrists=()):
    return Detection("person", .95, BBox(x, 0, x + 40, 100), wrists=wrists)


def knife(x, y=55):
    return Detection("knife", .95, BBox(x, y, x + 8, y + 5))


def results(samples, mode=AblationMode.B5, *, guard_wrist_rearm=False):
    config = replace(load_pipeline_config(CONFIG).for_mode(mode), guard_wrist_rearm=guard_wrist_rearm)
    pipeline = ThreatPipeline(config)
    return [pipeline.process(FrameDetections(i, t, "fixed", FrameStatus.VALID, values))
            for i, (t, values) in enumerate(samples)]


class PairPolicyTests(unittest.TestCase):
    def test_alternating_different_person_and_knife_do_not_combine_votes(self):
        first, second = (person(0), knife(30)), (person(200), knife(230))
        frames = [(0, first), (.25, second), (.5, first)]
        self.assertEqual([1], [r.frame.frame_index for r in results(frames, AblationMode.B3) if r.event])
        tracked = [r.event for r in results(frames) if r.event]
        self.assertEqual([2], [event.frame_index for event in tracked])
        self.assertEqual(first[1], tracked[0].selected_association.knife)

    def test_new_relation_alerts_while_older_pair_is_still_confirmed(self):
        first, second = (person(0), knife(30)), (person(200), knife(230))
        frames = [(0, first), (.25, first), (.5, first + second), (.75, first + second)]
        tracked = results(frames)
        self.assertEqual([1], [r.frame.frame_index for r in results(frames, AblationMode.B3) if r.event])
        self.assertEqual([1, 3], [r.frame.frame_index for r in tracked if r.event])
        self.assertEqual(AlertState.CONFIRMED, tracked[3].transition.before)
        self.assertEqual(AlertState.CONFIRMED, tracked[3].transition.after)
        self.assertEqual(second[0], tracked[3].event.selected_association.person)
        self.assertEqual(second[1], tracked[3].event.selected_association.knife)

    def test_different_relation_does_not_wait_for_existing_cooldown(self):
        first, second = (person(0), knife(30)), (person(200), knife(230))
        frames = [(0, first), (.25, first), (.5, ()), (.75, second), (1., second)]
        self.assertEqual([1], [r.frame.frame_index for r in results(frames, AblationMode.B3) if r.event])
        tracked = results(frames)
        self.assertEqual([1, 4], [r.frame.frame_index for r in tracked if r.event])
        self.assertEqual(second[1], tracked[-1].event.selected_association.knife)

    def test_known_unattended_knife_waits_for_pickup_but_stationary_holding_can_alert(self):
        resting, lifted = knife(30), knife(43)
        real_sequence = [(0, (resting,)), (.25, (resting,)), (.5, (person(0), resting)),
                         (.75, (person(0), resting)), (1., (person(0), lifted)), (1.25, (person(0), lifted))]
        tracked = results(real_sequence)
        self.assertEqual([5], [r.frame.frame_index for r in tracked if r.event])
        self.assertIn("known_resting_location", [r["cue"] for r in tracked[3].evidence.pair_tracks])
        already_holding = [(0, (person(0), resting)), (.25, (person(0), resting))]
        self.assertIsNotNone(results(already_holding)[1].event)

    def test_wrist_proximity_can_select_another_owner_and_support_outstretched_holding(self):
        wearer = person(60, ((34., 57., .9), (80., 75., .9)))
        scene = (person(0), wearer, knife(30))
        result = results([(0, scene), (.25, scene)])[1]
        self.assertEqual(wearer, result.event.selected_association.person)
        self.assertFalse(result.event.selected_association.center_in_expanded_person)
        self.assertIn("wrist_near", [r["cue"] for r in result.evidence.pair_tracks])

    def test_two_visible_far_wrists_veto_but_occlusion_uses_geometry_fallback(self):
        delayed = person(0, ((0., 12., .9), (12., 10., .9)))
        ambiguous = person(0, ((0., 12., .9), (0., 0., .0)))
        blocked = (delayed, knife(30))
        accepted = (ambiguous, knife(30))
        self.assertIsNone(results([(0, blocked), (.25, blocked)])[1].event)
        self.assertIsNotNone(results([(0, accepted), (.25, accepted)])[1].event)

    def test_short_detection_loss_does_not_repeat_and_track_age_limits_old_history(self):
        scene = (person(0), knife(30))
        frames = [(0, scene), (.25, scene), (.5, scene[:1]), (.75, scene[:1]),
                  (1., scene), (1.25, scene), (4., scene), (4.25, scene)]
        self.assertEqual([1, 7], [r.frame.frame_index for r in results(frames) if r.event])

    def test_observed_release_can_rearm_the_same_pair_within_tracking_lifetime(self):
        holding = (person(0, ((34., 57., .9), (12., 10., .9))), knife(30))
        released = (person(0, ((0., 12., .9), (12., 10., .9))), knife(30))
        sequence = (holding, holding, released, released, released, released, holding, holding)
        tracked = results([(index / 4, scene) for index, scene in enumerate(sequence)])
        self.assertEqual([1, 7], [r.frame.frame_index for r in tracked if r.event])

    def test_idle_interval_cannot_combine_stale_confirmation_votes(self):
        scene = (person(0), knife(30))
        self.assertEqual([2], [r.frame.frame_index for r in results([(0, scene), (1., scene), (1.25, scene)])
                               if r.event])

    def test_wrist_guard_remembers_same_person_during_a_long_knife_only_loss(self):
        wearer = person(0, ((34., 57., .9), (12., 10., .9)))
        scene = (wearer, knife(30))
        sequence = [scene] * 2 + [(wearer,)] * 12 + [scene] * 3
        frames = [(index / 4, detections) for index, detections in enumerate(sequence)]
        self.assertEqual([1, 15], [r.frame.frame_index for r in results(frames) if r.event])
        guarded = results(frames, guard_wrist_rearm=True)
        self.assertEqual([1], [r.frame.frame_index for r in guarded if r.event])
        self.assertTrue(all(r.transition.after is AlertState.COOLDOWN for r in guarded[2:14]))
        self.assertIn("wrist_rearm_guard", [r["cue"] for r in guarded[14].evidence.pair_tracks])

    def test_wrist_guard_can_rearm_after_observed_release_or_person_exit(self):
        wearer = person(0, ((34., 57., .9), (12., 10., .9)))
        holding = (wearer, knife(30))
        released = (person(0, ((0., 12., .9), (12., 10., .9))), knife(30))
        for gap in ([(wearer,)] * 12 + [holding] * 3 + [released] * 4, [()] * 12):
            with self.subTest(gap_length=len(gap)):
                sequence = [holding] * 2 + gap + [holding] * 2
                frames = [(index / 4, scene) for index, scene in enumerate(sequence)]
                guarded = results(frames, guard_wrist_rearm=True)
                self.assertEqual([1, len(sequence) - 1], [r.frame.frame_index for r in guarded if r.event])

    def test_wrist_guard_does_not_block_another_person_or_a_distinct_supported_knife(self):
        wearer = person(0, ((34., 57., .9), (6., 57., .9)))
        first = (wearer, knife(30))
        for new_owner, new_knife in ((wearer, knife(2)), (person(200, ((234., 57., .9), (206., 57., .9))), knife(230))):
            with self.subTest(knife=new_knife.bbox):
                both = first + (new_knife,) if new_owner is wearer else first + (new_owner, new_knife)
                guarded = results([(0, first), (.25, first), (.5, both), (.75, both)], guard_wrist_rearm=True)
                self.assertEqual([1, 3], [r.frame.frame_index for r in guarded if r.event])
                self.assertEqual(new_knife, guarded[3].event.selected_association.knife)

    def test_geometry_notification_does_not_block_a_new_sustained_wrist_confirmation(self):
        geometry = (person(0), knife(30))
        wrist = (person(0, ((34., 57., .9), (12., 10., .9))), knife(30))
        frames = [(0, geometry), (.25, geometry), (.5, wrist), (.75, wrist), (1., wrist)]
        guarded = results(frames, guard_wrist_rearm=True)
        self.assertEqual([1, 3], [r.frame.frame_index for r in guarded if r.event])


if __name__ == "__main__":
    unittest.main()
