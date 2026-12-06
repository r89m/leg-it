"""The HTTP API. The page renders what these return; all arithmetic happens here on the server."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Annotated
from zoneinfo import ZoneInfo

from fastapi import APIRouter, HTTPException, Query, Request

from legit.api import schemas as out
from legit.api.convert import journey_response, options_response
from legit.config import RoutesConfig, Settings, Trip
from legit.feed import Feed
from legit.feed.fake import SCENARIOS, FakeFeed
from legit.planner import Planner

router = APIRouter(prefix="/api")

LONDON = ZoneInfo("Europe/London")

Scenario = Annotated[
    str | None, Query(description="Fake feed only: which made-up day to serve (normal, delays, disrupted).")
]
At = Annotated[
    str | None,
    Query(description="Fake feed only: pretend it is this time. HH:MM (London, today) or an ISO date-time."),
]


class Context:
    """What a request handler needs, with the fake feed's overrides applied."""

    def __init__(self, request: Request, scenario: str | None, at: str | None) -> None:
        state = request.app.state
        self.settings: Settings = state.settings
        self.config: RoutesConfig = state.config
        self.planner: Planner = state.planner
        self.feed: Feed = state.feed
        self.now: datetime = state.clock()
        self.fake = isinstance(self.feed, FakeFeed)

        if (scenario or at) and not self.fake:
            raise HTTPException(400, "scenario and at only work with the fake feed")
        if scenario and isinstance(self.feed, FakeFeed):
            if scenario not in SCENARIOS:
                raise HTTPException(400, f"unknown scenario; choose one of {', '.join(SCENARIOS)}")
            self.feed = self.feed.with_scenario(scenario)
        if at:
            self.now = _parse_at(at, self.now)

    def trip(self, trip_id: str | None) -> Trip:
        trip = self.config.trip(trip_id) if trip_id else self.config.trips[0]
        if trip is None:
            raise HTTPException(404, f"no trip called {trip_id}")
        return trip


def _parse_at(at: str, now: datetime) -> datetime:
    try:
        if len(at) == 5 and at[2] == ":":
            today = now.astimezone(LONDON)
            local = today.replace(hour=int(at[:2]), minute=int(at[3:]), second=0, microsecond=0)
            return local.astimezone(UTC)
        parsed = datetime.fromisoformat(at)
    except ValueError:
        raise HTTPException(400, "at must be HH:MM or an ISO date-time") from None
    return (parsed if parsed.tzinfo else parsed.replace(tzinfo=LONDON)).astimezone(UTC)


@router.get("/options", operation_id="getOptions")
async def get_options(
    request: Request, trip: str | None = None, scenario: Scenario = None, at: At = None
) -> out.OptionsResponse:
    """Ranked options for a trip, the routes with no row in the main list, and the server's "now"."""
    context = Context(request, scenario, at)
    chosen = context.trip(trip)
    plan = await context.planner.plan(chosen, context.feed, context.now)
    return options_response(plan, chosen, context.config, context.fake)


@router.get("/journey", operation_id="getJourney")
async def get_journey(
    request: Request,
    route: str,
    train: str,
    trip: str | None = None,
    scenario: Scenario = None,
    at: At = None,
) -> out.JourneyResponse:
    """Live data for one journey: the anchor train of one route."""
    context = Context(request, scenario, at)
    chosen = context.trip(trip)
    chosen_route = chosen.route(route)
    if chosen_route is None:
        raise HTTPException(404, f"no route called {route}")
    journey = await context.planner.journey(chosen, chosen_route, train, context.feed, context.now)
    if journey is None:
        raise HTTPException(404, "train not found")
    return journey_response(journey, chosen, context.config, context.now, context.fake)


@router.get("/config", operation_id="getConfig")
async def get_config(request: Request) -> out.ConfigResponse:
    """Stations, trips and routes, for labels."""
    config: RoutesConfig = request.app.state.config
    settings: Settings = request.app.state.settings
    return out.ConfigResponse(
        stations={crs: station.name for crs, station in config.stations.items()},
        trips=[
            out.TripOut(
                id=trip.id,
                label=trip.label,
                start_point=trip.start_point,
                routes=[
                    out.RouteOut(
                        id=route.id,
                        label=route.label,
                        legs=[out.LegOut(origin=leg.origin, to=leg.to, mode=leg.mode) for leg in route.legs],
                    )
                    for route in trip.routes
                ],
            )
            for trip in config.trips
        ],
        feed=settings.feed,
        scenarios=list(SCENARIOS) if settings.feed == "fake" else [],
    )


@router.get("/health", operation_id="getHealth")
async def get_health(request: Request) -> out.HealthResponse:
    """Liveness, and how long ago the feed last answered."""
    state = request.app.state
    last: datetime | None = state.feed.last_success()
    return out.HealthResponse(
        status="ok",
        feed=state.settings.feed,
        last_success=last,
        # Never negative: the fake feed can be asked about a pretend time later than now.
        age_seconds=max(0.0, (state.clock() - last).total_seconds()) if last else None,
    )
