from shared import Dice, line

ID = "gcj/2010qr-C"
SIZE = "100,000,000 rides"
LIMIT_MS = 2000
SMALL = 2000


def make(divisor=1):
    # Slow: playing every ride means 100 to 999 groups getting on 100 million times, in each case. Working out once for each group
    # who rides with it and then only counting the rides is a right way, so there are just four cases for it to get through.
    dice = Dice(2010)
    same, small, big, pairs = [10**7] * 1000, dice.numbers(1000, 1, 10**6), dice.numbers(1000, 1, 10**7), dice.numbers(1000, 1, 2)
    # In the second case all but the last group find room: "do they all fit?" is no short cut.
    cases = [(10**9, same), (sum(small) - 1, small), (10**9, big), (sum(pairs) // 2, pairs)]
    return "\n".join(["4", *(f"{(10**8 - 11 * i) // divisor} {k} 1000\n{line(g)}" for i, (k, g) in enumerate(cases))]) + "\n"
