from shared import Dice, line, repeat

ID = "cses/1649"
LIMIT_MS = 700
SIZE = "200,000 numbers and 60,000 queries"
SMALL = 16


def make(divisor=1):
    # Nearly every query covers nearly the whole array. The smallest value of all stands first and last, outside every
    # query, so no loop may stop early; updates near the start change the answers as the queries go on.
    n, q, dice = 200000 // divisor, 60000 // divisor, Dice(1649)
    block = [dice.number(5, 9) for _ in range(1000)]
    values = repeat(block, n)
    values[0] = values[-1] = 1
    asked = []
    for i in range(q):
        if i % 20 == 0:
            asked.append(f"1 {2 + i // 20 % 9} {dice.number(2, 9)}")
        else:
            asked.append(f"2 {2 + i % 8} {n - 1 - i // 8}")
    return f"{n} {q}\n{line(values)}\n" + "\n".join(asked) + "\n"
