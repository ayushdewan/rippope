ID = "cses/3233"
SIZE = "200,000 numbers"
LIMIT_MS = 1000
SMALL = 40


def make(divisor=1):
    # The XOR of the first i numbers takes every value below 131,000, so there are billions of pairs of different prefixes.
    # At the end it takes 2^18 and 2^19 (scaled down in the small version): values stay missing to the last, so no one can
    # stop early, and the answer is not simply everything that the numbers can span.
    n, d = 200000 // divisor, 131000 // divisor
    prefixes = list(range(1, d)) + [1 << 18, 1 << 19]
    numbers, last = [], 0
    for p in prefixes:
        numbers.append(last ^ p)
        last = p
    # Then up and down again, which adds no new prefix: it only fills the array.
    numbers += [last ^ 1] + [1, 3, 1, 7] * (n // 4)
    return f"{n}\n{' '.join(map(str, numbers[:n]))}\n"
