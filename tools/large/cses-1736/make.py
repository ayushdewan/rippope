from shared import Dice

ID = "cses/1736"
SIZE = "80,000 numbers and 70,000 queries"
LIMIT_MS = 700
SMALL = 16


def make(divisor=1):
    # Slow: all ranges are nearly the whole array, so writing every value costs q * n steps. A list of the updates so far,
    # walked for each sum, costs updates * sums: 40,000 updates come first, then updates and sums in turn.
    n, q, dice = 80000 // divisor, 70000 // divisor, Dice(1736)
    block = [dice.number(1, 9) for _ in range(1000)]
    queries = []
    for i in range(q):
        kind = 2 if i >= q * 4 // 7 and i % 2 else 1
        a = 1 + i * 7 % (n // 50)
        b = n - i * 11 % (n // 50)
        queries.append(f"{kind} {a} {b}\n")
    return f"{n} {q}\n" + " ".join(str(block[i % 1000]) for i in range(n)) + "\n" + "".join(queries)
