ID = "cses/1070"
SIZE = "a permutation of 200,000 numbers"
LIMIT_MS = 1000
SMALL = 20


def make(divisor=1):
    # The only input is n. Slow: for each place, look from 1 upwards for the first number that is free and fits; O(n²).
    return f"{200000 // divisor}\n"
