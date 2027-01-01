ID = "cses/1621"
SIZE = "150,000 numbers"
LIMIT_MS = 1000
SMALL = 10


def make(divisor=1):
    # Half of the numbers are different, and then they all come again, so looking through the values seen before takes billions of
    # comparisons. They close in from both ends, so no value is simply larger or smaller than all before it.
    n = 150000 // divisor
    d = n // 2
    block = [10000 + i // 2 if i % 2 == 0 else 99999 - i // 2 for i in range(d)]
    return f"{n}\n{' '.join(map(str, block + block))}\n"
