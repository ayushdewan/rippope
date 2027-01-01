from collections import deque

from shared import line

ID = "cses/2075"
LIMIT_MS = 1000
SIZE = "100,000 numbers"
SMALL = 5


def make(divisor=1):
    # Built backwards from the sorted array, so that the next number is almost always at the far end of what is not sorted
    # yet: finding it and turning the piece round, one number at a time, costs about n squared over two.
    n = 100000 // divisor
    short = [1, 2, 1, 3]  # so many at the end stay where they are in each step
    order, turned = deque(), False  # the part from i on, read from the right when `turned`
    for i in range(n, 0, -1):
        order.append(i) if turned else order.appendleft(i)
        keep = min(short[i % len(short)], len(order) - 1)
        tail = [order.popleft() if turned else order.pop() for _ in range(keep)]
        turned = not turned
        for x in reversed(tail):
            order.appendleft(x) if turned else order.append(x)
    return f"{n}\n{line(reversed(order) if turned else order)}\n"
