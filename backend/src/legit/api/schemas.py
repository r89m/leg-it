"""The shapes the page receives. The OpenAPI schema is generated from these."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel

Status = Literal["on_time", "delayed", "cancelled"]
Phase = Literal["before", "on_train", "arrived", "cancelled"]


class SampleOut(BaseModel):
    delay_minutes: int
    kind: Literal["actual", "forecast"]
    due: datetime


class CorridorOut(BaseModel):
    leg: str
    origin_name: str
    to_name: str
    typical_delay_minutes: int
    samples: list[SampleOut]
    stale: bool


class SegmentOut(BaseModel):
    kind: Literal["walk", "train", "change"]
    start: datetime
    end: datetime
    origin: str | None = None
    to: str | None = None
    at: str | None = None
    delay_minutes: int = 0


class FeederOut(BaseModel):
    train: str
    role: Literal["earlier", "planned", "spare"]
    scheduled_departure: datetime
    expected_departure: datetime
    platform: str | None
    arrives: datetime


class OptionOut(BaseModel):
    id: str
    route_id: str
    label: str
    changes: int
    in_main: bool
    tags: list[Literal["best", "fallback"]]
    stale: bool
    status: Status
    delay_minutes: int
    leave_by: datetime
    leave_in_minutes: int
    catchable: bool

    first_station: str
    first_station_name: str
    scheduled_departure: datetime
    expected_departure: datetime
    platform: str | None

    destination: str
    destination_name: str
    scheduled_arrival: datetime
    expected_arrival: datetime

    train: str
    anchor_station: str
    anchor_station_name: str
    anchor_departure: datetime

    no_spare: bool
    planned_feeder: FeederOut | None
    spare_feeder: FeederOut | None
    if_missed_minutes: int | None
    segments: list[SegmentOut]
    corridor: CorridorOut | None


class OtherWayOut(BaseModel):
    route_id: str
    label: str
    unavailable: bool
    later_by_minutes: int | None
    option: OptionOut | None
    corridor: CorridorOut | None


class AxisOut(BaseModel):
    start: datetime
    end: datetime


class OptionsResponse(BaseModel):
    now: datetime
    trip: str
    trip_label: str
    start_point: str
    stale: bool
    fake: bool
    axis: AxisOut
    options: list[OptionOut]
    other_ways: list[OtherWayOut]


class StopOut(BaseModel):
    crs: str
    name: str
    scheduled: datetime
    expected: datetime
    passed: bool


class JourneyResponse(BaseModel):
    now: datetime
    trip: str
    route_id: str
    label: str
    changes: int
    train: str
    phase: Phase
    status: Status
    delay_minutes: int
    ended: bool
    stale: bool
    fake: bool

    first_station: str
    first_station_name: str
    leave_by: datetime | None
    leave_in_minutes: int | None

    board_station: str
    board_station_name: str
    platform: str | None
    scheduled_departure: datetime
    expected_departure: datetime

    destination: str
    destination_name: str
    scheduled_arrival: datetime
    expected_arrival: datetime

    stops: list[StopOut]
    feeders: list[FeederOut]
    no_spare: bool
    corridor: CorridorOut | None


class LegOut(BaseModel):
    origin: str
    to: str
    mode: Literal["scheduled", "frequent"]


class RouteOut(BaseModel):
    id: str
    label: str
    legs: list[LegOut]


class TripOut(BaseModel):
    id: str
    label: str
    start_point: str
    routes: list[RouteOut]


class ConfigResponse(BaseModel):
    stations: dict[str, str]
    trips: list[TripOut]
    feed: Literal["fake", "staff"]
    scenarios: list[str]


class HealthResponse(BaseModel):
    status: Literal["ok"]
    feed: Literal["fake", "staff"]
    last_success: datetime | None
    age_seconds: float | None
