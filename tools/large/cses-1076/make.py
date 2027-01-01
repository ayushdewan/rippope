from shared import line

ID = "cses/1076"
SIZE = "200,000 numbers and windows of 100,000"
LIMIT_MS = 700
SMALL = 20


def make(divisor=1):
    # Slow: a sorted window kept in a list. The numbers fall all the way, so every one that comes in goes to the very front
    # and moves all 100,000 others along, 100,000 times. Tens of thousands of different values keep a walk over counts slow.
    n, k = 200000 // divisor, 100000 // divisor
    values, value, part = [], 70000, 25000 // divisor
    for i in range(n):
        if i % (2, 4, 3, 5, 2, 6, 3, 4)[i // part] == 0:
            value -= 1
        values.append(value)
    return f"{n} {k}\n{line(values)}\n"
