from shared import Dice, line

ID = "gcj/2015r1a-B"
SIZE = "place 1,000,000,000 in the line"
LIMIT_MS = 2000
SMALL = 1000


def make(divisor=1):
    # Slow: serving one customer after the other takes a step for each of up to 10^9 before you. Skipping whole rounds, after which
    # all barbers are free again, works for the first case only: with 1,000 different times a round lasts longer than any number holds.
    # In the first case the haircut begins after 10^11 minutes, more than 32 bits hold, and in the last many barbers are free at once.
    n, dice = 10**9 // divisor, Dice(2015)
    round_times = (12, 60, 360, 2520, 5040, 27720, 55440, 83160)
    cases = ([100000] * 1000, dice.different(1000, 1, 100000), dice.shuffled(range(1, 1001)), [round_times[dice.number(0, 7)] for _ in range(1000)])
    return "\n".join(["4", *(f"1000 {n - 17 * i - 5}\n{line(times)}" for i, times in enumerate(cases))]) + "\n"
