from shared import Dice

ID = "cses/3152"
SIZE = "140,000 numbers and 90,000 rounds"
LIMIT_MS = 1000
SMALL = 14


def make(divisor=1):
    # Slow: the rounds one after another, 90,000 of them over 140,000 numbers. The numbers fall almost all the way,
    # so no round is the last one before the end and nearly every comparison swaps.
    n, k, dice = 140000 // divisor, 90000 // divisor, Dice(3152)
    noise = dice.numbers(97, 0, 30)
    values = [(n - i) // 50 + noise[i % 97] + 1 for i in range(n)]
    return f"{n} {k}\n" + " ".join(map(str, values)) + "\n"
