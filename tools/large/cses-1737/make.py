from shared import Dice, line, repeat

ID = "cses/1737"
SIZE = "190,000 values and 42,000 queries"
LIMIT_MS = 1000
SMALL = 20


def make(divisor=1):
    # Slow: first 32,000 long sums, with a change now and then so that stored prefix sums go stale. Then 3,000 copies, each of
    # the newest array and each changed at once: whoever copies whole arrays needs gigabytes.
    n, dice = 190000 // divisor, Dice(1737)
    values = repeat(dice.numbers(997, 1, 9), n)
    q = []
    for i in range(32000 // divisor):
        if i % 8 == 0:
            q.append(f"1 1 {1 + (n // 2 + i * 7) % n} {10**8 + i * 1009}")
        q.append(f"2 1 {1 + i % 300} {n - i // 300}")
    for i in range(3000 // divisor):
        newest = i + 2
        q.append(f"3 {newest - 1}")
        q.append(f"1 {newest} {1 + (i * 37) % n} {10**8 + i * 997}")
        q.append(f"2 {newest} {1 + i % 100} {n - i % 77}")
    return "\n".join([f"{n} {len(q)}", line(values), *q]) + "\n"
