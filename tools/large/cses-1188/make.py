from shared import Dice, line

ID = "cses/1188"
SIZE = "100,000 bits and 100,000 changes"
LIMIT_MS = 1000
SMALL = 20


def make(divisor=1):
    # The string is made of very many short runs, so there are tens of thousands of them at any time. Among them are longer
    # ones of all lengths, and the changes cut the longest ones first, so the longest run keeps changing.
    n, m, dice = 100000 // divisor, 100000 // divisor, Dice(1188)
    runs, size, bit, out = [], 0, 0, []
    longest = 200 if divisor == 1 else 20
    while size < n:
        k = len(runs)
        length = longest - k // 120 if k % 120 == 60 and k // 120 < longest // 2 else 1 + (k % 7 == 0) + (k % 31 == 0)
        length = min(length, n - size)
        out.append("01"[bit] * length)
        if length > longest // 3:
            runs.append((size, length))
        else:
            runs.append((size, 0))
        size += length
        bit ^= 1
    changes = []
    for start, length in runs:
        if length:
            changes.append(start + length // 2 + 1)
    # and then: a change and, later, its undoing, all over the string
    block = dice.different(500 // divisor, 1, n - n // 50 - 1)
    k = 0
    while len(changes) < m:
        for p in block:
            changes.append(p + k)
        for p in block:
            changes.append(p + k)
        k += 7
    return f"{''.join(out)}\n{m}\n{line((p - 1) % n + 1 for p in changes[:m])}\n"
