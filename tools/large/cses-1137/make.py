from shared import Dice, line, repeat

ID = "cses/1137"
SIZE = "40,000 nodes and 56,000 queries"
LIMIT_MS = 1000
SMALL = 6


def make(divisor=1):
    # A path of 35,000 nodes from the root with leaves near its end. Three of four queries change a deep node, which is slow for
    # whoever adds the change to every ancestor; the fourth asks near the root, which is slow for whoever walks the subtree.
    n, q, dice = 40000 // divisor, 56000 // divisor, Dice(1137)
    path = n * 7 // 8
    edges = [(i - 1, i) for i in range(1, path)]
    edges += [(dice.number(path * 4 // 5, path - 1), v) for v in range(path, n)]
    label = lambda i: i + 1
    values = repeat([dice.number(10**8, 10**9) if i % 8 == 0 else dice.number(1, 9) for i in range(1000)], n)
    new = dice.numbers(100, 1, 99)
    queries = []
    for i in range(q):
        if i % 4 == 3:
            queries.append(f"2 {label(i // 4 % (path // 10))}")
        else:
            x = 10**9 - i if i % 500 == 0 else new[i % 100]
            queries.append(f"1 {label(path - 1 - i % (path // 5))} {x}")
    return "\n".join([f"{n} {q}", line(values), *(f"{label(a)} {label(b)}" for a, b in edges), *queries]) + "\n"
