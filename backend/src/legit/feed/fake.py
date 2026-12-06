"""A made-up but plausible feed, so the app runs with no account and no network.

The timetable repeats every hour and roughly follows the real weekday evening pattern. Each train's lateness
is derived from its ID, so it stays the same from one refresh to the next. A scenario decides how bad the day
is.
"""

from __future__ import annotations

import hashlib
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from zoneinfo import ZoneInfo

from legit.feed import BOARD_AHEAD, BOARD_BEHIND
from legit.trains import Board, Call, Timing, Train

LONDON = ZoneInfo("Europe/London")

SCENARIOS = ("normal", "delays", "disrupted")

_CODES = {"South Western Railway": "SW", "Southern": "SN", "Southeastern": "SE"}

Stop = tuple[str, str, int]  # CRS, name, minutes after leaving the first station


@dataclass(frozen=True)
class Pattern:
    """A service that repeats through the day."""

    code: str  # three letters, part of the train ID
    operator: str
    line: str  # which railway's troubles it shares: "waterloo", "southern" or "southeastern"
    epsom_line: bool  # a Waterloo train that goes on to Ewell West and Epsom
    stops: tuple[Stop, ...]
    minutes: tuple[int, ...] = ()  # minutes past every hour
    hours: tuple[int, int] = (5, 23)  # first and last hour served
    extras: tuple[tuple[int, int], ...] = ()  # one-off departures as (hour, minute)
    platforms: tuple[tuple[str, tuple[str, ...]], ...] = ()

    def departures(self, day: date) -> Iterator[datetime]:
        first, last = self.hours
        for hour in range(first, last + 1):
            for minute in self.minutes:
                yield datetime(day.year, day.month, day.day, hour, minute, tzinfo=LONDON)
        for hour, minute in self.extras:
            yield datetime(day.year, day.month, day.day, hour, minute, tzinfo=LONDON)


_EPSOM_STOPS: tuple[Stop, ...] = (
    ("WAT", "London Waterloo", 0),
    ("VXH", "Vauxhall", 4),
    ("CLJ", "Clapham Junction", 9),
    ("EAD", "Earlsfield", 12),
    ("WIM", "Wimbledon", 16),
    ("RAY", "Raynes Park", 20),
    ("MOT", "Motspur Park", 23),
    ("WCP", "Worcester Park", 26),
    ("SNL", "Stoneleigh", 29),
    ("EWW", "Ewell West", 31),
    ("EPS", "Epsom", 35),
)
_WAT_PLATFORMS = (("WAT", ("1", "2", "3", "4")), ("CLJ", ("11",)))

PATTERNS: tuple[Pattern, ...] = (
    Pattern("DKG", "South Western Railway", "waterloo", True, _EPSOM_STOPS, (23,), platforms=_WAT_PLATFORMS),
    Pattern("GLD", "South Western Railway", "waterloo", True, _EPSOM_STOPS, (53,), platforms=_WAT_PLATFORMS),
    Pattern(
        "PKX",
        "South Western Railway",
        "waterloo",
        True,
        (
            ("WAT", "London Waterloo", 0),
            ("VXH", "Vauxhall", 4),
            ("CLJ", "Clapham Junction", 9),
            ("WIM", "Wimbledon", 15),
            ("WCP", "Worcester Park", 23),
            ("EWW", "Ewell West", 29),
            ("EPS", "Epsom", 33),
        ),
        extras=((17, 39), (18, 9)),
        platforms=_WAT_PLATFORMS,
    ),
    Pattern(
        "SUB",
        "South Western Railway",
        "waterloo",
        False,
        (
            ("WAT", "London Waterloo", 0),
            ("VXH", "Vauxhall", 4),
            ("CLJ", "Clapham Junction", 9),
            ("WIM", "Wimbledon", 16),
        ),
        tuple(range(1, 60, 4)),
        platforms=(("WAT", ("5", "6", "7", "8")), ("CLJ", ("11",))),
    ),
    Pattern(
        "VST",
        "Southern",
        "southern",
        False,
        (
            ("VIC", "London Victoria", 0),
            ("CLJ", "Clapham Junction", 7),
            ("BAL", "Balham", 11),
            ("SUO", "Sutton", 28),
            ("CHE", "Cheam", 31),
            ("EWE", "Ewell East", 38),
            ("EPS", "Epsom", 42),
        ),
        (11, 41),
        platforms=(("CLJ", ("13",)),),
    ),
    Pattern(
        "VSF",
        "Southern",
        "southern",
        False,
        (
            ("VIC", "London Victoria", 0),
            ("CLJ", "Clapham Junction", 7),
            ("SUO", "Sutton", 27),
            ("CHE", "Cheam", 30),
            ("EPS", "Epsom", 39),
        ),
        (25, 55),
        platforms=(("CLJ", ("15",)),),
    ),
    Pattern(
        "SEC",
        "Southeastern",
        "southeastern",
        False,
        (
            ("CHX", "London Charing Cross", 0),
            ("WAE", "Waterloo East", 3),
            ("LBG", "London Bridge", 8),
        ),
        tuple(range(0, 60, 3)),
        platforms=(("WAE", ("A", "B")), ("LBG", ("6", "7", "8", "9"))),
    ),
    Pattern(
        "LBE",
        "Southern",
        "southern",
        False,
        (
            ("LBG", "London Bridge", 0),
            ("NWD", "Norwood Junction", 12),
            ("WCY", "West Croydon", 18),
            ("SUO", "Sutton", 31),
            ("CHE", "Cheam", 34),
            ("EWE", "Ewell East", 41),
            ("EPS", "Epsom", 45),
        ),
        (25, 55),
        platforms=(("LBG", ("10", "11", "12", "13")),),
    ),
)
_BY_CODE = {p.code: p for p in PATTERNS}


def _roll(rid: str) -> int:
    """A stable number from a train ID."""
    return int.from_bytes(hashlib.sha256(rid.encode()).digest()[:4], "big")


def _fate(pattern: Pattern, rid: str, scenario: str) -> tuple[int, bool]:
    """How many minutes late this train runs, and whether it is cancelled."""
    roll = _roll(rid)
    if scenario == "disrupted" and pattern.line == "waterloo":
        if pattern.epsom_line:
            return (0, True) if roll % 2 == 0 else (20 + roll % 15, False)
        return 8 + roll % 10, False
    if scenario == "delays":
        table = {
            "waterloo": (0, 3, 5, 6, 8, 12),
            "southeastern": (2, 3, 4, 5, 6, 8),
            "southern": (0, 2, 5),
        }[pattern.line]
        return table[roll % len(table)], False
    table = {
        "waterloo": (0, 0, 0, 0, 0, 0, 1, 2, 3, 5),
        "southeastern": (0, 0, 0, 1, 1, 2),
        "southern": (0, 0, 0, 0, 2, 4),
    }[pattern.line]
    return table[roll % len(table)], False


def _timing(scheduled: datetime, late: int, cancelled: bool, now: datetime) -> Timing:
    if cancelled:
        return Timing(scheduled)
    real = scheduled + timedelta(minutes=late)
    return Timing(scheduled, actual=real) if real <= now else Timing(scheduled, expected=real)


def _build(pattern: Pattern, leaves: datetime, scenario: str, now: datetime) -> Train:
    leaves_utc = leaves.astimezone(UTC)
    rid = f"{leaves:%Y%m%d}{pattern.code}{leaves:%H%M}"
    late, cancelled = _fate(pattern, rid, scenario)
    platforms = dict(pattern.platforms)
    calls = []
    for index, (crs, name, offset) in enumerate(pattern.stops):
        at = leaves_utc + timedelta(minutes=offset)
        choices = platforms.get(crs)
        calls.append(
            Call(
                crs=crs,
                name=name,
                arrive=None if index == 0 else _timing(at, late, cancelled, now),
                depart=None if index == len(pattern.stops) - 1 else _timing(at, late, cancelled, now),
                platform=choices[_roll(rid + crs) % len(choices)] if choices else None,
            )
        )
    return Train(
        rid=rid,
        operator=pattern.operator,
        operator_code=_CODES[pattern.operator],
        calls=tuple(calls),
        cancelled=cancelled,
    )


class FakeFeed:
    def __init__(self, scenario: str = "normal") -> None:
        if scenario not in SCENARIOS:
            raise ValueError(f"unknown scenario {scenario!r}; choose one of {', '.join(SCENARIOS)}")
        self.scenario = scenario
        self._last_success: datetime | None = None

    def with_scenario(self, scenario: str) -> FakeFeed:
        return FakeFeed(scenario)

    async def trains_between(self, origin: str, destination: str, now: datetime) -> Board:
        earliest, latest = now - BOARD_BEHIND, now + BOARD_AHEAD
        today = now.astimezone(LONDON).date()
        trains = []
        for pattern in PATTERNS:
            offsets = {crs: offset for crs, _, offset in pattern.stops}
            if origin not in offsets or destination not in offsets or offsets[origin] >= offsets[destination]:
                continue
            for day in (today - timedelta(days=1), today, today + timedelta(days=1)):
                for leaves in pattern.departures(day):
                    at_origin = leaves.astimezone(UTC) + timedelta(minutes=offsets[origin])
                    if earliest <= at_origin <= latest:
                        trains.append(_build(pattern, leaves, self.scenario, now))
        trains.sort(key=lambda t: t.departure(origin).scheduled)
        self._last_success = now
        return Board(trains=tuple(trains))

    async def train(self, rid: str, now: datetime) -> Train | None:
        pattern = _BY_CODE.get(rid[8:11])
        if pattern is None or len(rid) != 15:
            return None
        try:
            leaves = datetime.strptime(rid[:8] + rid[11:], "%Y%m%d%H%M").replace(tzinfo=LONDON)
        except ValueError:
            return None
        if leaves not in set(pattern.departures(leaves.date())):
            return None
        self._last_success = now
        return _build(pattern, leaves, self.scenario, now)

    def last_success(self) -> datetime | None:
        return self._last_success
