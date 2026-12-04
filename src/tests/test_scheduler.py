from datetime import datetime, timedelta, timezone
from unittest.mock import create_autospec

import pytest

from flashcard import Flashcard
from fsrs_algorithm import FsrsAlgorithm, Rating
from scheduler import Scheduler


@pytest.fixture
def mock_fsrs():
    mock = create_autospec(FsrsAlgorithm, instance=True)
    mock.initial_difficulty.return_value = 5
    mock.initial_stability.return_value = 3
    mock.interval.return_value = 7.0
    return mock


def test_first_review_schedules_card(mock_fsrs):
    card = Flashcard("2 + 2?", "4")
    now = datetime(2026, 12, 3, tzinfo=timezone.utc)
    assert card.is_due(now)

    Scheduler(mock_fsrs).review(card, Rating.GOOD, now)

    mock_fsrs.initial_difficulty.assert_called_once_with(Rating.GOOD)
    mock_fsrs.initial_stability.assert_called_once_with(Rating.GOOD)
    mock_fsrs.interval.assert_called_once_with(3, 0.9)
    assert (card.difficulty, card.stability) == (5, 3)
    assert card.last_reviewed == now
    assert card.due_at == now + timedelta(days=7)
    assert not card.is_due(now)
    assert card.is_due(card.due_at)


@pytest.mark.parametrize("rating", list(Rating))
def test_repeat_review_uses_previous_state(mock_fsrs, rating):
    card = Flashcard("2 + 2?", "4")
    scheduler = Scheduler(mock_fsrs)
    now = datetime(2026, 12, 3, tzinfo=timezone.utc)
    scheduler.review(card, Rating.GOOD, now)
    later = now + timedelta(days=2.5)
    mock_fsrs.retrievability.return_value = 0.8
    mock_fsrs.next_difficulty.return_value = 6
    mock_fsrs.next_recall_stability.return_value = 8
    mock_fsrs.next_forget_stability.return_value = 1

    scheduler.review(card, rating, later)

    mock_fsrs.retrievability.assert_called_once_with(3, 2.5)
    mock_fsrs.next_difficulty.assert_called_once_with(5, rating)
    if rating == Rating.AGAIN:
        mock_fsrs.next_forget_stability.assert_called_once_with(5, 3, 0.8)
        assert card.stability == 1
    else:
        mock_fsrs.next_recall_stability.assert_called_once_with(5, 3, 0.8, rating)
        assert card.stability == 8
    mock_fsrs.interval.assert_called_with(card.stability, 0.9)
    assert card.difficulty == 6
    assert card.last_reviewed == later
    assert card.due_at == later + timedelta(days=7)
