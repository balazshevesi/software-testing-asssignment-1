import math
from enum import IntEnum

# FSRS 4.5 (Free Spaced Repetition Scheduler)
#
#   R  retrievability: chance (0..1) of recalling the card right now
#   S  stability: days until R drops from 100% to 90%
#   D  difficulty: 1 (easy) .. 10 (hard)
#   G  rating: AGAIN = 1, HARD = 2, GOOD = 3, EASY = 4
#   w  the 17 weights w[0]..w[16]

NUM_WEIGHTS = 17
DECAY = -0.5
FACTOR = 19 / 81  # chosen so that R(S, S) = 0.9
MIN_DIFFICULTY = 1
MAX_DIFFICULTY = 10


class Rating(IntEnum):
    AGAIN = 1
    HARD = 2
    GOOD = 3
    EASY = 4


def clamp_difficulty(difficulty):
    return min(max(difficulty, MIN_DIFFICULTY), MAX_DIFFICULTY)


class FsrsAlgorithm:
    def __init__(self, weights) -> None:
        if len(weights) != NUM_WEIGHTS:
            raise ValueError(f"Expected {NUM_WEIGHTS} weights, got {len(weights)}")
        self.weights = weights

    # R(t, S) = (1 + FACTOR * t / S) ** DECAY
    def retrievability(self, stability, elapsed_days):
        return (1 + FACTOR * (elapsed_days / stability)) ** DECAY

    # I(S, r) = S / FACTOR * (r ** (1 / DECAY) - 1)
    def interval(self, stability, desired_retention):
        if not 0 < desired_retention < 1:
            raise ValueError(f"Desired retention must be between 0 and 1, got {desired_retention}")
        return stability / FACTOR * (desired_retention ** (1 / DECAY) - 1)

    # D0(G) = clamp(w[4] - (G - 3) * w[5])
    def initial_difficulty(self, rating):
        difficulty = self.weights[4] - (rating - 3) * self.weights[5]
        return clamp_difficulty(difficulty)

    # S0(G) = w[G - 1]
    def initial_stability(self, rating):
        return self.weights[rating - 1]

    # D' = clamp(w[7] * D0(GOOD) + (1 - w[7]) * (D - w[6] * (G - 3)))
    def next_difficulty(self, difficulty, rating):
        w = self.weights
        new_difficulty = w[7] * self.initial_difficulty(Rating.GOOD) + (1 - w[7]) * (difficulty - w[6] * (rating - 3))
        return clamp_difficulty(new_difficulty)

    # after HARD, GOOD or EASY:
    # S' = S * (e^w[8] * (11 - D) * S^-w[9] * (e^(w[10] * (1 - R)) - 1) * hard_penalty * easy_bonus + 1)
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

    # after AGAIN:
    # S'f = w[11] * D^-w[12] * ((S + 1)^w[13] - 1) * e^(w[14] * (1 - R))
    def next_forget_stability(self, difficulty, stability, retrievability):
        w = self.weights
        return (w[11]
                * difficulty ** -w[12]
                * ((stability + 1) ** w[13] - 1)
                * math.exp(w[14] * (1 - retrievability)))
