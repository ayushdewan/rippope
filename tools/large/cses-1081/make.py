from shared import line

ID = "cses/1081"
SIZE = "70,000 numbers"
LIMIT_MS = 1000
SMALL = 10


def make(divisor=1):
    # Slow: all pairs, 2.4 billion of them. All numbers but two are different primes larger than the answer, so no pair can be
    # skipped for being too small. The two others, 89 and 97 times the prime 7919, stand in the middle.
    n, top = 70000 // divisor, 1000000
    prime = bytearray([1]) * top
    for i in range(2, 1000):
        prime[i * i::i] = bytes(len(range(i * i, top, i)))
    values = [p for p in range(20011, top) if prime[p]][:n - 2]
    values[n // 2:n // 2] = [89 * 7919, 97 * 7919]
    return f"{n}\n{line(values)}\n"
