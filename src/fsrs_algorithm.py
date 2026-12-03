from enum import IntEnum
import math

# FSRS 4.5 formulas
# R(t, s) = (1+ FACTOR * t / S) ** Decay
# I(S, r) = S / Factor * (r** (1 / Decay) - 1)
# S0(G) = w[G - 1]
# D0(G) = calmp(w[4] - (G - 3) * w[5], 1, 10)

DECAY = -0.5
FACTOR = 19 / 81
MIN_DIFFICULTY = 1
MAX_DIFFICULTY = 10


def clamp_difficulty(difficulty):
    return min(max(difficulty, MIN_DIFFICULTY), MAX_DIFFICULTY)


class FsrsAlgorithm:
    def __init__(self, weights) -> None:
        if len(weights) != 17:
            raise ValueError("Error wrong number of weights")
        self.weights = weights

    # retrievability after days_elapsed since the last review
    def retrievability(self, stability, elapsed_days):
        return (1 + FACTOR * (elapsed_days / stability) ) ** DECAY

    def interval(self, stability, desired_retention):
        if (not 0 < desired_retention < 1):
            raise ValueError("Error invalid rettention")
        return stability / FACTOR * (desired_retention ** (1 / DECAY) - 1)

    def initial_difficulty(self, rating):
        difficulty = self.weights[4] - (rating - 3) * self.weights[5]
        return clamp_difficulty(difficulty)

    def initial_stability(self, rating):  # formula: S0(G) = w[G - 1]
        return self.weights[rating - 1]

    def next_difficulty(self, difficulty, rating):
        w = self.weights
        new_difficulty = w[7] * self.initial_difficulty(Rating.GOOD) + (1 - w[7]) * (difficulty - w[6] * (rating - 3))
        return clamp_difficulty(new_difficulty)

    def next_recall_stability(self, difficulty, stability, retrievability, rating):
        w = self.weights
        hard_penalty = w[15] if rating == Rating.HARD else 1
        easy_bonus = w[16] if rating == Rating.EASY else 1
        growth = (math.exp(w[8])
                  * (11 - difficulty)
                  * stability ** -w[9]
                  * (math.exp(w[10] * (1 - retrievability)) - 1)
                  * hard_penalty
                  * easy_bonus)
        return stability * (growth + 1)

    def next_forget_stability(self, difficulty, stability, retrievability):
        w = self.weights
        return (w[11]
                * difficulty ** -w[12]
                * ((stability + 1) ** w[13] - 1)
                * math.exp(w[14] * (1 - retrievability)))

class Rating(IntEnum):
    AGAIN = 1
    HARD = 2
    GOOD = 3
    EASY = 4
