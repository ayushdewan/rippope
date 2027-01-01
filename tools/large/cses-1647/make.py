from shared import Dice, line, repeat

ID = "cses/1647"
LIMIT_MS = 700
SIZE = "200,000 numbers and 87,000 questions"
SMALL = 16


def make(divisor=1):
    # Every question covers nearly the whole array. The smallest value of all stands first and last, outside every question,
    # so no loop may stop early; near the start the values rise, so the answers differ from question to question.
    n, q, dice = 200000 // divisor, 87000 // divisor, Dice(1647)
    block = [dice.number(5, 9) for _ in range(1000)]
    values = repeat(block, n)
    values[0] = values[-1] = 1
    values[1:11] = [2, 2, 2, 3, 3, 3, 4, 4, 4, 5]
    asked = "\n".join(f"{2 + i % 8} {n - 1 - i // 8}" for i in range(q))
    return f"{n} {q}\n{line(values)}\n{asked}\n"
