from __future__ import annotations

from datetime import datetime

from legit.engine import build_plan
from legit.engine.model import Option, Plan
from legit.trains import Board
from tests.helpers import at, boards, config, direct, feeder, home, southern, train


def plan_at(now: datetime, by_leg: dict[str, Board]) -> Plan:
    routes = config()
    return build_plan(home(routes), routes, by_leg, now)


def rows(plan: Plan) -> list[str]:
    return [o.anchor.rid for o in plan.options if o.in_main]


def option(plan: Plan, rid: str) -> Option:
    return next(o for o in plan.options if o.anchor.rid == rid)


EVERY_3_MIN = ["17:40", "17:43", "17:46", "17:49", "17:52", "17:55", "17:58", "18:01", "18:04", "18:07"]


def direct_only(now: datetime, *trains: object) -> dict[str, Board]:
    return boards(WAT_EWW=list(trains), WAT_CLJ=[], CLJ_EPS=[], WAE_LBG=[], LBG_EPS=[])  # type: ignore[arg-type]


def test_direct_trains_are_ranked_by_arrival_with_leave_in() -> None:
    now = at("17:10")
    plan = plan_at(now, direct_only(now, direct("17:53", now=now), direct("17:23", now=now), direct("17:39", now=now)))
    assert rows(plan) == ["D17:23", "D17:39", "D17:53"]
    assert [o.leave_in_minutes for o in plan.options] == [5, 21, 35]  # an 8 minute walk
    assert option(plan, "D17:23").tags == ["best"]
    assert option(plan, "D17:39").tags == ["fallback"]
    assert option(plan, "D17:23").if_missed_minutes == 16
    assert option(plan, "D17:53").if_missed_minutes is None


def test_a_row_stays_until_its_train_leaves_but_cannot_be_best() -> None:
    now = at("17:18")
    plan = plan_at(now, direct_only(now, direct("17:23", now=now), direct("17:39", now=now)))
    late = option(plan, "D17:23")
    assert late.in_main and late.leave_in_minutes == -3 and not late.catchable
    assert late.tags == []
    assert option(plan, "D17:39").tags == ["best"]


def test_a_train_that_has_left_is_gone() -> None:
    now = at("17:24")
    plan = plan_at(now, direct_only(now, direct("17:23", now=now), direct("17:39", now=now)))
    assert rows(plan) == ["D17:39"]


def test_a_late_train_stays_until_it_actually_leaves() -> None:
    now = at("17:25")
    plan = plan_at(now, direct_only(now, direct("17:23", now=now, late=5)))
    row = option(plan, "D17:23")
    assert row.leave_in_minutes == -5  # leaves 17:28, 8 minute walk
    assert row.status == "delayed" and row.delay_minutes == 5


def test_a_cancelled_train_is_shown_in_place_but_is_never_best() -> None:
    now = at("17:10")
    plan = plan_at(now, direct_only(now, direct("17:23", now=now, cancelled=True), direct("17:39", now=now)))
    assert rows(plan) == ["D17:23", "D17:39"]
    assert option(plan, "D17:23").status == "cancelled" and option(plan, "D17:23").tags == []
    assert option(plan, "D17:39").tags == ["best"]


def test_a_cancelled_train_goes_at_its_scheduled_time() -> None:
    now = at("17:24")
    plan = plan_at(now, direct_only(now, direct("17:23", now=now, cancelled=True), direct("17:39", now=now)))
    assert rows(plan) == ["D17:39"]


def test_trains_beyond_the_horizon_are_left_out() -> None:
    now = at("17:10")
    plan = plan_at(now, direct_only(now, direct("18:39", now=now), direct("18:53", now=now)))
    assert [o.anchor.rid for o in plan.options] == ["D18:39"]  # horizon is 90 minutes


def test_the_main_list_is_capped_and_show_all_has_the_rest() -> None:
    now = at("17:00")
    times = ["17:10", "17:20", "17:30", "17:40", "17:50", "18:00", "18:10", "18:20"]
    plan = plan_at(now, direct_only(now, *(direct(t, now=now) for t in times)))
    assert len(plan.options) == 8
    assert len(rows(plan)) == 6


def test_works_across_midnight() -> None:
    now = at("23:50")
    late_train = train("D00:10", {"WAT": "24:10", "EWW": "24:41"}, now=now)
    plan = plan_at(now, direct_only(now, late_train))
    assert option(plan, "D00:10").leave_in_minutes == 12
    assert option(plan, "D00:10").expected_arrival == at("00:41", day_offset=1)


# Routes with a frequent leg. London Bridge needs 4 minutes to change.


def via_london_bridge(now: datetime, feeders: list[str], anchors: list[object], **late: int) -> dict[str, Board]:
    return boards(
        WAT_EWW=[],
        WAT_CLJ=[],
        CLJ_EPS=[],
        WAE_LBG=[feeder(t, now=now, late=late.get("feeders", 0)) for t in feeders],
        LBG_EPS=list(anchors),  # type: ignore[arg-type]
    )


def test_the_planned_feeder_is_the_one_before_the_last_that_works() -> None:
    now = at("17:30")
    # Anchor leaves 18:25, so a feeder must arrive by 18:21. Feeders take 5 minutes.
    plan = plan_at(
        now,
        via_london_bridge(now, ["18:07", "18:10", "18:13", "18:16", "18:19"], [southern("18:25", now=now)]),
    )
    row = option(plan, "S18:25")
    assert [f.train.rid for f in row.feeders.working] == ["F18:07", "F18:10", "F18:13", "F18:16"]
    assert row.feeders.planned is not None and row.feeders.planned.train.rid == "F18:13"
    assert row.feeders.spare is not None and row.feeders.spare.train.rid == "F18:16"
    assert row.first_station == "WAE"
    assert row.leave_in_minutes == 36  # 18:13, less a 7 minute walk, from 17:30
    assert not row.no_spare
    assert [s.kind for s in row.segments] == ["walk", "train", "change", "train"]


def test_a_late_corridor_moves_the_planned_feeder_earlier() -> None:
    now = at("18:00")
    # Trains that arrived in the last 20 minutes all ran 3 late; the ones to come still claim to be on time.
    arrived = [feeder(t, now=now, late=3) for t in ["17:40", "17:43", "17:46", "17:49", "17:52"]]
    coming = [feeder(t, now=now) for t in ["18:07", "18:10", "18:13", "18:16"]]
    by_leg = boards(WAT_EWW=[], WAT_CLJ=[], CLJ_EPS=[], WAE_LBG=arrived + coming, LBG_EPS=[southern("18:25", now=now)])
    row = option(plan_at(now, by_leg), "S18:25")
    assert row.corridor is not None and row.corridor.typical_delay_minutes == 3
    # 18:16 arrives 18:21 on paper, 18:24 with the corridor delay: too late. 18:13 is now the last that works.
    assert [f.train.rid for f in row.feeders.working] == ["F18:07", "F18:10", "F18:13"]
    assert row.feeders.planned is not None and row.feeders.planned.train.rid == "F18:10"


def test_a_feeder_own_estimate_counts_when_it_is_worse_than_the_corridor() -> None:
    now = at("18:00")
    feeders_ = [feeder("18:10", now=now), feeder("18:13", now=now), feeder("18:16", now=now, late=4)]
    by_leg = boards(WAT_EWW=[], WAT_CLJ=[], CLJ_EPS=[], WAE_LBG=feeders_, LBG_EPS=[southern("18:25", now=now)])
    row = option(plan_at(now, by_leg), "S18:25")
    assert [f.train.rid for f in row.feeders.working] == ["F18:10", "F18:13"]


def test_a_late_anchor_train_does_not_let_more_feeders_in() -> None:
    now = at("17:30")
    plan = plan_at(
        now,
        via_london_bridge(now, ["18:13", "18:16", "18:19", "18:22"], [southern("18:25", now=now, late=8)]),
    )
    assert [f.train.rid for f in option(plan, "S18:25").feeders.working] == ["F18:13", "F18:16"]


def test_one_working_feeder_is_planned_with_no_spare() -> None:
    now = at("17:30")
    row = option(plan_at(now, via_london_bridge(now, ["18:16", "18:19"], [southern("18:25", now=now)])), "S18:25")
    assert row.feeders.planned is not None and row.feeders.planned.train.rid == "F18:16"
    assert row.feeders.spare is None and row.no_spare


def test_no_working_feeder_drops_the_option() -> None:
    now = at("17:30")
    plan = plan_at(now, via_london_bridge(now, ["18:19", "18:22"], [southern("18:25", now=now)]))
    assert plan.options == ()


def test_feeders_that_have_left_do_not_count() -> None:
    now = at("18:12")
    plan = plan_at(now, via_london_bridge(now, ["18:07", "18:10", "18:13", "18:16"], [southern("18:25", now=now)]))
    row = option(plan, "S18:25")
    assert [f.train.rid for f in row.feeders.working] == ["F18:13", "F18:16"]
    assert row.leave_in_minutes == -6  # planned is the 18:13 and the walk is 7 minutes


# What makes the main list.


def test_an_option_with_a_change_must_beat_a_simpler_one_by_five_minutes() -> None:
    now = at("17:00")
    feeders_ = ["17:04", "17:07", "17:10", "17:13"]
    # Direct arrives 18:00. The Southern train arriving 17:58 is not worth a change; 17:55 would be.
    not_worth = boards(
        WAT_EWW=[direct("17:29", now=now)], WAT_CLJ=[], CLJ_EPS=[],
        WAE_LBG=[feeder(t, now=now) for t in feeders_],
        LBG_EPS=[train("S", {"LBG": "17:20", "EPS": "17:58"}, now=now, operator_code="SN")],
    )  # fmt: skip
    plan = plan_at(now, not_worth)
    assert rows(plan) == ["D17:29"]
    way = next(w for w in plan.other_ways if w.route.id == "wae-lbg")
    assert way.option is not None and way.later_by_minutes == -2

    worth = dict(not_worth) | boards(
        LBG_EPS=[train("S", {"LBG": "17:20", "EPS": "17:55"}, now=now, operator_code="SN")]
    )
    plan = plan_at(now, worth)
    assert rows(plan) == ["S", "D17:29"]
    assert option(plan, "S").tags == ["best"]
    assert [w.route.id for w in plan.other_ways] == ["wat-clj"]


def test_a_southern_route_appears_when_waterloo_is_in_trouble() -> None:
    now = at("17:00")
    by_leg = boards(
        WAT_EWW=[direct("17:23", now=now, cancelled=True), direct("17:39", now=now, late=30)],
        WAT_CLJ=[], CLJ_EPS=[],
        WAE_LBG=[feeder(t, now=now) for t in ["17:07", "17:10", "17:13", "17:16"]],
        LBG_EPS=[southern("17:25", now=now)],
    )  # fmt: skip
    plan = plan_at(now, by_leg)
    # Southern arrives 18:10; the late direct arrives 18:40.
    assert rows(plan) == ["D17:23", "S17:25", "D17:39"]
    assert option(plan, "S17:25").tags == ["best"]


def test_a_route_with_no_data_is_marked_unavailable() -> None:
    now = at("17:10")
    by_leg = boards(WAT_EWW=[direct("17:23", now=now)], WAT_CLJ=[], CLJ_EPS=[], WAE_LBG=[])  # no LBG-EPS
    plan = plan_at(now, by_leg)
    assert rows(plan) == ["D17:23"]
    way = next(w for w in plan.other_ways if w.route.id == "wae-lbg")
    assert way.unavailable and way.option is None
    assert plan.stale


def test_stale_data_marks_only_the_rows_built_from_it() -> None:
    now = at("17:00")
    by_leg = boards(
        WAT_EWW=[direct("17:23", now=now, late=40)], WAT_CLJ=[], CLJ_EPS=[],
        WAE_LBG=[feeder(t, now=now) for t in ["17:07", "17:10", "17:13"]],
        LBG_EPS=[southern("17:25", now=now)],
    )  # fmt: skip
    by_leg["WAE-LBG"] = Board(by_leg["WAE-LBG"].trains, stale=True)
    plan = plan_at(now, by_leg)
    assert option(plan, "S17:25").stale and not option(plan, "D17:23").stale
    assert plan.stale
