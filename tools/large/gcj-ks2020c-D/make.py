from shared import Dice, line, repeat

ID = "gcj/ks2020c-D"
SIZE = "200,000 candies"
LIMIT_MS = 4000
SMALL = 20


def make(divisor=1):
    # Slow: each of 75,000 queries adds up nearly all 200,000 candies, three times. No two queries of a case are equal, so there are
    # no answers to remember. After every third query a candy near the front really changes, so working out sums from the front anew
    # after a change costs 25,000 * 200,000 steps.
    n, groups, dice = 200000 // divisor, 100000 // divisor // 4, Dice(20204)
    starts = next(w for w in range(3, n, 3) if w * w >= 3 * groups)
    places = dice.different(starts // 3, 1, min(1000, n))
    values = [(low, high) for low, high in zip(dice.numbers(starts, 1, 50), dice.numbers(starts, 51, 100))]
    operations = []
    for g in range(groups):
        u, q = g % (starts // 3), 3 * g
        # Each place comes twice in a row with different values, so that no change sets what is there already.
        operations.append(f"U {places[u // 2]} {values[u // 2][u % 2]}")
        operations += (f"Q {1 + i % starts} {n - i // starts}" for i in (q, q + 1, q + 2))
    cases = (f"{n} {4 * groups}\n{line(repeat(dice.numbers(1000, 1, 100), n))}" for _ in range(3))
    return "\n".join(["3", *(f"{c}\n" + "\n".join(operations) for c in cases)]) + "\n"
