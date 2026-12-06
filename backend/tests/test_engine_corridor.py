from __future__ import annotations

from legit.config import Leg, Thresholds
from legit.engine.corridor import measure
from legit.trains import Board
from tests.helpers import at, feeder

LEG = Leg.model_validate({"from": "WAE", "to": "LBG", "mode": "frequent"})


def test_typical_delay_is_the_median_of_recent_arrivals_and_next_forecasts() -> None:
    now = at("18:00")
    board = Board(
        (
            feeder("17:20", now=now, late=33),  # arrived 17:58 after a long delay: inside the window
            feeder("17:30", now=now, late=9),  # arrived 17:44
            feeder("17:45", now=now, late=1),  # arrived 17:51
            feeder("17:50", now=now),  # arrived 17:55
            feeder("17:57", now=now, late=2),  # on its way
            feeder("18:00", now=now, late=4),
            feeder("18:03", now=now),
            feeder("18:06", now=now, late=20),  # beyond the next three forecasts
        )
    )
    corridor = measure(LEG, board, now, Thresholds())
    assert [(s.delay_minutes, s.kind) for s in corridor.samples] == [
        (9, "actual"),
        (1, "actual"),
        (0, "actual"),
        (33, "actual"),
        (2, "forecast"),
        (4, "forecast"),
        (0, "forecast"),
    ]
    assert corridor.typical_delay_minutes == 2
    # Each sample says when its train was due at the interchange, so the page can name it.
    assert corridor.samples[0].due == board.trains[1].arrival(LEG.to).scheduled
    assert corridor.samples[-1].due == board.trains[6].arrival(LEG.to).scheduled


def test_arrivals_before_the_lookback_window_do_not_count() -> None:
    now = at("18:00")
    board = Board((feeder("17:20", now=now, late=10), feeder("17:50", now=now)))  # arrived 17:35 and 17:55
    corridor = measure(LEG, board, now, Thresholds(corridor_forecast_trains=0))
    assert [s.delay_minutes for s in corridor.samples] == [0]


def test_cancelled_trains_and_early_running_do_not_count() -> None:
    now = at("18:00")
    board = Board((feeder("17:50", now=now, cancelled=True), feeder("17:52", now=now, late=-2)))
    corridor = measure(LEG, board, now, Thresholds())
    assert [(s.delay_minutes, s.kind) for s in corridor.samples] == [(0, "actual")]


def test_an_empty_board_means_no_delay() -> None:
    corridor = measure(LEG, Board(stale=True), at("18:00"), Thresholds())
    assert corridor.typical_delay_minutes == 0 and corridor.samples == () and corridor.stale
