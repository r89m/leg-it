"""Boards, config and "now" in; ranked options out."""

from __future__ import annotations

import itertools
from collections.abc import Mapping
from datetime import datetime, timedelta

from legit.config import Route, RoutesConfig, Trip
from legit.engine.corridor import feeders_for, measure
from legit.engine.model import Corridor, Feeders, Option, OtherWay, Plan, Segment, Status
from legit.trains import Board, Train, minutes_between

Boards = Mapping[str, Board]  # by leg id, e.g. "WAT-EWW". A leg whose data could not be fetched is absent.


def build_plan(trip: Trip, config: RoutesConfig, boards: Boards, now: datetime) -> Plan:
    options: list[Option] = []
    corridors: dict[str, Corridor] = {}
    unavailable: set[str] = set()

    for route in trip.routes:
        if any(leg.id not in boards for leg in route.legs):
            unavailable.add(route.id)
            continue
        frequent = route.frequent_leg
        if frequent is not None:
            corridors[route.id] = measure(frequent, boards[frequent.id], now, config.thresholds)
        options.extend(_options_for(route, trip, config, boards, corridors.get(route.id), now))

    options.sort(key=lambda o: (o.arrival, o.route.changes, -o.leave_in_minutes))
    _choose_main(options, config)
    _label(options)
    _if_missed(options)
    return Plan(now=now, options=tuple(options), other_ways=_other_ways(trip, options, corridors, unavailable))


def _options_for(
    route: Route, trip: Trip, config: RoutesConfig, boards: Boards, corridor: Corridor | None, now: datetime
) -> list[Option]:
    anchor_leg, frequent = route.anchor_leg, route.frequent_leg
    anchor_board = boards[anchor_leg.id]
    horizon = now + timedelta(minutes=config.thresholds.horizon_minutes)
    walk = timedelta(minutes=trip.walk_minutes[route.origin])
    stale = anchor_board.stale or (frequent is not None and boards[frequent.id].stale)

    options = []
    for anchor in anchor_board.trains:
        departs = anchor.departure(anchor_leg.origin)
        if departs.scheduled > horizon:
            continue

        feeders = Feeders()
        if frequent is None:
            gone = departs.scheduled < now if anchor.cancelled else anchor.has_left(anchor_leg.origin, now)
            if gone:
                continue
            first_station, first_departure = anchor_leg.origin, departs
        else:
            if departs.scheduled < now:
                continue
            first_station, first_departure = anchor_leg.origin, departs
            if not anchor.cancelled:
                assert corridor is not None
                min_connection = config.stations[frequent.to].min_connection or 0
                feeders = feeders_for(anchor, frequent, boards[frequent.id], corridor, min_connection, now)
                if feeders.planned is None:
                    continue
                first_station, first_departure = frequent.origin, feeders.planned.departs

        arrives = anchor.arrival(route.destination)
        status: Status = "cancelled" if anchor.cancelled else "delayed" if arrives.late_minutes > 0 else "on_time"
        call = (feeders.planned.train if feeders.planned else anchor).call_at(first_station)
        options.append(
            Option(
                route=route,
                anchor=anchor,
                first_station=first_station,
                first_departure=first_departure,
                platform=call.platform if call else None,
                leave_by=first_departure.best - walk,
                leave_in_minutes=minutes_between(now + walk, first_departure.best),
                scheduled_arrival=arrives.scheduled,
                expected_arrival=arrives.best,
                status=status,
                delay_minutes=0 if anchor.cancelled else arrives.late_minutes,
                feeders=feeders,
                segments=() if anchor.cancelled else _segments(route, anchor, feeders, walk),
                corridor=corridor,
                stale=stale,
            )
        )
    return options


def _segments(route: Route, anchor: Train, feeders: Feeders, walk: timedelta) -> tuple[Segment, ...]:
    anchor_leg = route.anchor_leg
    departs, arrives = anchor.departure(anchor_leg.origin), anchor.arrival(anchor_leg.to)
    ride = Segment(
        "train", departs.best, arrives.best, origin=anchor_leg.origin, to=anchor_leg.to,
        delay_minutes=arrives.late_minutes,
    )  # fmt: skip
    planned, frequent = feeders.planned, route.frequent_leg
    if planned is None or frequent is None:
        return (Segment("walk", departs.best - walk, departs.best), ride)
    feeder_arrives = planned.train.arrival(frequent.to)
    return (
        Segment("walk", planned.departs.best - walk, planned.departs.best),
        Segment(
            "train",
            planned.departs.best,
            feeder_arrives.best,
            origin=frequent.origin,
            to=frequent.to,
            delay_minutes=feeder_arrives.late_minutes,
        ),
        Segment("change", feeder_arrives.best, departs.best, at=frequent.to),
        ride,
    )


def _choose_main(options: list[Option], config: RoutesConfig) -> None:
    """Decide which options make the short list. Expects options in rank order."""
    margin = timedelta(minutes=config.thresholds.worth_it_minutes)
    catchable = [o for o in options if o.catchable]

    def worth_it(option: Option) -> bool:
        simpler = [s.expected_arrival for s in catchable if s.route.changes < option.route.changes]
        return not simpler or option.expected_arrival <= min(simpler) - margin

    live = [o for o in options if not o.cancelled and worth_it(o)][: config.thresholds.max_rows]
    for option in live:
        option.in_main = True

    routes_shown = {o.route.id for o in live}
    last = live[-1].arrival if live else None
    for option in options:
        if option.cancelled:
            route_belongs = option.route.changes == 0 or option.route.id in routes_shown
            option.in_main = route_belongs and (last is None or option.arrival <= last)


def _label(options: list[Option]) -> None:
    candidates = [o for o in options if o.in_main and o.catchable]
    if not candidates:
        return
    best = candidates[0]
    best.tags.append("best")
    later = [o for o in candidates[1:] if o.first_departure.best > best.first_departure.best]
    if later:
        later[0].tags.append("fallback")


def _if_missed(options: list[Option]) -> None:
    """What it costs to miss an option's anchor train: the wait for the next one on the same route."""
    by_route: dict[str, list[Option]] = {}
    for option in options:
        if not option.cancelled:
            by_route.setdefault(option.route.id, []).append(option)
    for same_route in by_route.values():
        same_route.sort(key=lambda o: o.anchor.departure(o.route.anchor_leg.origin).scheduled)
        for option, following in itertools.pairwise(same_route):
            extra = minutes_between(option.expected_arrival, following.expected_arrival)
            option.if_missed_minutes = extra if extra > 0 else None


def _other_ways(
    trip: Trip, options: list[Option], corridors: Mapping[str, Corridor], unavailable: set[str]
) -> tuple[OtherWay, ...]:
    shown = {o.route.id for o in options if o.in_main and not o.cancelled}
    reference = next((o for o in options if o.in_main and o.catchable), None)
    ways = []
    for route in trip.routes:
        if route.id in shown:
            continue
        mine = [o for o in options if o.route.id == route.id and not o.cancelled]
        best = next((o for o in mine if o.catchable), mine[0] if mine else None)
        later_by = (
            minutes_between(reference.expected_arrival, best.expected_arrival)
            if reference is not None and best is not None
            else None
        )
        ways.append(
            OtherWay(
                route=route,
                option=best,
                later_by_minutes=later_by,
                corridor=corridors.get(route.id),
                unavailable=route.id in unavailable,
            )
        )
    return tuple(ways)
