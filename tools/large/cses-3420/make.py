from shared import line

ID = "cses/3420"
SIZE = "150,000 numbers"
LIMIT_MS = 1000
SMALL = 10


def make(divisor=1):
    # Slow: from every start the walk goes on for tens of thousands of numbers before the first repeat. The values go round in
    # cycles whose lengths differ, so long stretches are all different and the count is not a simple formula.
    n, out, turn = 150000 // divisor, [], 0
    lengths = [52000, 47000, 55000, 43000, 50000, 58000, 45000]
    while len(out) < n:
        p = lengths[turn % 7] // divisor
        out += range(100000, 100000 + 7 * p, 7)
        turn += 1
    return f"{n}\n{line(out[:n])}\n"
