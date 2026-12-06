"""Fetches the boards a trip needs and hands them to the engine."""

from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timedelta

from legit.config import Leg, Route, RoutesConfig, Trip
from legit.engine import build_plan, follow
from legit.engine.model import Journey, Plan
from legit.feed import Feed, FeedError
from legit.trains import Board

log = logging.getLogger(__name__)

REMEMBER_TRAINS_FOR = timedelta(hours=6)


class Planner:
    def __init__(self, config: RoutesConfig) -> None:
        self.config = config
        self._seen: dict[str, datetime] = {}

    async def plan(self, trip: Trip, feed: Feed, now: datetime) -> Plan:
        legs = {leg.id: leg for route in trip.routes for leg in route.legs}
        boards = await self._boards(list(legs.values()), feed, now)
        return build_plan(trip, self.config, boards, now)

    async def journey(self, trip: Trip, route: Route, rid: str, feed: Feed, now: datetime) -> Journey | None:
        """Follow one train, but only a train this server has itself seen on one of its boards.

        That keeps the set of questions put to the feed fixed by config, whoever is asking.
        """
        boards = await self._boards(list(route.legs), feed, now)
        if rid not in self._seen:
            return None
        anchor_board = boards.get(route.anchor_leg.id)
        anchor = anchor_board.find(rid) if anchor_board else None
        if anchor is None:
            try:
                anchor = await feed.train(rid, now)
            except FeedError:
                log.warning("could not fetch train %s", rid)
                return None
        if anchor is None or anchor.call_at(route.anchor_leg.origin) is None:
            return None
        frequent = route.frequent_leg
        feeder_board = boards.get(frequent.id) if frequent else None
        return follow(route, trip, self.config, anchor, feeder_board, now)

    async def _boards(self, legs: list[Leg], feed: Feed, now: datetime) -> dict[str, Board]:
        results = await asyncio.gather(
            *(feed.trains_between(leg.origin, leg.to, now) for leg in legs), return_exceptions=True
        )
        boards: dict[str, Board] = {}
        for leg, result in zip(legs, results, strict=True):
            if isinstance(result, FeedError):
                log.warning("no data for %s: %s", leg.id, result)
            elif isinstance(result, BaseException):
                raise result
            else:
                boards[leg.id] = result.run_by(leg.operator)
                for train in result.trains:
                    self._seen[train.rid] = now
        cutoff = now - REMEMBER_TRAINS_FOR
        self._seen = {rid: seen for rid, seen in self._seen.items() if seen >= cutoff}
        return boards
