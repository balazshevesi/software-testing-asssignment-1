import pytest
from fsrs_algorithm import FsrsAlgorithm, Rating

# FSRS formulas
# R(t, s) = (1+ FACTOR * t / S) ** Decay
# I(S, r) = S / Factor * (r** (1 / Decay) - 1)
# S0(G) = w[G - 1]
# D0(G) = calmp(w[4] - (G - 3) * w[5], 1, 10)

TEST_weigts = [
    0.5, 1.5, 4.0, 14.0,  # w0-w3 initial stability for again, hard, good, easy
    5.0, 1.0, # w4, w5 initial difficulty
    0.9, 0.03, 1.6, 0.14, 1.0, 2.1, 0.08, 0.32, 1.6, 0.23, 2.9,
]

@pytest.fixture
def fsrs():
    return FsrsAlgorithm(weights=TEST_weigts)


def test_rating_values():
    assert Rating.AGAIN == 1
    assert Rating.HARD == 2
    assert Rating.GOOD == 3
    assert Rating.EASY == 4

def test_injected_weights_are_used(fsrs):
    assert fsrs.weights == TEST_weigts

@pytest.mark.parametrize("weights", [[], [1.0] * 16, [1.0] * 18])
def test_wrong_number_of_weights(weights):
    with pytest.raises(ValueError):
        FsrsAlgorithm(weights=weights)

def test_retrievability_decreases_over_time(fsrs):
    r1 = fsrs.retrievability(elapsed_days=1, stability=10.0)
    r5 = fsrs.retrievability(elapsed_days=5, stability=10.0)
    r30 = fsrs.retrievability(elapsed_days=30, stability=10.0)
    assert 1.0 > r1 > r5 > r30 > 0.0

def test_higher_stability_means_higher_retrievability(fsrs):
    low = fsrs.retrievability(elapsed_days=5, stability=2.0)
    high = fsrs.retrievability(elapsed_days=5, stability=20.0)
    assert high > low

def test_interval_known_value(fsrs):
    # 10 / (19/81) * (0.8 ** -2 - 1) = 23.9802...
    assert fsrs.interval(stability=10.0, desired_retention=0.8) == pytest.approx(23.9802, rel=1e-4)

def test_interval_inverse_of_retrievability(fsrs):
    days = fsrs.interval(stability=7.0, desired_retention=0.85)
    assert fsrs.retrievability(elapsed_days=days, stability=7.0) == pytest.approx(0.85)

# Boundary values: retention must be strictly between 0 and 1.
@pytest.mark.parametrize("retention", [-0.1, 0.0, 1.0, 1.1])
def test_interval_invalid_retention_error(fsrs, retention):
    with pytest.raises(ValueError):
        fsrs.interval(stability=10.0, desired_retention=retention)

@pytest.mark.parametrize("rating, expected", [
    (Rating.AGAIN, 7.0),   # 5.0 - (1 - 3) * 1.0
    (Rating.HARD, 6.0),
    (Rating.GOOD, 5.0),
    (Rating.EASY, 4.0),
])

def test_initial_difficulty(fsrs, rating, expected):
    assert fsrs.initial_difficulty(rating) == pytest.approx(expected)


def test_initial_difficulty_is_limited_to_max_ten():
    weights = TEST_weigts.copy()
    weights[4], weights[5] = 9.0, 3.0  # again: 9 + 2*3 = 15
    assert FsrsAlgorithm(weights=weights).initial_difficulty(Rating.AGAIN) == 10


def test_initial_difficulty_is_limited_to_min_one():
    weights = TEST_weigts.copy()
    weights[4], weights[5] = 2.0, 3.0  # easy: 2 - 1*3 = -1
    assert FsrsAlgorithm(weights=weights).initial_difficulty(Rating.EASY) == 1


@pytest.mark.parametrize("rating, expected", [
    (Rating.AGAIN, 0.5),   # w[0]
    (Rating.HARD, 1.5),    # w[1]
    (Rating.GOOD, 4.0),    # w[2]
    (Rating.EASY, 14.0),   # w[3]
])
def test_initial_stability(fsrs, rating, expected):
    assert fsrs.initial_stability(rating) == pytest.approx(expected)

# after each review the card's difficulty changes, based on the user's choice
# D' = w7 * D0(GOOD) + (1 - w7) * (D - w6 * (G - 3))
@pytest.mark.parametrize("rating, expected", [
    (Rating.AGAIN, 6.746),   # 0.03*5 + 0.97*(5 + 0.9*2)
    (Rating.HARD, 5.873),    # 0.03*5 + 0.97*(5 + 0.9*1)
    (Rating.GOOD, 5.0),      # 0.03*5 + 0.97*(5 + 0)
    (Rating.EASY, 4.127),    # 0.03*5 + 0.97*(5 - 0.9*1)
])
def test_next_difficulty(fsrs, rating, expected):
    assert fsrs.next_difficulty(difficulty=5.0, rating=rating) == pytest.approx(expected)

def test_next_difficulty_is_limited_to_max_ten(fsrs):
    # 0.03*5 + 0.97*(10 + 0.9*2) = 11.596 -> 10
    assert fsrs.next_difficulty(difficulty=10.0, rating=Rating.AGAIN) == 10

def test_next_difficulty_is_limited_to_min_one(fsrs):
    # 0.03*5 + 0.97*(1 - 0.9*1) = 0.247 -> 1
    assert fsrs.next_difficulty(difficulty=1.0, rating=Rating.EASY) == 1

# after a successful review, stability grows
# S' = S * (e^w8 * (11 - D) * S^-w9 * (e^(w10 * (1 - R)) - 1) * hard_penalty * easy_bonus + 1)
@pytest.mark.parametrize("rating, expected", [
    (Rating.HARD, 15.208),   # hard penalty w15 = 0.23
    (Rating.GOOD, 32.642),
    (Rating.EASY, 75.662),   # easy bonus w16 = 2.9
])
def test_next_recall_stability(fsrs, rating, expected):
    result = fsrs.next_recall_stability(difficulty=5.0, stability=10.0, retrievability=0.9, rating=rating)
    assert result == pytest.approx(expected, rel=1e-3)


# after forgetting (AGAIN), stability drops
# S'f = w11 * D^-w12 * ((S + 1)^w13 - 1) * e^(w14 * (1 - R))
@pytest.mark.parametrize("difficulty, stability, retrievability, expected", [
    (5.0, 10.0, 0.9, 2.500),
    (8.0, 20.0, 0.7, 4.739),
])
def test_next_forget_stability(fsrs, difficulty, stability, retrievability, expected):
    result = fsrs.next_forget_stability(difficulty=difficulty, stability=stability, retrievability=retrievability)
    assert result == pytest.approx(expected, rel=1e-3)


def test_forget_stability_is_lower_than_before(fsrs):
    old_stability = 100.0
    result = fsrs.next_forget_stability(difficulty=5.0, stability=old_stability, retrievability=0.9)
    assert result < old_stability    # 7.321
