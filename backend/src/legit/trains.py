"""What a feed tells us about trains. Every datetime is timezone-aware."""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import datetime, timedelta


@dataclass(frozen=True)
class Timing:
    """One arrival or departure: when it was meant to happen, and what is known about when it will or did."""

    scheduled: datetime
    expected: datetime | None = None
    actual: datetime | None = None

    @property
    def best(self) -> datetime:
        return self.actual or self.expected or self.scheduled

    @property
    def happened(self) -> bool:
        return self.actual is not None

    @property
    def late_minutes(self) -> int:
        """Whole minutes late, never negative."""
        return max(0, minutes_between(self.scheduled, self.best))


@dataclass(frozen=True)
class Call:
    """A train stopping at a station."""

    crs: str
    name: str
    arrive: Timing | None = None
    depart: Timing | None = None
    platform: str | None = None


@dataclass(frozen=True)
class Train:
    rid: str
    operator: str
    operator_code: str
    calls: tuple[Call, ...]
    cancelled: bool = False

    def call_at(self, crs: str) -> Call | None:
        return next((c for c in self.calls if c.crs == crs), None)

    def departure(self, crs: str) -> Timing:
        call = self.call_at(crs)
        if call is None or call.depart is None:
            raise ValueError(f"train {self.rid} does not depart from {crs}")
        return call.depart

    def arrival(self, crs: str) -> Timing:
        call = self.call_at(crs)
        if call is None or call.arrive is None:
            raise ValueError(f"train {self.rid} does not arrive at {crs}")
        return call.arrive

    def has_left(self, crs: str, now: datetime) -> bool:
        depart = self.departure(crs)
        return depart.happened or depart.best < now

    def calls_between(self, origin: str, destination: str) -> tuple[Call, ...]:
        codes = [c.crs for c in self.calls]
        return self.calls[codes.index(origin) : codes.index(destination) + 1]


@dataclass(frozen=True)
class Board:
    """Trains running from one station to another around now."""

    trains: tuple[Train, ...] = ()
    stale: bool = False

    def find(self, rid: str) -> Train | None:
        return next((t for t in self.trains if t.rid == rid), None)

    def run_by(self, operator_code: str | None) -> Board:
        """Only the trains of one operator, or every train when no operator is given."""
        if operator_code is None:
            return self
        return Board(tuple(t for t in self.trains if t.operator_code == operator_code), self.stale)


def minutes_between(earlier: datetime, later: datetime) -> int:
    """Whole minutes from one moment to another, rounded down."""
    return math.floor((later - earlier) / timedelta(minutes=1))
