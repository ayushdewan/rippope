ID = "cses/1111"
SIZE = "900,000 letters"
LIMIT_MS = 1000
SMALL = 10


def make(divisor=1):
    # Nine blocks "abab...", "cdcd...", ..., each about 100,000 long, so that there are long palindromes around every centre
    # and no run of one letter to skip over. The longest is the seventh block, so a centre near the middle of the string does
    # not rule out the others. Slow: walk outwards from each centre, about 10^10 steps.
    lengths = [99989, 99991, 99993, 99995, 99997, 99999, 100007, 100001, 100003]
    lengths[-1] += 900000 - sum(lengths) - 2
    blocks = []
    for i, length in enumerate(lengths):
        length //= divisor
        pair = "abcdefghijklmnopqr"[2 * i:2 * i + 2]
        blocks.append((pair * length)[:length])
    return "".join(blocks) + "\n"
