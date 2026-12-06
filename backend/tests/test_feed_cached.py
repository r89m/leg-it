from __future__ import annotations

import asyncio
from datetime import datetime

import pytest

from legit.feed import FeedError
from legit.feed.cached import CachedFeed
from legit.trains import Board, Train
from tests.helpers import at, direct

NOW = at("17:10")


class Upstream:
    """A feed that counts its calls and can be told to fail."""

    def __init__(self) -> None:
        self.calls = 0
        self.failing = False
        self.gate: asyncio.Event | None = None

    async def trains_between(self, origin: str, destination: str, now: datetime) -> Board:
        self.calls += 1
        if self.gate is not None:
            await self.gate.wait()
        if self.failing:
            raise FeedError("429")
        return Board((direct("17:23", now=now),))

    async def train(self, rid: str, now: datetime) -> Train | None:
        self.calls += 1
        return direct("17:23", now=now)

    def last_success(self) -> datetime | None:
        return None


class Clock:
    def __init__(self) -> None:
        self.time = 0.0

    def __call__(self) -> float:
        return self.time


async def test_answers_are_reused_for_thirty_seconds() -> None:
    upstream, clock = Upstream(), Clock()
    feed = CachedFeed(upstream, clock=clock)
    await feed.trains_between("WAT", "EWW", NOW)
    clock.time = 29
    await feed.trains_between("WAT", "EWW", NOW)
    assert upstream.calls == 1
    clock.time = 31
    await feed.trains_between("WAT", "EWW", NOW)
    assert upstream.calls == 2


async def test_different_questions_are_cached_apart() -> None:
    upstream = Upstream()
    feed = CachedFeed(upstream, clock=Clock())
    await feed.trains_between("WAT", "EWW", NOW)
    await feed.trains_between("WAE", "LBG", NOW)
    await feed.train("D17:23", NOW)
    assert upstream.calls == 3


async def test_the_same_question_asked_at_once_goes_upstream_once() -> None:
    upstream = Upstream()
    upstream.gate = asyncio.Event()
    feed = CachedFeed(upstream, clock=Clock())
    asking = [asyncio.create_task(feed.trains_between("WAT", "EWW", NOW)) for _ in range(5)]
    await asyncio.sleep(0)
    upstream.gate.set()
    answers = await asyncio.gather(*asking)
    assert upstream.calls == 1
    assert all(not board.stale and len(board.trains) == 1 for board in answers)


async def test_a_failure_serves_the_last_good_answer_marked_stale() -> None:
    upstream, clock = Upstream(), Clock()
    feed = CachedFeed(upstream, clock=clock)
    await feed.trains_between("WAT", "EWW", NOW)
    upstream.failing, clock.time = True, 31
    board = await feed.trains_between("WAT", "EWW", NOW)
    assert board.stale and len(board.trains) == 1


async def test_a_failure_with_nothing_to_fall_back_on_is_an_error() -> None:
    upstream = Upstream()
    upstream.failing = True
    with pytest.raises(FeedError):
        await CachedFeed(upstream, clock=Clock()).trains_between("WAT", "EWW", NOW)


async def test_it_backs_off_after_a_failure_then_recovers() -> None:
    upstream, clock = Upstream(), Clock()
    feed = CachedFeed(upstream, backoff=5, clock=clock)
    await feed.trains_between("WAT", "EWW", NOW)

    upstream.failing, clock.time = True, 31
    await feed.trains_between("WAT", "EWW", NOW)  # fails: wait 5 seconds
    clock.time = 33
    assert (await feed.trains_between("WAT", "EWW", NOW)).stale
    assert upstream.calls == 2  # no call while backing off

    clock.time = 37
    await feed.trains_between("WAT", "EWW", NOW)  # fails again: wait 10 seconds
    clock.time = 45
    await feed.trains_between("WAT", "EWW", NOW)
    assert upstream.calls == 3

    upstream.failing, clock.time = False, 48
    board = await feed.trains_between("WAT", "EWW", NOW)
    assert not board.stale and upstream.calls == 4
