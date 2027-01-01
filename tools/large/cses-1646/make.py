from shared import Dice, line, repeat

ID = "cses/1646"
LIMIT_MS = 1000
SIZE = "200,000 numbers and 85,000 questions"
SMALL = 16


def make(divisor=1):
    # Every question covers nearly the whole array, so adding it up value by value costs n each time.
    n, q, dice = 200000 // divisor, 85000 // divisor, Dice(1646)
    block = [dice.number(10**8, 10**9) if i % 500 == 7 else dice.number(1, 9) for i in range(1000)]
    asked = "\n".join(f"{1 + i % 9} {n - i // 9}" for i in range(q))
    return f"{n} {q}\n{line(repeat(block, n))}\n{asked}\n"
