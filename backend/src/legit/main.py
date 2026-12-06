"""The app. Run with: uvicorn legit.main:create_app --factory"""

from __future__ import annotations

import logging
from collections.abc import Callable
from datetime import UTC, datetime

from fastapi import FastAPI

from legit.api.routes import router
from legit.config import Settings, load_routes
from legit.feed import Feed
from legit.feed.fake import FakeFeed
from legit.planner import Planner


def _feed(settings: Settings) -> Feed:
    if settings.feed == "fake":
        return FakeFeed(settings.fake_scenario)
    raise RuntimeError(
        "FEED=staff is not built yet. It will wrap the Rail Data Marketplace client in CachedFeed; "
        "until then run with FEED=fake."
    )


def create_app(
    settings: Settings | None = None,
    feed: Feed | None = None,
    clock: Callable[[], datetime] | None = None,
) -> FastAPI:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    settings = settings or Settings()
    # A bad routes file stops the app from starting, on purpose.
    config = load_routes(settings.routes_file)

    app = FastAPI(title="Leg It", version="0.1.0", docs_url="/api/docs", openapi_url="/api/openapi.json")
    app.state.settings = settings
    app.state.config = config
    app.state.feed = feed or _feed(settings)
    app.state.planner = Planner(config)
    app.state.clock = clock or (lambda: datetime.now(UTC))
    app.include_router(router)
    return app
