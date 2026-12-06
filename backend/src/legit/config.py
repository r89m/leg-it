"""Settings from the environment, and the hand-written routes file."""

from __future__ import annotations

from pathlib import Path
from typing import Literal, Self

import yaml
from pydantic import BaseModel, ConfigDict, Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    routes_file: Path = Path("config/routes.yaml")
    # "fake" serves a made-up timetable; "staff" will be the live Rail Data Marketplace feed.
    feed: Literal["fake", "staff"] = "fake"
    fake_scenario: str = "normal"


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class Station(Strict):
    name: str
    min_connection: int | None = Field(default=None, ge=0)


class Leg(Strict):
    model_config = ConfigDict(extra="forbid", frozen=True, populate_by_name=True)

    origin: str = Field(alias="from")
    to: str
    mode: Literal["scheduled", "frequent"]
    # Two-letter operator code. Set it when other operators' trains also run between the two stations but are
    # not this route: Waterloo trains to Epsom also call at Clapham Junction, for example.
    operator: str | None = None

    @property
    def id(self) -> str:
        return f"{self.origin}-{self.to}"


class Route(Strict):
    id: str
    label: str
    legs: tuple[Leg, ...] = Field(min_length=1, max_length=2)

    @model_validator(mode="after")
    def _shape(self) -> Self:
        for before, after in zip(self.legs, self.legs[1:], strict=False):
            if before.to != after.origin:
                raise ValueError(f"route {self.id}: leg {before.id} does not connect to leg {after.id}")
        if self.legs[-1].mode != "scheduled":
            raise ValueError(f"route {self.id}: the last leg must be scheduled")
        if any(leg.mode == "frequent" for leg in self.legs[1:]):
            raise ValueError(f"route {self.id}: only the first leg may be frequent")
        if len(self.legs) == 2 and self.legs[0].mode != "frequent":
            raise ValueError(f"route {self.id}: a route with a change must start with a frequent leg")
        return self

    @property
    def origin(self) -> str:
        return self.legs[0].origin

    @property
    def destination(self) -> str:
        return self.legs[-1].to

    @property
    def anchor_leg(self) -> Leg:
        return self.legs[-1]

    @property
    def frequent_leg(self) -> Leg | None:
        return self.legs[0] if len(self.legs) == 2 else None

    @property
    def changes(self) -> int:
        return len(self.legs) - 1


class Trip(Strict):
    id: str
    label: str
    start_point: str
    walk_minutes: dict[str, int]
    routes: tuple[Route, ...] = Field(min_length=1)

    def route(self, route_id: str) -> Route | None:
        return next((r for r in self.routes if r.id == route_id), None)


class Thresholds(Strict):
    horizon_minutes: int = Field(default=90, gt=0)
    axis_minutes: int = Field(default=70, gt=0)
    corridor_lookback_minutes: int = Field(default=20, gt=0)
    corridor_forecast_trains: int = Field(default=3, ge=0)
    worth_it_minutes: int = Field(default=5, ge=0)
    max_rows: int = Field(default=6, gt=0)
    journey_linger_minutes: int = Field(default=10, ge=0)


class RoutesConfig(Strict):
    stations: dict[str, Station]
    trips: tuple[Trip, ...] = Field(min_length=1)
    thresholds: Thresholds = Thresholds()

    @model_validator(mode="after")
    def _consistent(self) -> Self:
        trip_ids = [t.id for t in self.trips]
        if len(set(trip_ids)) != len(trip_ids):
            raise ValueError("trip ids must be unique")
        for trip in self.trips:
            route_ids = [r.id for r in trip.routes]
            if len(set(route_ids)) != len(route_ids):
                raise ValueError(f"trip {trip.id}: route ids must be unique")
            for route in trip.routes:
                for leg in route.legs:
                    for crs in (leg.origin, leg.to):
                        if crs not in self.stations:
                            raise ValueError(f"route {route.id}: station {crs} is not listed under stations")
                if route.origin not in trip.walk_minutes:
                    raise ValueError(f"trip {trip.id}: no walk time to {route.origin}, where {route.id} starts")
                if route.frequent_leg is not None:
                    interchange = route.frequent_leg.to
                    if self.stations[interchange].min_connection is None:
                        raise ValueError(f"route {route.id}: {interchange} needs a min_connection")
        return self

    def trip(self, trip_id: str) -> Trip | None:
        return next((t for t in self.trips if t.id == trip_id), None)

    def station_name(self, crs: str) -> str:
        station = self.stations.get(crs)
        return station.name if station else crs


def load_routes(path: Path) -> RoutesConfig:
    with path.open(encoding="utf-8") as handle:
        return RoutesConfig.model_validate(yaml.safe_load(handle))
