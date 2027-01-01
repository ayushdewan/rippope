from shared import Dice

ID = "cses/1739"
SIZE = "a 700 × 700 forest and 48,000 queries"
LIMIT_MS = 1000
SMALL = 5


def make(divisor=1):
    # Slow: nearly every query asks for almost the whole forest, so counting square by square takes 480,000 steps each.
    n, q, dice = 700 // divisor, 48000 // divisor, Dice(1739)
    rows = ["".join("*" if dice.number(0, 1) else "." for _ in range(n)) for _ in range(37)]
    grid = [rows[i % 37][i % n:] + rows[i % 37][:i % n] for i in range(n)]
    queries = []
    for i in range(q):
        if i % 4 == 3:
            queries.append(f"1 {1 + i // 4 % n} {1 + i * 13 % n}")
        else:
            queries.append(f"2 {1 + i % 9} {1 + i // 9 % 9} {n - i // 81 % 9} {n - i // 729 % 9}")
    return "\n".join([f"{n} {q}", *grid, *queries]) + "\n"
