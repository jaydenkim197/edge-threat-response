import json
import unittest
from dataclasses import replace
from pathlib import Path

from edge_threat_response.config import PipelineConfig, load_pipeline_config
from edge_threat_response.domain import BBox, Detection, FrameDetections, FrameStatus
from edge_threat_response.pipeline import ThreatPipeline


BASE_CONFIG = Path(__file__).resolve().parents[1] / "configs/replay/p430-cctv-b5-d1.json"


def _holder(x, *, grip=(34, 57, .9), other=(6, 16, .9)):
    wrists = tuple((x + wrist_x, wrist_y, confidence) for wrist_x, wrist_y, confidence in (grip, other))
    return Detection("person", .95, BBox(x, 0, x + 40, 100), wrists=wrists)


def _knife(x):
    return Detection("knife", .95, BBox(x, 55, x + 8, 60))


def _holding(x=0):
    return _holder(x), _knife(x + 30)


def _run(scenes, *, retain_unknown=True, temporal_k=2):
    config = replace(load_pipeline_config(BASE_CONFIG), require_observed_pickup=True, reassociate_observed_events=True,
                     retain_unknown_event_history=retain_unknown, temporal_k=temporal_k)
    pipeline = ThreatPipeline(config)
    return [pipeline.process(FrameDetections(index, index / 4, "fixture", FrameStatus.VALID, detections))
            for index, detections in enumerate(scenes)]


def _alerts(results):
    return [item.frame.frame_index for item in results if item.event is not None]


def _history(results):
    return [(result.frame.frame_index, row["event_history_state"], row["event_history_reason"])
            for result in results for row in result.evidence.pair_tracks if "event_history_state" in row]


class UnknownPossessionHistoryTests(unittest.TestCase):
    def test_option_requires_reassociation_and_is_separate_from_old_bridge(self):
        data = json.loads(BASE_CONFIG.read_text(encoding="utf-8"))
        tracking = data["pair_tracking"]
        tracking["retain_unknown_event_history"] = True
        with self.assertRaises(ValueError):
            PipelineConfig.from_dict(data)
        tracking["reassociate_observed_events"] = True
        self.assertTrue(PipelineConfig.from_dict(data).retain_unknown_event_history)
        tracking["bridge_confirmed_event_gaps"] = True
        with self.assertRaises(ValueError):
            PipelineConfig.from_dict(data)

    def test_short_missing_wrist_holder_and_knife_retains_history_without_positive_votes(self):
        missing_wrist = (_holder(0, grip=(34, 57, .01)), _knife(30))
        scenes = [_holding(), _holding(), missing_wrist, (), (_holder(13),), (_holder(20),),
                  _holding(25), _holding(28)]
        baseline, candidate = _run(scenes, retain_unknown=False), _run(scenes)
        self.assertEqual([1, 7], _alerts(baseline))
        self.assertEqual([1], _alerts(candidate))
        self.assertTrue(all(left.transition == right.transition for left, right in zip(baseline, candidate)))
        self.assertTrue(all(left.evidence.associations == right.evidence.associations
                            for left, right in zip(baseline, candidate)))
        self.assertIn((2, "UNKNOWN", "wrist_unobserved"), _history(candidate))
        self.assertIn((3, "UNKNOWN", "holder_unobserved"), _history(candidate))
        self.assertIn((4, "UNKNOWN", "knife_unobserved"), _history(candidate))
        self.assertIn((7, "OBSERVED", "continuity_reestablished"), _history(candidate))
        for frame, votes in ((6, 1), (7, 2)):
            [record] = [row for row in candidate[frame].evidence.pair_tracks
                        if row.get("state") is not None and row.get("cue") == "wrist_near"]
            self.assertEqual(votes, record["positive_votes"])

    def test_same_id_reconnect_after_unknown_can_be_reassociated(self):
        uncertain_grip = (_holder(0, grip=(34, 57, .01)), _knife(30))
        scenes = [_holding()] * 2 + [uncertain_grip] * 4 + [_holding()] * 2
        baseline, candidate = _run(scenes, retain_unknown=False), _run(scenes)
        self.assertEqual([1, 7], _alerts(baseline))
        first_id = next(row["knife_track_id"] for row in baseline[1].evidence.pair_tracks if row.get("cue") == "wrist_near")
        last_id = next(row["knife_track_id"] for row in baseline[7].evidence.pair_tracks if row.get("cue") == "wrist_near")
        self.assertEqual(first_id, last_id)
        self.assertEqual([1], _alerts(candidate))
        self.assertIn((7, "OBSERVED", "continuity_reestablished"), _history(candidate))

    def test_same_id_reconnect_remains_eligible_until_fresh_k_of_n_confirmation(self):
        uncertain_grip = (_holder(0, grip=(34, 57, .01)), _knife(30))
        scenes = [_holding()] * 3 + [uncertain_grip] * 4 + [_holding()] * 3
        baseline = _run(scenes, retain_unknown=False, temporal_k=3)
        candidate = _run(scenes, temporal_k=3)
        self.assertEqual([2, 9], _alerts(baseline))
        self.assertEqual([2], _alerts(candidate))
        self.assertIn((8, "OBSERVED", "continuity_reestablished"), _history(candidate))
        self.assertTrue(all(left.transition == right.transition for left, right in zip(baseline, candidate)))
        [link] = [row for row in candidate[9].evidence.pair_tracks if "event_reassociated_from_knife_track_id" in row]
        self.assertEqual(3, link["positive_votes"])
        self.assertEqual(link["knife_track_id"], link["event_reassociated_from_knife_track_id"])

    def test_ambiguous_current_frame_cannot_use_previous_compatible_new_id(self):
        ambiguous = _holder(28, other=(31, 56, .9)), _knife(58)
        scenes = [_holding(), _holding(), (_holder(12),), _holding(25), ambiguous]
        candidate = _run(scenes)
        self.assertEqual([1, 4], _alerts(candidate))
        self.assertIsNotNone(candidate[4].event.selected_association)

    def test_missing_sample_between_return_observations_does_not_supply_continuity(self):
        scenes = [_holding(), _holding(), (_holder(12),), _holding(25), (_holder(26),), _holding(28)]
        candidate = _run(scenes)
        self.assertEqual([1, 5], _alerts(candidate))
        self.assertFalse(any(reason == "continuity_reestablished" for _, _, reason in _history(candidate)))

    def test_persistent_unknown_does_not_renew_last_real_observation_deadline(self):
        scenes = [_holding()] * 2 + [(_holder(0),)] * 13 + [_holding(25), _holding(28)]
        candidate = _run(scenes)
        self.assertEqual([1, 16], _alerts(candidate))
        self.assertEqual([(14, "EXPIRED", "unknown_timeout")], [row for row in _history(candidate) if row[1] == "EXPIRED"])

    def test_stable_visible_release_clears_history_and_arm_is_allowed_again(self):
        release = _holder(0, grip=(9, 12, .9)), _knife(30)
        scenes = [_holding()] * 2 + [release] * 4 + [_holding(25), _holding(28)]
        candidate = _run(scenes)
        self.assertEqual([1, 7], _alerts(candidate))
        self.assertTrue(any(state == "CLOSED" and reason == "observed_release" for _, state, reason in _history(candidate)))

    def test_visible_other_owner_on_same_knife_emits_independently(self):
        transfer = (_holder(0, grip=(9, 12, .9)), _holder(80, grip=(-46, 57, .9)), _knife(30))
        candidate = _run([_holding()] * 2 + [transfer] * 2)
        self.assertEqual([1, 3], _alerts(candidate))
        self.assertEqual(transfer[1], candidate[3].event.selected_association.person)
        self.assertTrue(any(state == "CLOSED" and reason == "observed_owner_change"
                            for _, state, reason in _history(candidate)))

    def test_new_owner_notification_closes_unknown_prior_owner_before_observed_handback(self):
        original_holder, knife = _holding()
        receiver = _holder(80, grip=(-46, 57, .9))
        original_wrists_unobserved = _holder(0, grip=(9, 12, .01), other=(6, 16, .01))
        scenes = ([_holding()] * 2 + [(receiver, knife)] * 2
                  + [(original_wrists_unobserved, receiver, knife)] * 2 + [_holding()] * 2)
        baseline, candidate = _run(scenes, retain_unknown=False), _run(scenes)
        self.assertEqual([1, 3, 7], _alerts(baseline))
        self.assertEqual([1, 3, 7], _alerts(candidate))
        self.assertIn((3, "CLOSED", "observed_owner_change"), _history(candidate))
        self.assertEqual(receiver, candidate[3].event.selected_association.person)
        self.assertEqual(original_holder, candidate[7].event.selected_association.person)
        self.assertTrue(all(left.transition == right.transition for left, right in zip(baseline, candidate)))

    def test_distinct_covisible_knife_is_never_merged_with_the_original_event(self):
        separate_knives = _holder(0, other=(58, 57, .9)), _knife(30), _knife(54)
        scenes = [_holding(), _holding(), separate_knives, (_holder(7),), (_holder(14),), _holding(25), _holding(28)]
        candidate = _run(scenes)
        self.assertEqual([1, 6], _alerts(candidate))
        self.assertIn((2, "CLOSED", "observed_distinct_knife"), _history(candidate))
        first_old = next(row["knife_track_id"] for row in candidate[1].evidence.pair_tracks if row.get("cue") == "wrist_near")
        [coexisting_new] = [row["knife_track_id"] for row in candidate[2].evidence.pair_tracks
                            if row.get("cue") == "wrist_near" and row["knife_track_id"] != first_old]
        [later_alert] = [row["knife_track_id"] for row in candidate[6].evidence.pair_tracks if row.get("cue") == "wrist_near"]
        self.assertEqual(coexisting_new, later_alert)

    def test_overlapping_covisible_boxes_remain_unknown_and_can_resolve(self):
        overlapping_boxes = (*_holding(), _knife(32))
        scenes = [_holding(), _holding(), overlapping_boxes, (_holder(7),), (_holder(14),), _holding(25), _holding(28)]
        baseline, candidate = _run(scenes, retain_unknown=False), _run(scenes)
        self.assertEqual([1, 6], _alerts(baseline))
        self.assertEqual([1], _alerts(candidate))
        self.assertIn((2, "UNKNOWN", "knife_ambiguous"), _history(candidate))
        self.assertIn((6, "OBSERVED", "continuity_reestablished"), _history(candidate))
