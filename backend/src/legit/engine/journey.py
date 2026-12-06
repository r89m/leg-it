"""Following the one option the commuter chose. Nothing here re-plans."""

from __future__ import annotations

from datetime import datetime, timedelta

from legit.config import Route, RoutesConfig, Trip
from legit.engine.corridor import feeders_for, measure
from legit.engine.model import Corridor, Feeders, Journey, Phase, Status, Stop
from legit.trains import Board, Train, minutes_between


def follow(
    route: Route, trip: Trip, config: RoutesConfig, anchor: Train, feeder_board: Board | None, now: datetime
) -> Journey:
    anchor_leg, frequent = route.anchor_leg, route.frequent_leg
    board_station = anchor_leg.origin
    departs, arrives = anchor.departure(board_station), anchor.arrival(route.destination)
    walk = timedelta(minutes=trip.walk_minutes[route.origin])
    linger = timedelta(minutes=config.thresholds.journey_linger_minutes)

    phase: Phase
    if anchor.cancelled:
        phase, ended = "cancelled", now > arrives.scheduled
    elif arrives.happened or arrives.best <= now:
        phase, ended = "arrived", now >= arrives.best + linger
    elif anchor.has_left(board_station, now):
        phase, ended = "on_train", False
    else:
        phase, ended = "before", False

    corridor: Corridor | None = None
    feeders = Feeders()
    if frequent is not None and feeder_board is not None:
        corridor = measure(frequent, feeder_board, now, config.thresholds)
        if phase == "before":
            min_connection = config.stations[frequent.to].min_connection or 0
            feeders = feeders_for(anchor, frequent, feeder_board, corridor, min_connection, now)

    leave_by: datetime | None = None
    if phase == "before":
        if frequent is None:
            leave_by = departs.best - walk
        elif feeders.planned is not None:
            leave_by = feeders.planned.departs.best - walk
    leave_in = minutes_between(now, leave_by) if leave_by is not None else None

    stops = []
    for index, call in enumerate(anchor.calls_between(board_station, route.destination)):
        timing = call.depart if index == 0 else call.arrive
        assert timing is not None
        stops.append(
            Stop(
                crs=call.crs,
                name=config.stations[call.crs].name if call.crs in config.stations else call.name,
                scheduled=timing.scheduled,
                expected=timing.best,
                passed=not anchor.cancelled and (timing.happened or timing.best <= now),
            )
        )

    status: Status = "cancelled" if anchor.cancelled else "delayed" if arrives.late_minutes > 0 else "on_time"
    boarding = anchor.call_at(board_station)
    return Journey(
        route=route,
        train=anchor,
        phase=phase,
        status=status,
        delay_minutes=0 if anchor.cancelled else arrives.late_minutes,
        board_station=board_station,
        departs=departs,
        platform=boarding.platform if boarding else None,
        arrives=arrives,
        stops=tuple(stops),
        feeders=feeders,
        first_station=route.origin,
        leave_by=leave_by,
        leave_in_minutes=leave_in,
        corridor=corridor,
        ended=ended,
        stale=feeder_board.stale if feeder_board is not None else False,
    )
