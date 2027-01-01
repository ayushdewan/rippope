ID = "cses/3141"
SIZE = "150,000 numbers"
LIMIT_MS = 1000
SMALL = 16


def make(divisor=1):
    # Slow: every number is combined with every AND seen so far, or every k looks at every number. All numbers are
    # different, so nothing can be grouped and nearly every k up to 131,071 is reached early.
    n = 150000 // divisor
    half = n // 2
    values = list(range(half, n)) + list(range(half))
    return f"{n}\n" + " ".join(map(str, values)) + "\n"
