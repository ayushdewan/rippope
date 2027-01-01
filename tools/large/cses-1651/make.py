from shared import Dice, line, repeat

ID = "cses/1651"
SIZE = "200,000 numbers and 57,500 queries"
LIMIT_MS = 1000
SMALL = 20


def make(divisor=1):
    # Slow: each update adds to nearly the whole array. A look-up comes after every fourth one, so updates can not all wait for the end.
    # (Keeping the updates and replaying them for each look-up stays fast at this input size; only the plain loop is stopped.)
    n, groups, dice = 200000 // divisor, 11500 // divisor, Dice(1651)
    values = repeat(dice.numbers(1000, 1, 9), n)
    queries = []
    for i in range(groups):
        queries.extend(f"1 {1 + j % 9} {n - j % 997 // divisor} {1 + j % 7}" for j in range(4 * i, 4 * i + 4))
        queries.append(f"2 {1 + i * 7919 % n}")
    return "\n".join([f"{n} {5 * groups}", line(values), *queries]) + "\n"
