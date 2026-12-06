"""Where train data comes from. The rest of the app only knows this interface."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Protocol

from legit.trains import Board, Train

# How far either side of "now" a board reaches, measured at the station the trains leave from.
BOARD_BEHIND = timedelta(minutes=60)
BOARD_AHEAD = timedelta(minutes=150)


class FeedError(Exception):
    """The feed could not answer."""


class Feed(Protocol):
    async def trains_between(self, origin: str, destination: str, now: datetime) -> Board:
        """Trains that leave `origin` around `now` and later call at `destination`, earliest first."""
        ...

    async def train(self, rid: str, now: datetime) -> Train | None:
        """One train by its ID, or None if the feed does not know it."""
        ...

    def last_success(self) -> datetime | None:
        """When the feed last answered successfully."""
        ...
