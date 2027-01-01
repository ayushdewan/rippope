ID = "cses/1092"
SIZE = "the numbers 1 to 200,000"
LIMIT_MS = 1000
SMALL = 20


def make(divisor=1):
    # The only input is n, with n % 4 == 0 so that the answer is YES and has to be built.
    # Slow: a greedy first set, then for each number a search through that set to see if it belongs to the second.
    return f"{200000 // divisor}\n"
