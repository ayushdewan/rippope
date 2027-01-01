from shared import Dice, line, repeat

ID = "cses/3301"
SIZE = "120,000 numbers"
LIMIT_MS = 1000
SMALL = 15


def make(divisor=1):
    # The longest best ending can start anywhere before, so the plain way tries every start: 7,200,000,000 of them.
    # 5,000 random numbers, repeated: the answers are short and very long ones, and equal averages happen at every repeat.
    n, p, dice = 120000 // divisor, 5000 // divisor, Dice(3301)
    block = dice.numbers(p, 1, 1000000)
    return f"{n}\n{line(repeat(block, n))}\n"
