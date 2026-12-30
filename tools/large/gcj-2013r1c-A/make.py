from shared import Dice, repeat

ID = "gcj/2013r1c-A"
SIZE = "a name of 1,000,000 letters"
LIMIT_MS = 2000
SMALL = 100


def make(divisor=1):
    # Slow: going through all substrings takes L * L / 2 steps. In the second name the consonants begin only in the middle and it
    # takes a tenth of the name of them, so stopping at the first long enough run still leaves a quarter of these steps.
    letters, dice = 10**6 // divisor, Dice(2013)
    mixed = "".join(chr(97 + dice.number(0, 25)) for _ in range(1000))
    return f"2\n{repeat(mixed, letters)} 9\n{'e' * (letters // 2)}{'b' * (letters // 2)} {letters // 10}\n"
