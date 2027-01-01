from shared import line

ID = "cses/1751"
SIZE = "150,000 planets"
LIMIT_MS = 1000
SMALL = 10


def make(divisor=1):
    # Slow: a road of 100,000 planets leads into a loop of 50,000, so every journey is at least 50,000 jumps long.
    n = 150000 // divisor
    road = list(range(2, n + 1)) + [2 * n // 3 + 1]
    return f"{n}\n{line(road)}\n"
