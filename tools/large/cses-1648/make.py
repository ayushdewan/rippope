from shared import Dice, line, repeat

ID = "cses/1648"
LIMIT_MS = 700
SIZE = "200,000 numbers and 73,000 queries"
SMALL = 16


def make(divisor=1):
    # Two updates to every three sums, mixed. Every sum covers nearly the whole array, so adding it up costs n; every update is near the
    # start, so keeping prefix sums up to date costs n as well.
    n, q, dice = 200000 // divisor, 73000 // divisor, Dice(1648)
    block = [dice.number(10**8, 10**9) if i % 500 == 7 else dice.number(1, 9) for i in range(1000)]
    asked = []
    for i in range(q):
        if i % 5 in (0, 2):
            asked.append(f"1 {10 + i % 89} {dice.number(1, 9)}")
        else:
            asked.append(f"2 {1 + i % 9} {n - i // 22}")
    return f"{n} {q}\n{line(repeat(block, n))}\n" + "\n".join(asked) + "\n"
