ID = "cses/2194"
SIZE = "120,000 points"
LIMIT_MS = 1000
SMALL = 10


def make(divisor=1):
    # A cross: half of the points stand on a vertical line and half on a horizontal one, far enough from each other. All pairs are
    # 7,200,000,000. Sorting by x and breaking off is useless on the vertical arm, sorting by y on the horizontal one.
    # The one close pair lies near the far ends.
    n = 120000 // divisor
    half = n // 2
    up = [1000 + 10 * i for i in range(half)]
    right = [1005 + 10 * i for i in range(n - half)]
    up[-7] = up[-8] + 3
    points = [f"0 {y}" for y in up] + [f"{x} 0" for x in right]
    return "\n".join([str(n), *points]) + "\n"
