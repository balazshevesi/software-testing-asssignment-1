from datetime import datetime, timedelta, timezone

from fsrs_algorithm import Rating


class Scheduler:
    def __init__(self, algorithm, desired_retention=0.9):
        self.algorithm = algorithm
        self.desired_retention = desired_retention

    def review(self, card, rating, now=None):
        rating = Rating(rating)
        if now is None:
            now = datetime.now(timezone.utc)

        if card.last_reviewed is None:
            difficulty = self.algorithm.initial_difficulty(rating)
            stability = self.algorithm.initial_stability(rating)
        else:
            elapsed_days = (now - card.last_reviewed) / timedelta(days=1)
            if elapsed_days < 0:
                raise ValueError("Review time precedes the previous review")
            recall = self.algorithm.retrievability(card.stability, elapsed_days)
            difficulty = self.algorithm.next_difficulty(card.difficulty, rating)
            if rating == Rating.AGAIN:
                stability = self.algorithm.next_forget_stability(card.difficulty, card.stability, recall)
            else:
                stability = self.algorithm.next_recall_stability(card.difficulty, card.stability, recall, rating)

        interval_days = self.algorithm.interval(stability, self.desired_retention)
        due_at = now + timedelta(days=interval_days)
        card.difficulty = difficulty
        card.stability = stability
        card.last_reviewed = now
        card.due_at = due_at
