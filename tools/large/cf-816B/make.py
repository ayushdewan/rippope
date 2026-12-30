ID = "cf/816B"
SIZE = "200,000 recipes and 200,000 questions"
LIMIT_MS = 2500
SMALL = 20


def make(divisor=1):
    # Slow: every recipe marks nearly all 200,000 temperatures and every question counts nearly all of them again. Doing only one of
    # the two well leaves 200,000 * 200,000 steps. No two recipes are equal and no two questions, so there is nothing to merge or
    # to remember.
    n = 200000 // divisor
    ends = next(w for w in range(1, n) if w * w >= n)
    ranges = [f"{1 + i % ends} {n - i // ends}" for i in range(n)]
    return "\n".join([f"{n} {n // 2} {n}", *ranges, *ranges]) + "\n"
