from shared import Dice, line

ID = "cses/1688"
SIZE = "80,000 employees and 40,000 queries"
LIMIT_MS = 1000
SMALL = 10


def make(divisor=1):
    # Slow: one step at a time towards the common boss. A short common stem of 400, and from it, at two different heights,
    # two lines of bosses about 40,000 long. Every query is far below its answer: two deep employees of different lines,
    # or one deep and one near the top of the same line.
    n, q, dice = 80000 // divisor, 40000 // divisor, Dice(1688)
    stem = 400 // divisor
    boss = [i - 1 for i in range(2, stem + 1)]
    for i in range(stem + 1, n + 1):
        line_of = (i - stem - 1) % 2
        boss.append(i - 2 if i > stem + 2 else stem // 2 * (line_of + 1))
    queries = []
    for s in range(q):
        a = n - s * 7 % (n // 10)
        if s % 4 == 3:
            b = (a - stem - 1) % 2 + stem + 1 + 2 * (s % (n // 40))
        else:
            b = a - 1 - 2 * (s * 3 % (n // 40))
        queries.append(f"{a} {b}" if s % 8 < 4 else f"{b} {a}")
    return "\n".join([f"{n} {q}", line(boss), *queries]) + "\n"
