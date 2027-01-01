from shared import Dice, line, repeat

ID = "cses/3163"
SIZE = "200,000 numbers and 47,000 queries"
LIMIT_MS = 675
SMALL = 30


def make(divisor=1):
    # Slow: every query walks over almost the whole array and most values pass. No two queries are alike. A few values are
    # rare and large, so there are far too many different ones to keep a running count for each.
    n, q, dice = 200000 // divisor, 47000 // divisor, Dice(3163)
    x = repeat(dice.numbers(5003, 1, 9), n)
    for i in range(50, n, 97):
        x[i] = 1000 + i // 97
    rows = []
    for t in range(q):
        a = 1 + t % 251
        b = n - t // 251
        rows.append(f"{a} {b} {1 + t // 7 % 3} {7 + t // 11 % 3}")
    return f"{n} {q}\n{line(x)}\n" + "\n".join(rows) + "\n"
