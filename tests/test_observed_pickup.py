import unittest

from edge_threat_response.domain import BBox, Detection
from edge_threat_response.observed_pickup import ObservedPickupPolicy


class ObservedPickupTests(unittest.TestCase):
    knife = BBox(20, 42, 30, 54)
    lifted = BBox(39, 28, 49, 40)
    person = Detection("person", .9, BBox(0, 0, 50, 100))

    def setUp(self):
        self.policy = ObservedPickupPolicy(max_gap_s=.75, wrist_reach=.06)

    def observe(self, time, cue, box=None, distances=None):
        return self.policy.assess(1, box or self.knife, time, cue, self.person, distances or {})

    def test_table_contact_needs_displacement_and_wrist_support(self):
        far = {0: .10, 1: .2}
        near = {0: .02, 1: .2}
        self.assertIsNone(self.observe(0, "wrist_far", distances=far))
        self.assertEqual("rest_contact_without_lift", self.observe(.25, "wrist_near", distances=near))
        self.assertEqual("rest_contact_without_lift", self.observe(.5, "wrist_near", distances=near))
        self.assertEqual("pickup_without_contact", self.observe(.75, "geometry", self.lifted))
        self.assertIsNone(self.observe(1, "wrist_near", self.lifted, near))

    def test_initial_stationary_hold_and_extension_need_no_motion(self):
        for time in (0., .25, .5):
            self.assertIsNone(self.observe(time, "wrist_near", distances={0: .02, 1: .2}))

    def test_one_far_wrist_and_box_relative_weak_contact(self):
        self.assertEqual("single_wrist_far", self.observe(0, "geometry", distances={0: .08}))
        self.assertIsNone(self.observe(.25, "geometry"))
        self.assertEqual("weak_wrist_contact", self.observe(.5, "wrist_near", distances={0: .059, 1: .2}))

    def test_one_separation_sample_does_not_reclassify_existing_hold_as_rest(self):
        self.assertIsNone(self.observe(0, "wrist_near", distances={0: .02}))
        self.assertIsNone(self.observe(.25, "wrist_far", distances={0: .12, 1: .14}))
        self.assertIsNone(self.observe(.5, "wrist_near", distances={0: .02}))
        self.assertIsNone(self.observe(.75, "wrist_far", distances={0: .12, 1: .14}))
        self.assertEqual("observed_resting", self.observe(1, "wrist_far", distances={0: .12, 1: .14}))
        self.assertEqual("rest_contact_without_lift", self.observe(1.25, "wrist_near", distances={0: .02}))

    def test_expired_track_observation_does_not_veto_new_initial_hold(self):
        self.observe(0, "no_person")
        self.assertIsNone(self.observe(1, "wrist_near", distances={0: .02}))
        self.policy.prune([])
        self.assertIsNone(self.observe(1.25, "wrist_near", distances={0: .02}))
