from __future__ import annotations

from dataclasses import dataclass, field
import math
import time
from typing import Dict, List, Optional


DEFAULT_VEHICLE_WEIGHTS = {
    "bike": 1,
    "car": 2,
    "truck": 5,
}


def normalize_counts(counts: Dict[str, int]) -> Dict[str, int]:
    normalized = {"bike": 0, "car": 0, "truck": 0}
    for vehicle_type in normalized:
        normalized[vehicle_type] = max(0, int(counts.get(vehicle_type, 0)))
    return normalized


def compute_score(
    counts: Dict[str, int],
    weights: Optional[Dict[str, int]] = None,
) -> int:
    active_weights = weights or DEFAULT_VEHICLE_WEIGHTS
    normalized = normalize_counts(counts)
    return sum(normalized[vehicle_type] * active_weights[vehicle_type] for vehicle_type in normalized)


def compute_green_time(
    score: int,
    min_green: int = 16,
    max_green: int = 60,
    base_threshold: int = 5,
    score_divisor: float = 2.5,
) -> int:
    if score <= 0:
        return 0
    if score <= base_threshold:
        return min_green
    derived = min_green + ((score - base_threshold) / score_divisor)
    return min(max_green, math.ceil(derived))


@dataclass
class RoadState:
    road_id: int
    label: str
    counts: Dict[str, int] = field(default_factory=lambda: {"bike": 0, "car": 0, "truck": 0})
    score: int = 0
    suggested_green_seconds: int = 0
    last_updated: float = field(default_factory=time.time)

    def update(
        self,
        counts: Dict[str, int],
        weights: Optional[Dict[str, int]] = None,
        min_green: int = 16,
        max_green: int = 60,
        base_threshold: int = 5,
        score_divisor: float = 2.5,
        timestamp: Optional[float] = None,
    ) -> None:
        self.counts = normalize_counts(counts)
        self.score = compute_score(self.counts, weights)
        self.suggested_green_seconds = compute_green_time(
            self.score,
            min_green=min_green,
            max_green=max_green,
            base_threshold=base_threshold,
            score_divisor=score_divisor,
        )
        self.last_updated = time.time() if timestamp is None else timestamp


@dataclass
class TrafficSnapshot:
    roads: List[RoadState]
    current_green_road: Optional[int]
    current_green_label: str
    current_green_remaining_seconds: int
    next_green_road: Optional[int]
    next_green_label: str
    all_red_mode: bool


class TrafficController:
    def __init__(
        self,
        roads: List[RoadState],
        weights: Optional[Dict[str, int]] = None,
        min_green: int = 16,
        max_green: int = 60,
        base_threshold: int = 5,
        score_divisor: float = 2.5,
        decision_buffer_seconds: int = 2,
    ) -> None:
        self.roads = roads
        self.weights = weights or DEFAULT_VEHICLE_WEIGHTS
        self.min_green = min_green
        self.max_green = max_green
        self.base_threshold = base_threshold
        self.score_divisor = score_divisor
        self.decision_buffer_seconds = decision_buffer_seconds

        self.current_green_road: Optional[int] = None
        self.current_green_label = "Waiting"
        self.current_green_ends_at = 0.0
        self.last_green_road: Optional[int] = None

        self.next_green_road: Optional[int] = None
        self.next_green_label = "Waiting"
        self.next_green_duration = 0

    def update_road_counts(
        self,
        road_id: int,
        counts: Dict[str, int],
        timestamp: Optional[float] = None,
    ) -> None:
        road = self._find_road(road_id)
        road.update(
            counts=counts,
            weights=self.weights,
            min_green=self.min_green,
            max_green=self.max_green,
            base_threshold=self.base_threshold,
            score_divisor=self.score_divisor,
            timestamp=timestamp,
        )

    def tick(self, now: Optional[float] = None) -> TrafficSnapshot:
        current_time = time.time() if now is None else now

        if self.current_green_road is None:
            self._start_next_available(current_time)
        else:
            remaining = self.current_green_ends_at - current_time
            if remaining <= self.decision_buffer_seconds and self.next_green_road is None:
                self._queue_next_road()

            if current_time >= self.current_green_ends_at:
                self._switch_to_queued_or_available(current_time)

        remaining_seconds = 0
        all_red_mode = self.current_green_road is None
        if self.current_green_road is not None:
            remaining_seconds = max(0, math.ceil(self.current_green_ends_at - current_time))

        return TrafficSnapshot(
            roads=self.roads,
            current_green_road=self.current_green_road,
            current_green_label=self.current_green_label,
            current_green_remaining_seconds=remaining_seconds,
            next_green_road=self.next_green_road,
            next_green_label=self.next_green_label,
            all_red_mode=all_red_mode,
        )

    def _queue_next_road(self) -> None:
        road = self._pick_next_active_road(after_road_id=self.current_green_road)
        if road is None:
            self.next_green_road = None
            self.next_green_label = "Waiting"
            self.next_green_duration = 0
            return
        self.next_green_road = road.road_id
        self.next_green_label = road.label
        self.next_green_duration = road.suggested_green_seconds

    def _start_next_available(self, now: float) -> None:
        road = self._pick_next_active_road(after_road_id=self.last_green_road)
        if road is None:
            self.current_green_road = None
            self.current_green_label = "Waiting"
            self.current_green_ends_at = now
            self.next_green_road = None
            self.next_green_label = "Waiting"
            self.next_green_duration = 0
            return
        self._start_road(road, road.suggested_green_seconds, now)

    def _switch_to_queued_or_available(self, now: float) -> None:
        self.last_green_road = self.current_green_road

        if self.next_green_road is not None and self.next_green_duration > 0:
            next_road = self._find_road(self.next_green_road)
            duration = self.next_green_duration
            self.next_green_road = None
            self.next_green_label = "Waiting"
            self.next_green_duration = 0
            self._start_road(next_road, duration, now)
            return

        self.current_green_road = None
        self.current_green_label = "Waiting"
        self.current_green_ends_at = now
        self._start_next_available(now)

    def _start_road(self, road: RoadState, duration: int, now: float) -> None:
        self.current_green_road = road.road_id
        self.current_green_label = road.label
        self.current_green_ends_at = now + max(0, duration)
        self.next_green_road = None
        self.next_green_label = "Waiting"
        self.next_green_duration = 0

    def _pick_next_active_road(self, after_road_id: Optional[int]) -> Optional[RoadState]:
        if not self.roads:
            return None

        start_index = 0
        if after_road_id is not None:
            for index, road in enumerate(self.roads):
                if road.road_id == after_road_id:
                    start_index = (index + 1) % len(self.roads)
                    break

        for offset in range(len(self.roads)):
            road = self.roads[(start_index + offset) % len(self.roads)]
            if road.suggested_green_seconds > 0:
                return road
        return None

    def _find_road(self, road_id: int) -> RoadState:
        for road in self.roads:
            if road.road_id == road_id:
                return road
        raise ValueError(f"Unknown road id: {road_id}")
