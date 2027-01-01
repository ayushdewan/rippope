from shared import line

ID = "cses/1077"
SIZE = "200,000 numbers and windows of 100,000"
LIMIT_MS = 675
SMALL = 20


def make(divisor=1):
    # Slow: a sorted window kept in a list. The numbers never rise, so every one that comes in goes to the very front
    # and moves all 100,000 others along, 100,000 times. The sudden drops make the cost change from window to window.
    n, k = 200000 // divisor, 100000 // divisor
    values, value, part = [], 69000, 4000 // divisor
    for i in range(n):
        if i % 4 == 0:
            value -= 1
        if i % part == part - 1:
            value -= 200 // divisor
        values.append(value)
    return f"{n} {k}\n{line(values)}\n"
