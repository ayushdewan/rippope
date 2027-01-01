from shared import Dice

ID = "cses/1753"
LIMIT_MS = 1000
SIZE = "a text of 600,000 letters and a pattern of 200,000"
SMALL = 20


def make(divisor=1):
    # Slow: the pattern is all a, and the text is too, but for a b in places farther apart than the pattern is long.
    # Every start in a stretch matches, or fails only at the b far away, so comparing letter by letter walks a long way each time.
    n, m, dice = 600000 // divisor, 200000 // divisor, Dice(1753)
    text = ["a"] * n
    at = dice.number(m + m // 10, m + m // 3)
    while at < n:
        text[at] = "b"
        at += dice.number(m + m // 10, m + m // 3)
    return "".join(text) + "\n" + "a" * m + "\n"
