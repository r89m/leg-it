from __future__ import annotations

import copy
from typing import Any

import pytest
import yaml
from pydantic import ValidationError

from legit.config import RoutesConfig
from tests.helpers import ROUTES_FILE, config


def raw() -> dict[str, Any]:
    loaded: dict[str, Any] = yaml.safe_load(ROUTES_FILE.read_text())
    return loaded


def test_the_real_routes_file_loads() -> None:
    routes = config()
    trip = routes.trips[0]
    assert [r.id for r in trip.routes] == ["wat-direct", "wat-clj", "wae-lbg"]
    assert trip.routes[0].changes == 0 and trip.routes[0].destination == "EWW"
    lbg = trip.routes[2]
    assert lbg.frequent_leg is not None and lbg.frequent_leg.id == "WAE-LBG"
    assert lbg.anchor_leg.operator == "SN"


def broken(change: str) -> dict[str, Any]:
    data = copy.deepcopy(raw())
    routes = data["trips"][0]["routes"]
    if change == "unknown station":
        routes[0]["legs"][0]["to"] = "XXX"
    elif change == "legs do not connect":
        routes[2]["legs"][1]["from"] = "CLJ"
    elif change == "no walk time":
        del data["trips"][0]["walk_minutes"]["WAE"]
    elif change == "no min connection":
        del data["stations"]["LBG"]["min_connection"]
    elif change == "last leg frequent":
        routes[0]["legs"][0]["mode"] = "frequent"
    elif change == "change without frequent leg":
        routes[2]["legs"][0]["mode"] = "scheduled"
    elif change == "duplicate route":
        routes[1]["id"] = routes[0]["id"]
    elif change == "unknown key":
        data["thresholds"]["typo"] = 1
    return data


@pytest.mark.parametrize(
    "change",
    [
        "unknown station",
        "legs do not connect",
        "no walk time",
        "no min connection",
        "last leg frequent",
        "change without frequent leg",
        "duplicate route",
        "unknown key",
    ],
)
def test_a_wrong_routes_file_is_refused(change: str) -> None:
    with pytest.raises(ValidationError):
        RoutesConfig.model_validate(broken(change))
