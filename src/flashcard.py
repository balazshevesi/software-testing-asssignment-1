class Flashcard:
    def __init__(self, question, answer):
        self.question = question
        self.answer = answer
        self.difficulty = None  # float, from 1 (easy) to 10 (hard)
        self.stability = None  # float, days until estimated recall falls to 90%
        self.last_reviewed = None  # datetime of the most recent review
        self.due_at = None  # datetime of the next review, or None if unseen

    def is_due(self, now):
        return self.due_at is None or self.due_at <= now
