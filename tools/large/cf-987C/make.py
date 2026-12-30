from shared import Dice, line

ID = "cf/987C"
SIZE = "2,800 displays"
LIMIT_MS = 1000
SMALL = 7


def make(divisor=1):
    # Slow: the sizes only rise, so all n * n * n / 6 choices of three are allowed. Any two displays cost less than the cheapest three,
    # so giving up as soon as two cost too much saves nothing. Not the full 3,000: right solutions in Python need n * n steps.
    n, dice = 2800 // divisor, Dice(987)
    return f"{n}\n{line(range(1000, 1000 + 7 * n, 7))}\n{line(dice.numbers(n, 7 * 10**7, 10**8))}\n"
