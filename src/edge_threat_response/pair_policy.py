from __future__ import annotations

from dataclasses import dataclass, replace
from itertools import count
import math

from .config import PipelineConfig
from .domain import AlertState, AssociationResult, BBox, Detection, TemporalResult
from .state_machine import AlertStateMachine, StateTransition
from .temporal import KOfNBuffer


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

    def process(self, people: tuple[Detection, ...], knives: tuple[Detection, ...], timestamp_s: float) -> PairDecision:
        people_ids = self._track(people, [person.bbox.height for person in people], self._people, timestamp_s, person=True)
        knife_scales = [_nearest_person_height(knife, people) for knife in knives]
        knife_ids = self._track(knives, knife_scales, self._knives, timestamp_s, person=False)
        people_now = dict(zip(people_ids, people))
        knives_now = dict(zip(knife_ids, knives))
        candidates = tuple(self._candidate(knife, identity, people_now) for identity, knife in knives_now.items())
        if self.config.guard_wrist_rearm:
            self._refresh_wrist_guards(candidates, people_now, knives_now)
            candidates = tuple(self._apply_wrist_guard(item, people_now, knives_now) for item in candidates)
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
            if pair.pending and current is not None:
                pending.append((key, current))
            vote_results.append(votes)
            details.append({"person_track_id": key[0], "knife_track_id": key[1], "state": transition.after.value,
                            "positive_votes": votes.true_count, "observed": observed, "cue": current.cue if current else None})

        event = min(pending, key=lambda item: item[1].priority(), default=None)
        if event is not None:
            key, current = event
            self._pairs[key].pending = False
            if self.config.guard_wrist_rearm and current.cue == "wrist_near":
                self._wrist_guards[key[0]] = _WristGuard(key[1], current.association.knife.bbox)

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
        temporal = max(vote_results, key=lambda vote: (vote.true_count, vote.value),
                       default=TemporalResult(False, 0, 0, self.config.temporal_k, self.config.temporal_n, False))
        return PairDecision(tuple(item.association for item in candidates), temporal, transition,
                            event[1].association if event else None, tuple(details))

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

    def _candidate(self, knife: Detection, identity: int, people: dict[int, Detection]) -> _Candidate:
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


def _nearest_person_height(knife: Detection, people: tuple[Detection, ...]) -> float:
    person = min(people, key=lambda item: math.dist(knife.bbox.center, item.bbox.center), default=None)
    return person.bbox.height if person else 0.0
