"""Builders for hand-made trains. Times are HH:MM on one winter day, when London time is UTC."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path

from legit.config import RoutesConfig, Trip, load_routes
from legit.trains import Board, Call, Timing, Train

ROUTES_FILE = Path(__file__).parents[2] / "config" / "routes.yaml"
DAY = datetime(2026, 12, 7, tzinfo=UTC)


def at(hhmm: str, day_offset: int = 0) -> datetime:
    hours, minutes = hhmm.split(":")
    return DAY + timedelta(days=day_offset, hours=int(hours), minutes=int(minutes))


def config() -> RoutesConfig:
    return load_routes(ROUTES_FILE)


def home(routes: RoutesConfig | None = None) -> Trip:
    return (routes or config()).trips[0]


def train(
    rid: str,
    stops: dict[str, str],
    *,
    now: datetime,
    late: int = 0,
    cancelled: bool = False,
    operator_code: str = "SW",
    platform: str | None = None,
) -> Train:
    """A train calling at each station at its HH:MM, running `late` minutes late throughout."""

    def timing(hhmm: str) -> Timing:
        scheduled = at(hhmm)
        if cancelled:
            return Timing(scheduled)
        real = scheduled + timedelta(minutes=late)
        return Timing(scheduled, actual=real) if real <= now else Timing(scheduled, expected=real)

    calls = tuple(
        Call(
            crs=crs,
            name=crs,
            arrive=None if index == 0 else timing(hhmm),
            depart=None if index == len(stops) - 1 else timing(hhmm),
            platform=platform,
        )
        for index, (crs, hhmm) in enumerate(stops.items())
    )
    return Train(rid=rid, operator="Test", operator_code=operator_code, calls=calls, cancelled=cancelled)


def direct(hhmm: str, *, now: datetime, late: int = 0, cancelled: bool = False) -> Train:
    """A Waterloo to Ewell West train taking 31 minutes."""
    arrives = (at(hhmm) + timedelta(minutes=31)).strftime("%H:%M")
    return train(f"D{hhmm}", {"WAT": hhmm, "EWW": arrives}, now=now, late=late, cancelled=cancelled)


def feeder(hhmm: str, *, now: datetime, late: int = 0, cancelled: bool = False) -> Train:
    """A Waterloo East to London Bridge train taking 5 minutes."""
    arrives = (at(hhmm) + timedelta(minutes=5)).strftime("%H:%M")
    return train(f"F{hhmm}", {"WAE": hhmm, "LBG": arrives}, now=now, late=late, cancelled=cancelled)


def southern(hhmm: str, *, now: datetime, late: int = 0, cancelled: bool = False) -> Train:
    """A London Bridge to Epsom train taking 45 minutes."""
    arrives = (at(hhmm) + timedelta(minutes=45)).strftime("%H:%M")
    return train(f"S{hhmm}", {"LBG": hhmm, "EPS": arrives}, now=now, late=late, cancelled=cancelled, operator_code="SN")


def boards(**by_leg: list[Train]) -> dict[str, Board]:
    """boards(WAT_EWW=[...]) -> {"WAT-EWW": Board(...)}"""
    return {leg.replace("_", "-"): Board(tuple(trains)) for leg, trains in by_leg.items()}
