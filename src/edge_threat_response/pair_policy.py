from __future__ import annotations

from dataclasses import dataclass, replace
from itertools import count
import math

from .config import PipelineConfig
from .domain import AlertState, AssociationResult, BBox, Detection, TemporalResult
from .state_machine import AlertStateMachine, StateTransition
from .temporal import KOfNBuffer


# A history-only horizon. Neither missed votes nor object track longevity extends it.
_UNKNOWN_EVENT_HISTORY_MAX_AGE_S = 3.0


@dataclass
class _ObjectTrack:
    box: BBox
    scale: float
    last_seen_s: float
    unattended_box: BBox | None = None
    unattended_samples: int = 0
    owner_id: int | None = None

    def resting_at(self, current: BBox) -> bool:
        if self.unattended_box is None:
            return False
        return math.dist(current.center, self.unattended_box.center) <= max(4.0, 0.55 * self.unattended_box.diagonal)


@dataclass
class _PairTrack:
    votes: KOfNBuffer
    machine: AlertStateMachine
    last_update_s: float
    pending: bool = False
    wrist_votes: KOfNBuffer | None = None


@dataclass
class _WristGuard:
    knife_id: int
    last_box: BBox
    release_streak: int = 0


@dataclass(frozen=True)
class _HandObservation:
    time_s: float
    knife_id: int
    wrist_id: int
    wrist_position: tuple[float, float]
    knife_offset: tuple[float, float]
    knife_size: tuple[float, float]


@dataclass
class _ObservedEvent:
    last: _HandObservation
    confirmation_knife_id: int
    previous: _HandObservation | None = None
    post_alert_support: int = 0
    bridge_from_s: float | None = None
    unknown_reason: str | None = None
    return_observation: _HandObservation | None = None
    resume_same_pair: bool = False


@dataclass(frozen=True)
class _Candidate:
    owner_id: int | None
    knife_id: int
    association: AssociationResult
    cue: str

    def priority(self) -> tuple[bool, float, float]:
        # Direct wrist proximity takes precedence, then relative geometry and detector confidence.
        distance = self.association.normalized_distance
        return self.cue != "wrist_near", distance if distance is not None else math.inf, -self.association.knife.confidence


@dataclass(frozen=True)
class PairDecision:
    associations: tuple[AssociationResult, ...]
    temporal: TemporalResult
    transition: StateTransition
    selected: AssociationResult | None
    details: tuple[dict[str, object], ...]


class TrackedPairPolicy:
    """Short-lived hand-possession hypotheses for a fixed-camera sequence."""

    def __init__(self, config: PipelineConfig) -> None:
        self.config = config
        self.state = AlertState.CLEAR
        self._identity = count(1)
        self._people: dict[int, _ObjectTrack] = {}
        self._knives: dict[int, _ObjectTrack] = {}
        self._pairs: dict[tuple[int, int], _PairTrack] = {}
        self._wrist_guards: dict[int, _WristGuard] = {}
        self._observed_events: dict[int, _ObservedEvent] = {}
        self._events_awaiting_hand: dict[int, tuple[int, float]] = {}
        self._observed_pickup = None
        if config.require_observed_pickup:
            from .observed_pickup import ObservedPickupPolicy

            self._observed_pickup = ObservedPickupPolicy(max_gap_s=config.pair_vote_max_gap_s,
                                                        wrist_reach=config.wrist_max_distance_ratio)

    def process(self, people: tuple[Detection, ...], knives: tuple[Detection, ...], timestamp_s: float) -> PairDecision:
        people_ids = self._track(people, [person.bbox.height for person in people], self._people, timestamp_s, person=True)
        knife_scales = [_nearest_person_height(knife, people) for knife in knives]
        knife_ids = self._track(knives, knife_scales, self._knives, timestamp_s, person=False)
        if self._observed_pickup is not None:
            self._observed_pickup.prune(self._knives.keys())
        people_now = dict(zip(people_ids, people))
        knives_now = dict(zip(knife_ids, knives))
        candidates = tuple(self._candidate(knife, identity, people_now, timestamp_s) for identity, knife in knives_now.items())
        if self.config.guard_wrist_rearm:
            self._refresh_wrist_guards(candidates, people_now, knives_now)
            candidates = tuple(self._apply_wrist_guard(item, people_now, knives_now) for item in candidates)
        history_details = []
        reconnections = set()
        if self.config.retain_unknown_event_history:
            reconnections = self._advance_unknown_event_history(candidates, people_now, timestamp_s, history_details)
        elif self.config.reassociate_observed_events:
            self._advance_observed_events(candidates, people_now, timestamp_s)
        positives = {(item.owner_id, item.knife_id): item for item in candidates if item.association.associated}

        self._pairs = {key: pair for key, pair in self._pairs.items() if key[0] in self._people and key[1] in self._knives}
        for key in positives:
            if key not in self._pairs:
                self._pairs[key] = _PairTrack(
                    KOfNBuffer(k=self.config.temporal_k, n=self.config.temporal_n),
                    AlertStateMachine(rearm_clear_frames=self.config.rearm_clear_frames),
                    timestamp_s,
                    wrist_votes=KOfNBuffer(k=self.config.temporal_k, n=self.config.temporal_n)
                    if self.config.guard_wrist_rearm else None,
                )

        details, vote_results, pending = [], [], []
        for key, pair in self._pairs.items():
            if timestamp_s - pair.last_update_s > self.config.pair_vote_max_gap_s:
                pair.votes.reset()
                if pair.wrist_votes is not None:
                    pair.wrist_votes.reset()
            pair.last_update_s = timestamp_s
            current = positives.get(key)
            observed = key[0] in people_now and key[1] in knives_now
            votes = pair.votes.update(current is not None)
            # New confirmations require present evidence. Missing detections retain the
            # cooldown only inside the bounded tracking lifetime without imputing votes.
            confirmed = votes.confirmed and (current is not None or pair.machine.state is AlertState.CONFIRMED)
            wrist_upgrade = False
            if pair.wrist_votes is not None:
                wrist_now = current is not None and current.cue == "wrist_near"
                wrist_upgrade = pair.wrist_votes.update(wrist_now).confirmed and wrist_now and key[0] not in self._wrist_guards
                if wrist_upgrade and pair.machine.state is AlertState.COOLDOWN:
                    pair.machine = AlertStateMachine(rearm_clear_frames=self.config.rearm_clear_frames)
                if key[0] in self._wrist_guards and current is None:
                    confirmed = False
            candidate = current is not None or confirmed or (not observed and pair.machine.state is AlertState.COOLDOWN)
            transition = pair.machine.update(candidate=candidate, confirmed=confirmed)
            pair.pending = transition.after is AlertState.CONFIRMED and (pair.pending or transition.entered_confirmed or wrist_upgrade)
            reassociated_from = None
            if pair.pending and current is not None:
                reassociated_from = self._reassociate_confirmation(current, reconnections)
                if reassociated_from is None:
                    pending.append((key, current))
                else:
                    pair.pending = False
            vote_results.append(votes)
            detail = {"person_track_id": key[0], "knife_track_id": key[1], "state": transition.after.value,
                      "positive_votes": votes.true_count, "observed": observed, "cue": current.cue if current else None}
            if reassociated_from is not None:
                detail["event_reassociated_from_knife_track_id"] = reassociated_from
            details.append(detail)

        event = min(pending, key=lambda item: item[1].priority(), default=None)
        if event is not None:
            key, current = event
            self._pairs[key].pending = False
            if self.config.guard_wrist_rearm and current.cue == "wrist_near":
                self._wrist_guards[key[0]] = _WristGuard(key[1], current.association.knife.bbox)
            if self.config.reassociate_observed_events:
                if self.config.retain_unknown_event_history and self._hand_observation(current, people_now, timestamp_s):
                    for owner, history in tuple(self._observed_events.items()):
                        if owner != key[0] and history.last.knife_id == key[1]:
                            history_details.append(self._event_history_detail(owner, history, "CLOSED",
                                                                             "observed_owner_change"))
                            del self._observed_events[owner]
                self._start_observed_event(current, candidates, people_now, timestamp_s)
                if self.config.retain_unknown_event_history:
                    history = self._observed_events.get(key[0])
                    if history is not None:
                        history_details.append(self._event_history_detail(key[0], history, "OBSERVED", "alert_recorded"))
                    else:
                        history_details.append({"person_track_id": key[0], "knife_track_id": key[1],
                                                "event_history_state": "UNKNOWN", "event_history_reason": "alert_unanchored"})

        before = self.state
        states = {pair.machine.state for pair in self._pairs.values()}
        if self._wrist_guards:
            states.add(AlertState.COOLDOWN)
        self.state = next((state for state in (AlertState.CONFIRMED, AlertState.CANDIDATE, AlertState.COOLDOWN)
                           if state in states), AlertState.CLEAR)
        confirmed = self.state is AlertState.CONFIRMED
        transition = StateTransition(before, self.state, self.state in {AlertState.CONFIRMED, AlertState.CANDIDATE},
                                     confirmed, confirmed and before is not AlertState.CONFIRMED,
                                     before is AlertState.CONFIRMED and not confirmed, 0)
        details.extend({"person_track_id": item.owner_id, "knife_track_id": item.knife_id, "cue": item.cue}
                       for item in candidates if not item.association.associated)
        details.extend(history_details)
        temporal = max(vote_results, key=lambda vote: (vote.true_count, vote.value),
                       default=TemporalResult(False, 0, 0, self.config.temporal_k, self.config.temporal_n, False))
        return PairDecision(tuple(item.association for item in candidates), temporal, transition,
                            event[1].association if event else None, tuple(details))

    def _start_observed_event(self, item: _Candidate, candidates: tuple[_Candidate, ...],
                              people: dict[int, Detection], timestamp_s: float) -> None:
        owner = item.owner_id
        if owner is None:
            return
        self._observed_events.pop(owner, None)
        self._events_awaiting_hand.pop(owner, None)
        if sum(candidate.owner_id == owner and candidate.association.associated for candidate in candidates) != 1:
            return
        observation = self._hand_observation(item, people, timestamp_s)
        person = people[owner]
        if observation is not None and not self._has_ambiguous_knife(
            observation, candidates, item, person, person.wrists[observation.wrist_id],
        ):
            self._observed_events[owner] = _ObservedEvent(observation, item.knife_id)
        elif (
            (self.config.bridge_confirmed_event_gaps or self.config.retain_unknown_event_history)
            and self._ambiguous_same_holder_hand(item, candidates, people)
        ):
            self._events_awaiting_hand[owner] = item.knife_id, timestamp_s

    def _advance_unknown_event_history(
        self, candidates: tuple[_Candidate, ...], people: dict[int, Detection], timestamp_s: float,
        details: list[dict[str, object]],
    ) -> set[tuple[int, int]]:
        by_knife = {item.knife_id: item for item in candidates}
        reconnect = set()
        for owner, history in tuple(self._observed_events.items()):
            last = history.last
            if timestamp_s - last.time_s > _UNKNOWN_EVENT_HISTORY_MAX_AGE_S + 1e-9:
                details.append(self._event_history_detail(owner, history, "EXPIRED", "unknown_timeout"))
                del self._observed_events[owner]
                continue
            same_knife = by_knife.get(last.knife_id)
            person = people.get(owner)
            closure = self._observed_event_closure(same_knife, person, owner, people, timestamp_s)
            if closure is not None:
                details.append(self._event_history_detail(owner, history, "CLOSED", closure))
                del self._observed_events[owner]
                continue

            matches = [item for item in candidates if item.owner_id == owner and item.association.associated]
            other_id = self._observed_distinct_knife(same_knife, last, matches, people, timestamp_s)
            if other_id is not None:
                details.append(self._event_history_detail(owner, history, "CLOSED", "observed_distinct_knife", other_id))
                del self._observed_events[owner]
                continue
            reason = None
            observation = None
            if person is None:
                reason = "holder_unobserved"
            elif last.wrist_id >= len(person.wrists) or person.wrists[last.wrist_id][2] < self.config.wrist_min_confidence:
                reason = "wrist_unobserved"
            elif not matches:
                reason = "knife_unobserved" if same_knife is None else "relation_uncertain"
            elif len(matches) != 1 or (same_knife is not None and matches[0] is not same_knife):
                reason = "knife_ambiguous"
            else:
                item = matches[0]
                wrist = person.wrists[last.wrist_id]
                observation = self._hand_observation(item, people, timestamp_s)
                if observation is None or self._has_ambiguous_knife(last, candidates, item, person, wrist):
                    reason = "relation_uncertain"
                elif (not self._compatible_wrist_motion(history, observation.wrist_position, timestamp_s)
                      or not self._compatible_knife_observation(last, observation)):
                    reason = "continuity_uncertain"

            if reason is not None:
                history.return_observation = None
                history.resume_same_pair = False
                if history.unknown_reason != reason:
                    history.unknown_reason = reason
                    details.append(self._event_history_detail(owner, history, "UNKNOWN", reason))
                continue
            assert observation is not None
            needs_return = (history.unknown_reason is not None or observation.knife_id != last.knife_id
                            or timestamp_s - last.time_s > self.config.pair_vote_max_gap_s + 1e-9)
            if needs_return:
                history.resume_same_pair = False
                first = history.return_observation
                if (first is None or first.knife_id != observation.knife_id
                        or not 0 < timestamp_s - first.time_s <= self.config.pair_vote_max_gap_s + 1e-9
                        or not self._compatible_knife_observation(first, observation)):
                    history.return_observation = observation
                    if history.unknown_reason != "awaiting_return_support":
                        history.unknown_reason = "awaiting_return_support"
                        details.append(self._event_history_detail(owner, history, "UNKNOWN", "awaiting_return_support",
                                                                 observation.knife_id))
                    continue
                history.unknown_reason = None
                history.return_observation = None
                reconnect.add((owner, observation.knife_id))
                history.resume_same_pair = observation.knife_id == history.confirmation_knife_id
                details.append(self._event_history_detail(owner, history, "OBSERVED", "continuity_reestablished",
                                                         observation.knife_id))
                history.previous = first
            else:
                history.previous = last
                pair_key = owner, observation.knife_id
                pair = self._pairs.get(pair_key)
                if pair is not None and pair.machine.state is AlertState.CONFIRMED and not pair.pending:
                    history.resume_same_pair = False
                if history.resume_same_pair or observation.knife_id != history.confirmation_knife_id:
                    reconnect.add(pair_key)
            history.last = observation
        self._anchor_observed_hand(by_knife, candidates, people, timestamp_s, details)
        return reconnect

    def _observed_distinct_knife(
        self, same_knife: _Candidate | None, last: _HandObservation, matches: list[_Candidate],
        people: dict[int, Detection], timestamp_s: float,
    ) -> int | None:
        if len(matches) < 2 or same_knife not in matches:
            return None
        assert same_knife is not None
        observed = self._hand_observation(same_knife, people, timestamp_s)
        if observed is None or observed.wrist_id != last.wrist_id:
            return None
        box = same_knife.association.knife.bbox
        for candidate in matches:
            if candidate is same_knife:
                continue
            other = self._hand_observation(candidate, people, timestamp_s)
            other_box = candidate.association.knife.bbox
            if (other is not None and other.wrist_id != observed.wrist_id
                    and math.dist(box.center, other_box.center) > 0.8 * max(box.diagonal, other_box.diagonal)):
                return candidate.knife_id
        return None

    def _observed_event_closure(
        self, same_knife: _Candidate | None, person: Detection | None, owner: int,
        people: dict[int, Detection], timestamp_s: float,
    ) -> str | None:
        if same_knife is None or person is None:
            return None
        box = same_knife.association.knife.bbox
        distances = self._wrist_distances(person, box)
        both_clear = len(distances) == 2 and min(distances.values()) > self.config.wrist_max_distance_ratio
        if both_clear and same_knife.cue in {"known_resting_location", "observed_resting"}:
            return "observed_release"
        if both_clear and same_knife.owner_id != owner and self._hand_observation(same_knife, people, timestamp_s):
            return "observed_owner_change"
        return None

    @staticmethod
    def _event_history_detail(
        owner: int, history: _ObservedEvent, state: str, reason: str, current_id: int | None = None,
    ) -> dict[str, object]:
        return {"person_track_id": owner, "knife_track_id": history.last.knife_id,
                "event_history_state": state, "event_history_reason": reason,
                "event_history_alert_knife_track_id": history.confirmation_knife_id,
                "event_history_last_observed_s": history.last.time_s,
                "event_history_return_knife_track_id": current_id}

    def _advance_observed_events(self, candidates: tuple[_Candidate, ...], people: dict[int, Detection],
                                 timestamp_s: float) -> None:
        by_knife = {candidate.knife_id: candidate for candidate in candidates}
        for owner, history in tuple(self._observed_events.items()):
            last = history.last
            person = people.get(owner)
            gap_limit = (self.config.pair_track_max_age_s if history.post_alert_support >= 2
                         and history.bridge_from_s is None else self.config.pair_vote_max_gap_s)
            bridge_expired = (history.bridge_from_s is not None
                              and timestamp_s - history.bridge_from_s > self.config.pair_track_max_age_s)
            if person is None or timestamp_s - last.time_s > gap_limit or bridge_expired:
                del self._observed_events[owner]
                continue
            if last.knife_id != history.confirmation_knife_id and history.confirmation_knife_id in by_knife:
                # The original and replacement tracks reappeared simultaneously before the new confirmation.
                del self._observed_events[owner]
                continue

            previous_knife = by_knife.get(last.knife_id)
            if previous_knife is not None and (previous_knife.owner_id != owner or previous_knife.cue in {
                "wrist_far", "outside_reach", "known_resting_location", "observed_resting",
            }):
                del self._observed_events[owner]
                continue

            wrist = person.wrists[last.wrist_id] if last.wrist_id < len(person.wrists) else None
            if wrist is None or wrist[2] < self.config.wrist_min_confidence:
                del self._observed_events[owner]
                continue
            wrist_position = _relative_point(wrist[:2], person.bbox.center, person.bbox.diagonal)
            if not self._compatible_wrist_motion(history, wrist_position, timestamp_s):
                del self._observed_events[owner]
                continue

            current = [item for item in candidates if item.owner_id == owner and item.association.associated]
            selection = current[0] if len(current) == 1 else None
            if len(current) > 1 or self._has_ambiguous_knife(last, candidates, selection, person, wrist):
                del self._observed_events[owner]
                continue
            if selection is None:
                # Preserve the last real observation briefly while an observed hand is still compatible.
                continue
            observation = self._hand_observation(selection, people, timestamp_s)
            if observation is None or not self._compatible_knife_observation(last, observation):
                del self._observed_events[owner]
                continue
            if observation.knife_id != last.knife_id and history.post_alert_support >= 2:
                if history.bridge_from_s is not None:
                    # A second replacement before confirmation leaves no unique continuation.
                    del self._observed_events[owner]
                    continue
                history.bridge_from_s = last.time_s
            if self.config.bridge_confirmed_event_gaps and observation.knife_id == history.confirmation_knife_id:
                pair = self._pairs.get((owner, observation.knife_id))
                if pair is not None and pair.machine.state is AlertState.CONFIRMED:
                    history.post_alert_support = min(2, history.post_alert_support + 1)
            history.previous, history.last = last, observation
        if self.config.bridge_confirmed_event_gaps:
            self._anchor_observed_hand(by_knife, candidates, people, timestamp_s)

    def _anchor_observed_hand(self, by_knife: dict[int, _Candidate], candidates: tuple[_Candidate, ...],
                              people: dict[int, Detection], timestamp_s: float,
                              details: list[dict[str, object]] | None = None) -> None:
        for owner, (knife_id, notified_s) in tuple(self._events_awaiting_hand.items()):
            item = by_knife.get(knife_id)
            pair = self._pairs.get((owner, knife_id))
            if (item is None or item.owner_id != owner or pair is None or pair.machine.state is not AlertState.CONFIRMED
                    or timestamp_s - notified_s > self.config.pair_vote_max_gap_s
                    or sum(other.owner_id == owner and other.association.associated for other in candidates) != 1):
                del self._events_awaiting_hand[owner]
                continue
            observed = self._hand_observation(item, people, timestamp_s)
            person = people[owner]
            if observed is not None and not self._has_ambiguous_knife(
                observed, candidates, item, person, person.wrists[observed.wrist_id],
            ):
                self._observed_events[owner] = _ObservedEvent(observed, knife_id, post_alert_support=1)
                del self._events_awaiting_hand[owner]
                if details is not None:
                    details.append(self._event_history_detail(owner, self._observed_events[owner],
                                                             "OBSERVED", "alert_anchored"))
            elif not self._ambiguous_same_holder_hand(item, candidates, people):
                del self._events_awaiting_hand[owner]

    def _ambiguous_same_holder_hand(self, item: _Candidate, candidates: tuple[_Candidate, ...],
                                    people: dict[int, Detection]) -> bool:
        person = item.association.person
        if item.cue != "wrist_near" or person is None:
            return False
        box = item.association.knife.bbox
        threshold = self.config.wrist_max_distance_ratio
        if len(self._near_wrists(person, box)) != 2 or any(
            self._near_wrists(other, box) for identity, other in people.items() if identity != item.owner_id
        ):
            return False
        radius = min(threshold * person.bbox.diagonal, box.diagonal / 2)
        return not any(math.dist(other.association.knife.bbox.center, box.center) <= radius
                       for other in candidates if other is not item)

    def _hand_observation(self, item: _Candidate, people: dict[int, Detection],
                          timestamp_s: float) -> _HandObservation | None:
        person = item.association.person
        if item.cue != "wrist_near" or person is None:
            return None
        box = item.association.knife.bbox
        near = self._near_wrists(person, box)
        if len(near) != 1 or any(
            self._near_wrists(other, box) for identity, other in people.items() if identity != item.owner_id
        ):
            return None
        wrist = person.wrists[near[0]][:2]
        scale = person.bbox.diagonal
        return _HandObservation(timestamp_s, item.knife_id, near[0], _relative_point(wrist, person.bbox.center, scale),
                                _relative_point(box.center, wrist, scale), (box.width / scale, box.height / scale))

    def _near_wrists(self, person: Detection, box: BBox) -> list[int]:
        return [key for key, distance in self._wrist_distances(person, box).items()
                if distance <= self.config.wrist_max_distance_ratio]

    def _compatible_wrist_motion(self, history: _ObservedEvent, position: tuple[float, float],
                                 timestamp_s: float) -> bool:
        last, previous = history.last, history.previous
        tolerance = 2 * self.config.wrist_max_distance_ratio
        if math.dist(last.wrist_position, position) > tolerance:
            return False
        if previous is None or previous.time_s >= last.time_s:
            return True
        elapsed = min(1.0, (timestamp_s - last.time_s) / (last.time_s - previous.time_s))
        expected = tuple(current + (current - prior) * elapsed
                         for current, prior in zip(last.wrist_position, previous.wrist_position))
        return math.dist(expected, position) <= tolerance

    def _has_ambiguous_knife(self, last: _HandObservation, candidates: tuple[_Candidate, ...],
                             current: _Candidate | None, person: Detection, wrist: tuple[float, float, float]) -> bool:
        scale = person.bbox.diagonal
        expected = tuple(point + offset * scale for point, offset in zip(wrist[:2], last.knife_offset))
        radius = min(self.config.wrist_max_distance_ratio, math.hypot(*last.knife_size) / 2) * scale
        return any(math.dist(item.association.knife.bbox.center, expected) <= radius
                   for item in candidates if item is not current and (current is not None or item.knife_id != last.knife_id))

    def _compatible_knife_observation(self, previous: _HandObservation, current: _HandObservation) -> bool:
        tolerance = min(self.config.wrist_max_distance_ratio, math.hypot(*previous.knife_size) / 2,
                        math.hypot(*current.knife_size) / 2)
        return (previous.wrist_id == current.wrist_id
                and math.dist(previous.knife_offset, current.knife_offset) <= tolerance
                and all(2 / 3 <= now / prior <= 3 / 2 for prior, now in zip(previous.knife_size, current.knife_size)))

    def _reassociate_confirmation(self, current: _Candidate, reconnections: set[tuple[int, int]]) -> int | None:
        if current.owner_id is None:
            return None
        history = self._observed_events.get(current.owner_id)
        if history is None or current.knife_id != history.last.knife_id:
            return None
        previous_id = history.confirmation_knife_id
        if self.config.retain_unknown_event_history:
            if (current.owner_id, current.knife_id) not in reconnections:
                return None
            history.resume_same_pair = False
        elif previous_id == current.knife_id:
            return None
        history.confirmation_knife_id = current.knife_id
        history.post_alert_support = 0
        history.bridge_from_s = None
        return previous_id

    def _track(self, detections, scales, tracks: dict[int, _ObjectTrack], timestamp_s: float, *, person: bool) -> list[int]:
        for identity in tuple(tracks):
            if timestamp_s - tracks[identity].last_seen_s > self.config.pair_track_max_age_s:
                del tracks[identity]
        choices = []
        for index, (detection, scale) in enumerate(zip(detections, scales)):
            box = detection.bbox
            for identity, track in tracks.items():
                size = box.diagonal / track.box.diagonal
                if not 1 / 2.5 <= size <= 2.5:
                    continue
                allowance = max(4.0, 0.40 * max(scale, track.scale)) if person else max(
                    4.0, 1.2 * min(box.diagonal, track.box.diagonal), 0.18 * max(scale, track.scale))
                distance = math.dist(box.center, track.box.center)
                if distance <= allowance:
                    choices.append((distance / allowance + 0.1 * abs(math.log(size)), index, identity))
        assigned: dict[int, int] = {}
        used: set[int] = set()
        for _, index, identity in sorted(choices):
            if index not in assigned and identity not in used:
                assigned[index] = identity
                used.add(identity)
        identities = []
        for index, (detection, scale) in enumerate(zip(detections, scales)):
            identity = assigned.get(index)
            if identity is None:
                identity = next(self._identity)
                tracks[identity] = _ObjectTrack(detection.bbox, scale, timestamp_s)
            else:
                track = tracks[identity]
                track.box, track.scale, track.last_seen_s = detection.bbox, scale, timestamp_s
            identities.append(identity)
        return identities

    def _candidate(self, knife: Detection, identity: int, people: dict[int, Detection], timestamp_s: float) -> _Candidate:
        track = self._knives[identity]
        point = knife.bbox.center
        candidates = []
        reachable = False
        for owner_id, person in people.items():
            box = person.bbox
            inside = _within_reach(point, box, self.config.expanded_person_ratio)
            reachable |= inside
            distance = math.dist(point, box.center)
            distances = self._wrist_distances(person, knife.bbox)
            wrist_near = any(distance <= self.config.wrist_max_distance_ratio for distance in distances.values())
            wrist_far = len(distances) >= 2 and not wrist_near
            cue = ("wrist_near" if wrist_near else "wrist_far" if wrist_far else "geometry" if inside else "outside_reach")
            association = AssociationResult(knife, person, distance, distance / box.diagonal,
                                            box.expand_by_ratio(self.config.expanded_person_ratio).contains(point),
                                            wrist_near or (inside and not wrist_far))
            candidates.append(_Candidate(owner_id, identity, association, cue))

        if not track.resting_at(knife.bbox):
            track.unattended_box, track.unattended_samples = None, 0
        if not reachable and not any(item.association.associated for item in candidates):
            if track.unattended_box is None:
                track.unattended_box = knife.bbox
            track.unattended_samples += 1
        elif track.unattended_samples < 2:
            track.unattended_box, track.unattended_samples = None, 0

        def prefer(candidate: _Candidate) -> tuple[bool, bool, float, float]:
            indirect, distance, confidence = candidate.priority()
            # Small continuity preference breaks close geometry ties without overriding wrists.
            if candidate.owner_id == track.owner_id and math.isfinite(distance):
                distance *= 0.90
            return not candidate.association.associated, indirect, distance, confidence

        selected = min(candidates, key=prefer, default=_Candidate(
            None, identity, AssociationResult(knife, None, None, None, False, False), "no_person",
        ))
        if track.unattended_samples >= 2:
            association = selected.association
            selected = _Candidate(selected.owner_id, identity, AssociationResult(
                knife, association.person, association.center_distance, association.normalized_distance,
                association.center_in_expanded_person, False,
            ), "known_resting_location")
        if self._observed_pickup is not None:
            holder = selected.association.person
            cue = self._observed_pickup.assess(identity, knife.bbox, timestamp_s, selected.cue, holder,
                                              self._wrist_distances(holder, knife.bbox) if holder is not None else {})
            if cue is not None:
                selected = replace(selected, association=replace(selected.association, associated=False), cue=cue)
        if selected.association.associated:
            track.owner_id = selected.owner_id
        return selected

    def _wrist_distances(self, person: Detection, knife: BBox) -> dict[int, float]:
        return {index: _distance_to_box((x, y), knife) / person.bbox.diagonal
                for index, (x, y, confidence) in enumerate(person.wrists)
                if confidence >= self.config.wrist_min_confidence}

    def _refresh_wrist_guards(self, candidates: tuple[_Candidate, ...], people: dict[int, Detection],
                              knives: dict[int, Detection]) -> None:
        for owner, guard in tuple(self._wrist_guards.items()):
            if owner not in self._people:
                del self._wrist_guards[owner]
                continue
            person = people.get(owner)
            knife = knives.get(guard.knife_id)
            if person is not None and knife is None:
                nearby = [key for key, detection in knives.items() if math.dist(guard.last_box.center, detection.bbox.center)
                          <= max(4.0, 0.55 * guard.last_box.diagonal)]
                supported = [item.knife_id for item in candidates if item.owner_id == owner and item.cue == "wrist_near"]
                matches = nearby or supported
                if len(matches) == 1:
                    guard.knife_id = matches[0]
                    knife = knives[guard.knife_id]
            distances = self._wrist_distances(person, knife.bbox) if person is not None and knife is not None else {}
            release = len(distances) == 2 and all(item > self.config.wrist_max_distance_ratio for item in distances.values())
            guard.release_streak = guard.release_streak + 1 if release else 0
            if knife is not None:
                guard.last_box = knife.bbox
            if guard.release_streak >= self.config.rearm_clear_frames:
                del self._wrist_guards[owner]

    def _apply_wrist_guard(self, item: _Candidate, people: dict[int, Detection], knives: dict[int, Detection]) -> _Candidate:
        guard = self._wrist_guards.get(item.owner_id)
        if guard is None or not item.association.associated:
            return item
        pair = self._pairs.get((item.owner_id, item.knife_id))
        if item.knife_id == guard.knife_id and pair is not None and pair.machine.state is AlertState.CONFIRMED:
            return item
        old_knife = knives.get(guard.knife_id)
        if item.cue == "wrist_near" and old_knife is not None and guard.knife_id != item.knife_id:
            # Seeing two separate boxes at once and disjoint wrist support makes a second knife observable.
            person = people[item.owner_id]
            current_box = item.association.knife.bbox
            old_box = old_knife.bbox
            threshold = self.config.wrist_max_distance_ratio
            old_distances = self._wrist_distances(person, old_box)
            old_near = {wrist for wrist, distance in old_distances.items() if distance <= threshold}
            new_near = {wrist for wrist, distance in self._wrist_distances(person, current_box).items() if distance <= threshold}
            separate = math.dist(current_box.center, old_box.center) > 0.8 * max(current_box.diagonal, old_box.diagonal)
            if separate and (old_near or len(old_distances) == 2) and old_near.isdisjoint(new_near):
                return item
        return replace(item, association=replace(item.association, associated=False), cue="wrist_rearm_guard")


def _within_reach(point: tuple[float, float], person: BBox, expansion: float) -> bool:
    # Relative height limits the reach for narrow person boxes and rejects near-floor geometry.
    x, y = point
    horizontal = max(person.width * expansion, person.height * 0.24)
    return (person.x_min - horizontal <= x <= person.x_max + horizontal
            and person.y_min - 0.10 * person.height <= y <= person.y_max - 0.10 * person.height)


def _distance_to_box(point: tuple[float, float], box: BBox) -> float:
    x, y = point
    return math.hypot(max(box.x_min - x, 0, x - box.x_max), max(box.y_min - y, 0, y - box.y_max))


def _relative_point(point: tuple[float, float], origin: tuple[float, float], scale: float) -> tuple[float, float]:
    return (point[0] - origin[0]) / scale, (point[1] - origin[1]) / scale


def _nearest_person_height(knife: Detection, people: tuple[Detection, ...]) -> float:
    person = min(people, key=lambda item: math.dist(knife.bbox.center, item.bbox.center), default=None)
    return person.bbox.height if person else 0.0
