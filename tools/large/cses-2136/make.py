from shared import Dice

ID = "cses/2136"
SIZE = "20,000 strings of 30 bits"
LIMIT_MS = 1000
SMALL = 5


def code(dice):
    """2^15 words of 30 bits, any two different in at least 6 places: a linear code, built one row at a time."""
    words = [0]
    for bit in range(15):
        while True:
            row = dice.number(0, 2**15 - 1) << 15 | 1 << bit
            if all(bin(w ^ row).count("1") >= 6 for w in words):
                break
        words += [w ^ row for w in words]
    return words


def make(divisor=1):
    # Slow: no two strings are closer than 6, so there is no 0 to leave at, and every one of the 2*10^8 pairs has to be compared.
    n, dice = 20000 // divisor, Dice(2136)
    words = code(dice)
    shift = dice.number(0, 2**30 - 1)
    chosen = [words[i] ^ shift for i in dice.different(n, 0, len(words) - 1)]
    return f"{n} 30\n" + "".join(f"{w:030b}\n" for w in chosen)
