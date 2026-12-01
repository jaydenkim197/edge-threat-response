"""Constrain hand contact using current observations and a short resting reference."""

from dataclasses import dataclass
import math
from typing import Iterable

from .domain import BBox, Detection


@dataclass
class _Observation:
    box: BBox
    time_s: float
    separated: bool
    supported: bool
    rest: BBox | None = None


class ObservedPickupPolicy:
    def __init__(self, *, max_gap_s: float, wrist_reach: float) -> None:
        self._max_gap_s = max_gap_s
        self._wrist_reach = wrist_reach
        self._objects: dict[int, _Observation] = {}

    def prune(self, active: Iterable[int]) -> None:
        active_ids = set(active)
        self._objects = {identity: obs for identity, obs in self._objects.items() if identity in active_ids}

    def assess(
        self, identity: int, box: BBox, time_s: float, cue: str, holder: Detection | None,
        wrist_distances: dict[int, float],
    ) -> str | None:
        """Return a reason to withhold the current pair's vote, if any."""
        prior = self._objects.get(identity)
        if prior is not None and time_s - prior.time_s > self._max_gap_s + 1e-9:
            prior = None
        separated = cue in {"no_person", "outside_reach", "wrist_far", "known_resting_location"}
        contact = (
            cue == "wrist_near" and holder is not None and bool(wrist_distances)
            and min(wrist_distances.values()) <= min(
                self._wrist_reach, max(2.0, box.diagonal / 3) / holder.bbox.diagonal,
            )
        )
        rest = prior.rest if prior is not None else None
        supported = prior.supported if prior is not None else False
        if cue == "known_resting_location" and (rest is None or not _at_rest(rest, box)):
            rest = box
        if rest is None and prior is not None and prior.separated and _at_rest(prior.box, box):
            # A newly observed knife can be stationary and unattended before contact.
            # An already supported knife needs repeated observed separation to mark a release.
            if separated or not supported:
                rest = prior.box
                supported = False

        reason = None
        if rest is not None:
            if _at_rest(rest, box):
                reason = "observed_resting" if separated else "rest_contact_without_lift"
                supported = False
            elif contact:
                rest = None
            elif not separated:
                reason = "pickup_without_contact"
        if reason is None and cue == "wrist_near" and not contact:
            reason = "weak_wrist_contact"
        if reason is None and cue == "geometry" and len(wrist_distances) == 1:
            # The only observed hand is outside the ordinary wrist reach.
            # The other hand is unknown and supplies no positive relation evidence.
            reason = "single_wrist_far"
        self._objects[identity] = _Observation(box, time_s, separated, supported or (contact and reason is None), rest)
        return reason


def _at_rest(reference: BBox, current: BBox) -> bool:
    return math.dist(reference.center, current.center) <= max(4.0, 0.55 * reference.diagonal)
