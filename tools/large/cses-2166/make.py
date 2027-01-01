from shared import Dice, line, repeat

ID = "cses/2166"
SIZE = "80,000 numbers and 44,000 queries"
LIMIT_MS = 1000
SMALL = 10


def make(divisor=1):
    # Every question covers nearly the whole array, and the prefix sum has to be walked to the end: the values drift up and down,
    # so no part can be skipped. Every fourth line changes a value.
    n, q, dice = 80000 // divisor, 44000 // divisor, Dice(2166)
    block = [dice.number(-10**5, 10**5) for _ in range(997)]
    values = repeat(block, n)
    edge = n // 50
    queries = []
    for i in range(q):
        if i % 4 == 3:
            k = 1 + i * 7919 % n
            queries.append(f"1 {k} {(1 if i % 8 == 3 else -1) * (10**5 - i % 1000)}")
        else:
            queries.append(f"2 {1 + i * 13 % edge} {n - i * 7 % edge}")
    return "\n".join([f"{n} {q}", line(values), *queries]) + "\n"
