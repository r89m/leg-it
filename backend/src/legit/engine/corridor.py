"""How late a frequent leg is running right now."""

from __future__ import annotations

import math
from datetime import datetime, timedelta
from statistics import median

from legit.config import Leg, Thresholds
from legit.engine.model import Corridor, Feeder, Feeders, Sample
from legit.trains import Board, Train


def measure(leg: Leg, board: Board, now: datetime, thresholds: Thresholds) -> Corridor:
    """Recent arrivals at the interchange together with the next few forecasts."""
    since = now - timedelta(minutes=thresholds.corridor_lookback_minutes)
    running = [t for t in board.trains if not t.cancelled]

    arrived = sorted(
        (t.arrival(leg.to) for t in running if t.arrival(leg.to).happened),
        key=lambda timing: timing.best,
    )
    actual = [Sample(a.late_minutes, "actual", a.scheduled) for a in arrived if since <= a.best <= now]

    coming = sorted(
        (t.arrival(leg.to) for t in running if not t.arrival(leg.to).happened),
        key=lambda timing: timing.scheduled,
    )
    forecast = [Sample(a.late_minutes, "forecast", a.scheduled) for a in coming[: thresholds.corridor_forecast_trains]]

    samples = (*actual, *forecast)
    typical = math.floor(median(s.delay_minutes for s in samples) + 0.5) if samples else 0
    return Corridor(leg=leg.id, typical_delay_minutes=typical, samples=samples, stale=board.stale)


def feeders_for(
    anchor: Train, leg: Leg, board: Board, corridor: Corridor, min_connection: int, now: datetime
) -> Feeders:
    """The trains on a frequent leg that have not left yet and still reach the anchor train.

    Both judgements are gloomy on purpose. A feeder is as late as the worse of its own estimate and the
    corridor delay, and the anchor train is assumed to leave on schedule even when it is shown as late.
    """
    deadline = anchor.departure(leg.to).scheduled - timedelta(minutes=min_connection)
    typical = timedelta(minutes=corridor.typical_delay_minutes)
    working = []
    for train in board.trains:
        if train.cancelled or train.has_left(leg.origin, now):
            continue
        arrival = train.arrival(leg.to)
        arrives = max(arrival.best, arrival.scheduled + typical)
        if arrives <= deadline:
            call = train.call_at(leg.origin)
            working.append(
                Feeder(
                    train=train,
                    departs=train.departure(leg.origin),
                    arrives=arrives,
                    platform=call.platform if call else None,
                )
            )
    working.sort(key=lambda f: f.departs.best)
    return Feeders(tuple(working))
