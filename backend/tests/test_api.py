from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from legit.config import Settings
from legit.feed import FeedError
from legit.feed.fake import FakeFeed
from legit.main import create_app
from legit.trains import Board, Train
from tests.helpers import ROUTES_FILE, at

NOW = at("17:10")


def client(feed: Any = None, now: datetime = NOW) -> TestClient:
    settings = Settings(routes_file=ROUTES_FILE, feed="fake", _env_file=None)
    return TestClient(create_app(settings, feed=feed, clock=lambda: now))


def test_options_on_a_normal_evening_are_the_direct_trains() -> None:
    body = client().get("/api/options").json()
    assert body["now"] == "2026-12-07T17:10:00Z"
    assert body["trip"] == "home" and body["fake"] is True and body["stale"] is False
    assert body["axis"] == {"start": "2026-12-07T17:10:00Z", "end": "2026-12-07T18:20:00Z"}
    main = [o for o in body["options"] if o["in_main"]]
    assert {o["route_id"] for o in main} == {"wat-direct"}
    assert main[0]["tags"] == ["best"] and main[0]["leave_in_minutes"] == 5
    assert main[0]["first_station_name"] == "Waterloo" and main[0]["destination_name"] == "Ewell West"
    assert [w["route_id"] for w in body["other_ways"]] == ["wat-clj", "wae-lbg"]
    lbg = body["other_ways"][1]
    assert lbg["corridor"]["leg"] == "WAE-LBG" and lbg["corridor"]["samples"]
    assert lbg["option"]["planned_feeder"]["role"] == "planned"


def test_southern_legs_only_use_southern_trains() -> None:
    body = client().get("/api/options").json()
    via_clapham = [o for o in body["options"] if o["route_id"] == "wat-clj"]
    assert via_clapham and all(o["train"][8:11] in ("VST", "VSF") for o in via_clapham)


def test_a_disrupted_evening_brings_a_southern_route_into_the_list() -> None:
    body = client().get("/api/options", params={"scenario": "disrupted"}).json()
    main = [o for o in body["options"] if o["in_main"] and o["status"] != "cancelled"]
    assert any(o["route_id"] != "wat-direct" for o in main)
    assert any(o["status"] == "cancelled" and o["in_main"] for o in body["options"])


def test_the_time_can_be_set_with_the_fake_feed() -> None:
    body = client().get("/api/options", params={"at": "08:00"}).json()
    assert body["now"] == "2026-12-07T08:00:00Z"
    assert client().get("/api/options", params={"at": "teatime"}).status_code == 400
    assert client().get("/api/options", params={"scenario": "sunny"}).status_code == 400


def test_an_unknown_trip_is_not_found() -> None:
    assert client().get("/api/options", params={"trip": "moon"}).status_code == 404


def test_a_journey_can_be_followed_once_its_train_has_been_seen() -> None:
    api = client()
    first = next(o for o in api.get("/api/options").json()["options"] if o["route_id"] == "wat-direct")
    journey = api.get("/api/journey", params={"route": "wat-direct", "train": first["train"]}).json()
    assert journey["phase"] == "before" and journey["leave_in_minutes"] == first["leave_in_minutes"]
    assert journey["stops"][0]["crs"] == "WAT" and journey["stops"][-1]["crs"] == "EWW"
    assert journey["feeders"] == [] and journey["corridor"] is None


def test_a_journey_link_still_works_after_a_restart() -> None:
    journey = client().get("/api/journey", params={"route": "wae-lbg", "train": "20261207LBE1825"})
    assert journey.status_code == 200
    body = journey.json()
    assert body["board_station"] == "LBG" and body["first_station"] == "WAE"
    assert [f["role"] for f in body["feeders"]][-2:] == ["planned", "spare"]


@pytest.mark.parametrize(
    "params",
    [
        {"route": "wat-direct", "train": "20261207DKG0303"},  # no such train
        {"route": "wat-direct", "train": "20261207LBE1825"},  # a real train, but not on this route
        {"route": "nowhere", "train": "20261207DKG1723"},
    ],
)
def test_a_journey_for_an_unknown_train_or_route_is_not_found(params: dict[str, str]) -> None:
    assert client().get("/api/journey", params=params).status_code == 404


def test_config_and_health() -> None:
    api = client()
    config = api.get("/api/config").json()
    assert config["stations"]["EWW"] == "Ewell West" and config["feed"] == "fake"
    assert config["trips"][0]["routes"][2]["legs"][0] == {"origin": "WAE", "to": "LBG", "mode": "frequent"}

    assert api.get("/api/health").json()["last_success"] is None
    api.get("/api/options")
    health = api.get("/api/health").json()
    assert health["status"] == "ok" and health["age_seconds"] == 0


class HalfBroken(FakeFeed):
    """London Bridge's boards fail; everything else works."""

    async def trains_between(self, origin: str, destination: str, now: datetime) -> Board:
        if "LBG" in (origin, destination):
            raise FeedError("429")
        return await super().trains_between(origin, destination, now)

    async def train(self, rid: str, now: datetime) -> Train | None:
        raise FeedError("429")


def test_one_failing_route_does_not_take_the_others_down() -> None:
    body = client(HalfBroken()).get("/api/options").json()
    assert any(o["in_main"] for o in body["options"])
    lbg = next(w for w in body["other_ways"] if w["route_id"] == "wae-lbg")
    assert lbg["unavailable"] is True and body["stale"] is True


def test_a_bad_routes_file_stops_the_app_from_starting(tmp_path: Path) -> None:
    bad = tmp_path / "routes.yaml"
    bad.write_text("stations: {}\ntrips: []\n")
    with pytest.raises(ValueError):
        create_app(Settings(routes_file=bad, _env_file=None))
