"""What the engine works out. Plain data: no I/O, no clock."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Literal

from legit.config import Route
from legit.trains import Timing, Train

Status = Literal["on_time", "delayed", "cancelled"]
Phase = Literal["before", "on_train", "arrived", "cancelled"]


@dataclass(frozen=True)
class Sample:
    """One train on a frequent leg: when it was due at the interchange, and how late it was or will be."""

    delay_minutes: int
    kind: Literal["actual", "forecast"]
    due: datetime


@dataclass(frozen=True)
class Corridor:
    leg: str
    typical_delay_minutes: int
    samples: tuple[Sample, ...]
    stale: bool = False


@dataclass(frozen=True)
class Feeder:
    train: Train
    departs: Timing
    arrives: datetime  # at the interchange, taking the gloomier of its own estimate and the corridor delay
    platform: str | None


@dataclass(frozen=True)
class Feeders:
    """The feeders that still reach an anchor train, earliest first."""

    working: tuple[Feeder, ...] = ()

    @property
    def planned(self) -> Feeder | None:
        if not self.working:
            return None
        return self.working[-2] if len(self.working) > 1 else self.working[-1]

    @property
    def spare(self) -> Feeder | None:
        return self.working[-1] if len(self.working) > 1 else None


@dataclass(frozen=True)
class Segment:
    kind: Literal["walk", "train", "change"]
    start: datetime
    end: datetime
    origin: str | None = None
    to: str | None = None
    at: str | None = None
    delay_minutes: int = 0


@dataclass
class Option:
    route: Route
    anchor: Train
    first_station: str
    first_departure: Timing
    platform: str | None
    leave_by: datetime
    leave_in_minutes: int
    scheduled_arrival: datetime
    expected_arrival: datetime
    status: Status
    delay_minutes: int
    feeders: Feeders = Feeders()
    segments: tuple[Segment, ...] = ()
    corridor: Corridor | None = None
    stale: bool = False
    # Filled in by ranking.
    in_main: bool = False
    tags: list[str] = field(default_factory=list)
    if_missed_minutes: int | None = None

    @property
    def cancelled(self) -> bool:
        return self.status == "cancelled"

    @property
    def catchable(self) -> bool:
        return not self.cancelled and self.leave_in_minutes >= 0

    @property
    def no_spare(self) -> bool:
        return self.route.changes > 0 and not self.cancelled and self.feeders.spare is None

    @property
    def arrival(self) -> datetime:
        return self.scheduled_arrival if self.cancelled else self.expected_arrival


@dataclass(frozen=True)
class OtherWay:
    """A route with no row in the main list."""

    route: Route
    option: Option | None
    later_by_minutes: int | None
    corridor: Corridor | None
    unavailable: bool = False


@dataclass(frozen=True)
class Plan:
    now: datetime
    options: tuple[Option, ...]
    other_ways: tuple[OtherWay, ...]

    @property
    def stale(self) -> bool:
        return any(o.stale for o in self.options) or any(
            w.unavailable or (w.corridor is not None and w.corridor.stale) for w in self.other_ways
        )


@dataclass(frozen=True)
class Stop:
    crs: str
    name: str
    scheduled: datetime
    expected: datetime
    passed: bool


@dataclass(frozen=True)
class Journey:
    route: Route
    train: Train
    phase: Phase
    status: Status
    delay_minutes: int
    board_station: str
    departs: Timing
    platform: str | None
    arrives: Timing
    stops: tuple[Stop, ...]
    feeders: Feeders
    first_station: str
    leave_by: datetime | None
    leave_in_minutes: int | None
    corridor: Corridor | None
    ended: bool
    stale: bool
