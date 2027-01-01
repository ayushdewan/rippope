from shared import Dice, line

ID = "cses/1687"
SIZE = "80,000 employees and 35,000 queries"
LIMIT_MS = 1000
SMALL = 10


def make(divisor=1):
    # Slow: k single steps for every query. Two long lines of bosses, 40,000 deep, that now and then cross over;
    # every query starts near the bottom and goes up most of the way, but not past the director.
    n, q, dice = 80000 // divisor, 35000 // divisor, Dice(1687)
    boss = [0, 0, 1] + [i - 2 if i % 997 else i - 1 for i in range(3, n + 1)]
    depth = [0, 0]
    for i in range(2, n + 1):
        depth.append(depth[boss[i]] + 1)
    queries = []
    for s in range(q):
        x = n - s * 7 % (n // 8)
        k = depth[x] - 1 - s % (n // 16)
        queries.append(f"{x} {k}")
    return "\n".join([f"{n} {q}", line(boss[2:]), *queries]) + "\n"
