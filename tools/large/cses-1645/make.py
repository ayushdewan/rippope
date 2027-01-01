from shared import line

ID = "cses/1645"
LIMIT_MS = 1000
SIZE = "150,000 numbers"
SMALL = 10


def make(divisor=1):
    # A few small rising values, then values that only fall, all of them different: each one is smaller than everything since
    # the small ones, so walking back goes over the whole falling part again and again.
    n, k = 150000 // divisor, 40
    head = [1 + i * (n // k) for i in range(k)]
    return f"{n}\n{line(head + list(range(n + n // 10, n + n // 10 - (n - k), -1)))}\n"
