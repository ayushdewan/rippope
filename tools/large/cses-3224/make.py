ID = "cses/3224"
SIZE = "150,000 numbers and windows of 75,000"
LIMIT_MS = 1000
SMALL = 15


def make(divisor=1):
    # Every number stands twice, side by side, and the numbers rise. So the mode is the smallest pair in the window, it is lost
    # at every second step, and the window holds 37,500 different values: walking over the counts takes far too long.
    n, k = 150000 // divisor, 75000 // divisor
    return f"{n} {k}\n{' '.join(str(i // 2 + 1) for i in range(n))}\n"
