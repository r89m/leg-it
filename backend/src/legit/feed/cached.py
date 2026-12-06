"""Protects an upstream feed: a short cache, one request per question at a time, stale answers on failure."""

from __future__ import annotations

import asyncio
import time
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, replace
from datetime import datetime
from typing import Any

from legit.feed import Feed, FeedError
from legit.trains import Board, Train

Key = tuple[str, ...]


@dataclass
class _Entry:
    value: Any = None
    has_value: bool = False
    fetched_at: float = 0.0
    failures: int = 0
    retry_at: float = 0.0


class CachedFeed:
    def __init__(
        self,
        inner: Feed,
        ttl: float = 30.0,
        backoff: float = 5.0,
        max_backoff: float = 120.0,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._inner = inner
        self._ttl = ttl
        self._backoff = backoff
        self._max_backoff = max_backoff
        self._clock = clock
        self._entries: dict[Key, _Entry] = {}
        self._in_flight: dict[Key, asyncio.Task[tuple[Any, bool]]] = {}

    async def trains_between(self, origin: str, destination: str, now: datetime) -> Board:
        board, stale = await self._get(
            ("board", origin, destination), lambda: self._inner.trains_between(origin, destination, now)
        )
        assert isinstance(board, Board)
        return replace(board, stale=True) if stale else board

    async def train(self, rid: str, now: datetime) -> Train | None:
        train, _ = await self._get(("train", rid), lambda: self._inner.train(rid, now))
        assert train is None or isinstance(train, Train)
        return train

    def last_success(self) -> datetime | None:
        return self._inner.last_success()

    async def _get(self, key: Key, fetch: Callable[[], Awaitable[Any]]) -> tuple[Any, bool]:
        """The value for a key, and whether it is a stale copy served because the feed is failing."""
        entry = self._entries.setdefault(key, _Entry())
        if entry.has_value and self._clock() - entry.fetched_at < self._ttl:
            return entry.value, False
        task = self._in_flight.get(key)
        if task is None:
            task = asyncio.ensure_future(self._refresh(key, entry, fetch))
            self._in_flight[key] = task
            task.add_done_callback(lambda _: self._in_flight.pop(key, None))
        return await asyncio.shield(task)

    async def _refresh(self, key: Key, entry: _Entry, fetch: Callable[[], Awaitable[Any]]) -> tuple[Any, bool]:
        if self._clock() < entry.retry_at:
            return self._last_good(key, entry, FeedError("backing off after an earlier failure"))
        try:
            value = await fetch()
        except FeedError as error:
            entry.failures += 1
            entry.retry_at = self._clock() + min(self._max_backoff, self._backoff * 2 ** (entry.failures - 1))
            return self._last_good(key, entry, error)
        entry.value, entry.has_value, entry.fetched_at = value, True, self._clock()
        entry.failures, entry.retry_at = 0, 0.0
        return value, False

    def _last_good(self, key: Key, entry: _Entry, error: FeedError) -> tuple[Any, bool]:
        if entry.has_value:
            return entry.value, True
        raise FeedError(f"no answer for {'/'.join(key)}: {error}") from error
