from shared import line

ID = "cses/1750"
SIZE = "80,000 planets and 40,000 queries"
LIMIT_MS = 1000
SMALL = 10


def make(divisor=1):
    # Slow: one long road 1 → 2 → 3 → ... that ends in a loop of 1,000 planets. Every query starts near the beginning and
    # jumps about as far as the road is long, so walking costs tens of thousands of steps each time.
    n, q = 80000 // divisor, 40000 // divisor
    road = list(range(2, n + 1)) + [n - 999 // divisor]
    queries = []
    for i in range(q):
        k = 10**9 - i if i % 3 == 0 else n - n // 4 + i * 7 % (n // 4)
        queries.append(f"{1 + i * 3 % (n // 10)} {k}")
    return "\n".join([f"{n} {q}", line(road), *queries]) + "\n"
