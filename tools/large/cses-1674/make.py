from shared import Dice, line, repeat

ID = "cses/1674"
SIZE = "120,000 employees"
LIMIT_MS = 1000
SMALL = 10


def make(divisor=1):
    # Slow: a chain of 40,000 bosses with 80,000 employees under its lower end, so walking up from everybody takes 4 * 10^9 steps.
    # A boss has mostly a higher number than the employee, so the numbers cannot be taken in order.
    n, dice = 120000 // divisor, Dice(1674)
    deep = n // 3
    # 1 is above `deep`, which is above deep - 1, and so on down to 2.
    chain = [i + 1 for i in range(2, deep)] + [1]
    block = dice.numbers(997, 2, 2 + deep // 100)
    return f"{n}\n{line(chain + repeat(block, n - deep))}\n"
