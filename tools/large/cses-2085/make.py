from shared import Dice, line

ID = "cses/2085"
LIMIT_MS = 1000
SIZE = "90,000 levels"
SMALL = 12


def make(divisor=1):
    # Slow: the strengths mostly rise and the factors mostly drop, so hardly any earlier kill is beaten in both factor and
    # cost, and the best one is often far back. Every fifth level has a scattered strength and a useless factor.
    n, dice = 90000 // divisor, Dice(2085)
    top = 99999
    scattered = dice.numbers(500, 1, top)
    s, f = [], []
    for i in range(1, n + 1):
        if i % 5 == 0 and i < n:
            s.append(scattered[i // 5 % 500])
            f.append(top - i % 97)
        else:
            s.append(max(1, top * i * i // (n * n)))
            f.append(n - i + 1)
    return f"{n} {top + 1}\n{line(s)}\n{line(f)}\n"
