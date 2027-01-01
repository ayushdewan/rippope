ID = "cses/3150"
SIZE = "180,000 numbers"
LIMIT_MS = 1000
SMALL = 16


def make(divisor=1):
    # Slow: every subarray, or a walk back from every place to the last one with the same value. Almost all values are
    # different, so the walk goes to the very start; the few that repeat do so 150,000 places later.
    n = 180000 // divisor
    first = n * 5 // 6
    values = list(range(1, first + 1)) + list(range(1, n - first + 1))
    return f"{n}\n" + " ".join(map(str, values)) + "\n"
