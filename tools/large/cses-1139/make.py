from shared import Dice, line

ID = "cses/1139"
SIZE = "48,000 nodes"
LIMIT_MS = 1000
SMALL = 6


def make(divisor=1):
    # A path of 40,000 nodes from the root with 8,000 leaves on it, and tens of thousands of colors: every subtree on the path
    # holds nearly everything below it, so walking each subtree, or copying each child's set of colors, is quadratic.
    n, dice = 48000 // divisor, Dice(1139)
    path = n * 5 // 6
    edges = [(i - 1, i) for i in range(1, path)]
    edges += [(dice.number(0, path - 1), v) for v in range(path, n)]
    label = lambda i: i + 1
    kinds = n * 2 // 3
    colors = [0] * n
    for i in range(n):
        colors[label(i) - 1] = 10**9 - i if i % 97 == 0 else 1 + i % kinds
    return "\n".join([str(n), line(colors), *(f"{label(a)} {label(b)}" for a, b in edges)]) + "\n"
