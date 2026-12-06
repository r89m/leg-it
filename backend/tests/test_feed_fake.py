from __future__ import annotations

from datetime import timedelta

import pytest

from legit.feed import BOARD_AHEAD, BOARD_BEHIND
from legit.feed.fake import FakeFeed
from tests.helpers import at


async def test_a_board_is_in_order_and_inside_its_window() -> None:
    now = at("17:10")
    board = await FakeFeed().trains_between("WAT", "EWW", now)
    leaves = [t.departure("WAT").scheduled for t in board.trains]
    assert leaves == sorted(leaves)
    assert all(now - BOARD_BEHIND <= t <= now + BOARD_AHEAD for t in leaves)
    assert [t.strftime("%H:%M") for t in leaves if at("17:00") <= t <= at("18:30")] == [
        "17:23", "17:39", "17:53", "18:09", "18:23",
    ]  # fmt: skip


async def test_trains_only_run_in_the_right_direction() -> None:
    assert (await FakeFeed().trains_between("EWW", "WAT", at("17:10"))).trains == ()


async def test_what_has_happened_is_actual_and_the_rest_is_expected() -> None:
    now = at("17:40")
    board = await FakeFeed().trains_between("WAT", "EWW", now)
    train = board.find("20261207DKG1723")
    assert train is not None
    assert train.departure("WAT").happened
    assert not train.arrival("EWW").happened and train.arrival("EWW").expected is not None


async def test_a_train_can_be_found_again_by_its_id() -> None:
    now = at("17:10")
    feed = FakeFeed("delays")
    board = await feed.trains_between("LBG", "EPS", now)
    for train in board.trains:
        assert await feed.train(train.rid, now) == train


@pytest.mark.parametrize("rid", ["", "nonsense", "20261207XXX1723", "20261207DKG1724", "2026120aDKG1723"])
async def test_an_unknown_id_finds_nothing(rid: str) -> None:
    assert await FakeFeed().train(rid, at("17:10")) is None


async def test_a_train_keeps_its_lateness_between_refreshes() -> None:
    feed = FakeFeed("delays")
    first = await feed.trains_between("WAE", "LBG", at("17:10"))
    later = await feed.trains_between("WAE", "LBG", at("17:10") + timedelta(seconds=30))
    assert [t.arrival("LBG").best for t in first.trains] == [t.arrival("LBG").best for t in later.trains]


async def test_the_disrupted_day_cancels_some_waterloo_trains_and_delays_the_rest() -> None:
    board = await FakeFeed("disrupted").trains_between("WAT", "EWW", at("17:10"))
    assert any(t.cancelled for t in board.trains)
    running = [t for t in board.trains if not t.cancelled]
    assert running and all(t.arrival("EWW").late_minutes >= 20 for t in running)
    southern = await FakeFeed("disrupted").trains_between("LBG", "EPS", at("17:10"))
    assert not any(t.cancelled for t in southern.trains)


def test_an_unknown_scenario_is_refused() -> None:
    with pytest.raises(ValueError, match="unknown scenario"):
        FakeFeed("sunny")
