from shared import Dice

ID = "cses/1160"
SIZE = "60,000 planets and 60,000 queries"
LIMIT_MS = 1000
SMALL = 25


def make(divisor=1):
    # A path of 30,000 planets leads into a cycle of 24,000; 6,000 planets more form a second path into the same cycle, which
    # nobody on the first can reach. Every query starts far out on the first path, so walking takes tens of thousands of jumps,
    # and a -1 takes the walk all the way round.
    n, dice = 60000 // divisor, Dice(1160)
    path, cycle = n // 2, 2 * n // 5
    side = n - path - cycle
    t = list(range(2, path + cycle + 1)) + [path + 1] + list(range(path + cycle + 2, n + 1)) + [path + 1]
    block = []
    for i in range(600 // divisor):
        a = dice.number(1, path // 10)
        if i % 10 == 3:
            b = path + cycle + dice.number(1, side // 2)
        elif i % 10 == 7:
            b = dice.number(path // 2, path)
        else:
            b = path + dice.number(1, cycle - 200)
        block.append((a, b))
    out = [f"{n} {n}", " ".join(map(str, t))]
    for i in range(n):
        a, b = block[i % len(block)]
        k = i // len(block)
        out.append(f"{a + k} {b + k}")
    return "\n".join(out) + "\n"
