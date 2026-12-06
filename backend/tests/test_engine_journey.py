from __future__ import annotations

from datetime import datetime

from legit.engine import follow
from legit.engine.model import Journey
from legit.trains import Board, Train
from tests.helpers import at, config, feeder, home, southern, train


def follow_direct(now: datetime, anchor: Train) -> Journey:
    routes = config()
    trip = home(routes)
    return follow(trip.routes[0], trip, routes, anchor, None, now)


def stopping(now: datetime, late: int = 0, cancelled: bool = False) -> Train:
    return train(
        "D",
        {"WAT": "17:23", "WIM": "17:39", "EWW": "17:54", "EPS": "17:58"},
        now=now,
        late=late,
        cancelled=cancelled,
    )


def test_before_the_train_leaves() -> None:
    now = at("17:10")
    journey = follow_direct(now, stopping(now, late=2))
    assert journey.phase == "before" and not journey.ended
    assert journey.leave_in_minutes == 7  # leaves 17:25, 8 minute walk
    assert journey.status == "delayed" and journey.delay_minutes == 2
    assert [s.crs for s in journey.stops] == ["WAT", "WIM", "EWW"]  # stops at the destination, not Epsom
    assert not any(s.passed for s in journey.stops)


def test_on_the_train() -> None:
    now = at("17:45")
    journey = follow_direct(now, stopping(now))
    assert journey.phase == "on_train" and journey.leave_in_minutes is None
    assert [s.passed for s in journey.stops] == [True, True, False]


def test_arrived_then_ended_after_ten_minutes() -> None:
    assert follow_direct(at("17:55"), stopping(at("17:55"))).phase == "arrived"
    assert not follow_direct(at("18:03"), stopping(at("18:03"))).ended
    assert follow_direct(at("18:04"), stopping(at("18:04"))).ended


def test_a_cancelled_train() -> None:
    now = at("17:10")
    journey = follow_direct(now, stopping(now, cancelled=True))
    assert journey.phase == "cancelled" and journey.status == "cancelled" and not journey.ended
    assert follow_direct(at("17:55"), stopping(at("17:55"), cancelled=True)).ended


def test_a_journey_with_a_frequent_leg_lists_the_feeders_that_still_make_it() -> None:
    now = at("18:00")
    routes = config()
    trip = home(routes)
    route = trip.routes[2]
    feeder_board = Board(tuple(feeder(t, now=now) for t in ["17:58", "18:07", "18:10", "18:13", "18:16", "18:19"]))
    journey = follow(route, trip, routes, southern("18:25", now=now), feeder_board, now)
    assert journey.phase == "before"
    assert journey.board_station == "LBG" and journey.first_station == "WAE"
    assert [f.train.rid for f in journey.feeders.working] == ["F18:07", "F18:10", "F18:13", "F18:16"]
    assert journey.leave_in_minutes == 6  # planned is the 18:13, 7 minute walk
    assert journey.corridor is not None

    later = at("18:30")
    feeder_board = Board(tuple(feeder(t, now=later) for t in ["18:19", "18:28"]))
    journey = follow(route, trip, routes, southern("18:25", now=later), feeder_board, later)
    assert journey.phase == "on_train" and journey.feeders.working == ()
