from shared import line

ID = "cses/3222"
SIZE = "150,000 numbers and windows of 75,000"
LIMIT_MS = 1000
SMALL = 15


def make(divisor=1):
    # Almost all values of a window differ, so looking for a value in it goes to the end. Some come twice, in stretches, so the
    # answer rises and falls.
    n = 150000 // divisor
    k = n // 2
    x = [100000 + i for i in range(n)]
    for i in range(n):
        if i % 7 == 3 and (i // 5000) % 2 == 0 and i >= 40:
            x[i] = x[i - 40]
        elif i % 11 == 5 and i >= k:
            x[i] = x[i - k + 9000 // divisor]
    return f"{n} {k}\n{line(x)}\n"
