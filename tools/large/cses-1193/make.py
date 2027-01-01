ID = "cses/1193"
SIZE = "a map of 1,000 by 900 cells"
LIMIT_MS = 1000
SMALL = 10


def make(divisor=1):
    # One corridor that runs across the map and back, 250 times at full size, and climbs up and down all the way (a square
    # wave), so the only path is about 450,000 steps long. Slow: sweeping the whole map until no distance changes needs
    # tens of thousands of sweeps in any order, and a search that keeps the path so far with every cell copies 10^11 letters.
    n, m = 1000, 900
    if divisor > 1:
        n, m = n // divisor, m // divisor
    bands = n // 4
    last = m - 2
    while (last - 1) % 4:
        last -= 1
    grid = [["#"] * m for _ in range(n)]
    for b in range(bands):
        top = 4 * b
        for c in range(1, last + 1):
            phase = (c - 1) % 4
            if phase in (0, 2):
                for r in range(3):
                    grid[top + r][c] = "."
            else:
                grid[top + (0 if phase == 1 else 2)][c] = "."
        if b + 1 < bands:
            grid[top + 3][last if b % 2 == 0 else 1] = "."
    grid[0][1] = "A"
    grid[4 * bands - 4][last if bands % 2 else 1] = "B"
    return f"{n} {m}\n" + "".join("".join(row) + "\n" for row in grid)
