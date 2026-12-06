"""Turns what the engine worked out into what the page receives."""

from __future__ import annotations

from datetime import datetime, timedelta

from legit.api import schemas as out
from legit.config import RoutesConfig, Trip
from legit.engine.model import Corridor, Feeder, Feeders, Journey, Option, OtherWay, Plan


def _corridor(corridor: Corridor | None, config: RoutesConfig) -> out.CorridorOut | None:
    if corridor is None:
        return None
    origin, to = corridor.leg.split("-")
    return out.CorridorOut(
        leg=corridor.leg,
        origin_name=config.station_name(origin),
        to_name=config.station_name(to),
        typical_delay_minutes=corridor.typical_delay_minutes,
        samples=[out.SampleOut(delay_minutes=s.delay_minutes, kind=s.kind, due=s.due) for s in corridor.samples],
        stale=corridor.stale,
    )


def _feeder(feeder: Feeder | None, feeders: Feeders) -> out.FeederOut | None:
    if feeder is None:
        return None
    role = "planned" if feeder is feeders.planned else "spare" if feeder is feeders.spare else "earlier"
    return out.FeederOut(
        train=feeder.train.rid,
        role=role,
        scheduled_departure=feeder.departs.scheduled,
        expected_departure=feeder.departs.best,
        platform=feeder.platform,
        arrives=feeder.arrives,
    )


def _option(option: Option, config: RoutesConfig) -> out.OptionOut:
    route = option.route
    anchor_station = route.anchor_leg.origin
    return out.OptionOut(
        id=f"{route.id}:{option.anchor.rid}",
        route_id=route.id,
        label=route.label,
        changes=route.changes,
        in_main=option.in_main,
        tags=[t for t in ("best", "fallback") if t in option.tags],
        stale=option.stale,
        status=option.status,
        delay_minutes=option.delay_minutes,
        leave_by=option.leave_by,
        leave_in_minutes=option.leave_in_minutes,
        catchable=option.catchable,
        first_station=option.first_station,
        first_station_name=config.station_name(option.first_station),
        scheduled_departure=option.first_departure.scheduled,
        expected_departure=option.first_departure.best,
        platform=option.platform,
        destination=route.destination,
        destination_name=config.station_name(route.destination),
        scheduled_arrival=option.scheduled_arrival,
        expected_arrival=option.expected_arrival,
        train=option.anchor.rid,
        anchor_station=anchor_station,
        anchor_station_name=config.station_name(anchor_station),
        anchor_departure=option.anchor.departure(anchor_station).scheduled,
        no_spare=option.no_spare,
        planned_feeder=_feeder(option.feeders.planned, option.feeders),
        spare_feeder=_feeder(option.feeders.spare, option.feeders),
        if_missed_minutes=option.if_missed_minutes,
        segments=[
            out.SegmentOut(
                kind=s.kind,
                start=s.start,
                end=s.end,
                origin=s.origin,
                to=s.to,
                at=s.at,
                delay_minutes=s.delay_minutes,
            )
            for s in option.segments
        ],
        corridor=_corridor(option.corridor, config),
    )


def _other_way(way: OtherWay, config: RoutesConfig) -> out.OtherWayOut:
    return out.OtherWayOut(
        route_id=way.route.id,
        label=way.route.label,
        unavailable=way.unavailable,
        later_by_minutes=way.later_by_minutes,
        option=_option(way.option, config) if way.option else None,
        corridor=_corridor(way.corridor, config),
    )


def options_response(plan: Plan, trip: Trip, config: RoutesConfig, fake: bool) -> out.OptionsResponse:
    return out.OptionsResponse(
        now=plan.now,
        trip=trip.id,
        trip_label=trip.label,
        start_point=trip.start_point,
        stale=plan.stale,
        fake=fake,
        axis=out.AxisOut(start=plan.now, end=plan.now + timedelta(minutes=config.thresholds.axis_minutes)),
        options=[_option(o, config) for o in plan.options],
        other_ways=[_other_way(w, config) for w in plan.other_ways],
    )


def journey_response(
    journey: Journey, trip: Trip, config: RoutesConfig, now: datetime, fake: bool
) -> out.JourneyResponse:
    route = journey.route
    feeders = [_feeder(f, journey.feeders) for f in journey.feeders.working]
    return out.JourneyResponse(
        now=now,
        trip=trip.id,
        route_id=route.id,
        label=route.label,
        changes=route.changes,
        train=journey.train.rid,
        phase=journey.phase,
        status=journey.status,
        delay_minutes=journey.delay_minutes,
        ended=journey.ended,
        stale=journey.stale,
        fake=fake,
        first_station=journey.first_station,
        first_station_name=config.station_name(journey.first_station),
        leave_by=journey.leave_by,
        leave_in_minutes=journey.leave_in_minutes,
        board_station=journey.board_station,
        board_station_name=config.station_name(journey.board_station),
        platform=journey.platform,
        scheduled_departure=journey.departs.scheduled,
        expected_departure=journey.departs.best,
        destination=route.destination,
        destination_name=config.station_name(route.destination),
        scheduled_arrival=journey.arrives.scheduled,
        expected_arrival=journey.arrives.best,
        stops=[
            out.StopOut(crs=s.crs, name=s.name, scheduled=s.scheduled, expected=s.expected, passed=s.passed)
            for s in journey.stops
        ],
        feeders=[f for f in feeders if f is not None],
        no_spare=route.changes > 0 and journey.phase == "before" and len(feeders) == 1,
        corridor=_corridor(journey.corridor, config),
    )
