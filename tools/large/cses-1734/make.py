from shared import Dice

ID = "cses/1734"
SIZE = "90,000 numbers and 55,000 queries"
LIMIT_MS = 1000
SMALL = 16


def make(divisor=1):
    # Slow: each query walks over its range, 67,000 numbers. The ranges lie in turn at the left and at the right end, so moving
    # the ends of the last range to the next one is as slow. Every tenth value is one of its own, so the answers differ from query to query.
    n, q, dice = 90000 // divisor, 55000 // divisor, Dice(1734)
    block = dice.numbers(1000, 0, 999)
    numbers = " ".join(str(90000 + i // 10 if i % 10 == 9 else 1000 + block[i % 1000]) for i in range(n))
    queries = []
    for i in range(q):
        start = 1 + i * 7 % (n // 40) if i % 2 == 0 else n // 4 - i * 7 % (n // 40)
        length = 3 * n // 4 - i * 11 % (n // 50)
        queries.append(f"{start} {min(n, start + length - 1)}\n" if i % 2 == 0 else f"{start} {start + length}\n")
    return f"{n} {q}\n{numbers}\n" + "".join(queries)
