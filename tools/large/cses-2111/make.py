from shared import line

ID = "cses/2111"
SIZE = "66,000 apples, 66,000 bananas and weights up to 200,000"
LIMIT_MS = 1000
SMALL = 16


def make(divisor=1):
    # All weights of a kind are different, so there is nothing to count together: pair by pair is 4 billion steps,
    # and weight by weight over the whole range is 13 billion. Apples are every third weight and bananas every third
    # from 1, so the pairs spread over the whole range of sums.
    k = 200000 // divisor
    a, b = list(range(3, k + 1, 3)), list(range(1, k + 1, 3))
    return f"{k} {len(a)} {len(b)}\n{line(a)}\n{line(b)}\n"
