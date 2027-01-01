from shared import Dice, repeat

ID = "cses/1675"
SIZE = "74,000 cities and 76,000 roads"
LIMIT_MS = 700
SMALL = 10


def make(divisor=1):
    # Slow: Prim that looks for the nearest city in a loop, and Kruskal that renames a whole group city by city, both take about
    # 5 * 10^9 steps (renaming is the faster, 1.3 s, so the limit is 0.7 s). The roads that are needed reach up to the dearest, so nothing can stop early.
    n, m, dice = 74000 // divisor, 76000 // divisor, Dice(1675)
    cost = repeat(dice.numbers(100, 1, 99), m)
    roads = [f"{i} {i + 1} {cost[i]}" for i in range(1, n)]
    # More roads, each between two cities two apart.
    roads += [f"{a} {a + 2} {cost[k]}" for k, a in ((k, 1 + k * 10) for k in range(m - n + 1))]
    return f"{n} {m}\n" + "\n".join(roads) + "\n"
