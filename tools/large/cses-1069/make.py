from shared import Dice

ID = "cses/1069"
SIZE = "a sequence of 900,000 letters"
LIMIT_MS = 1000
SMALL = 30


def make(divisor=1):
    # Slow: from every letter it walks to the end of the block. Blocks of about 100,000 letters make that 40 billion steps.
    # The longest block is in the middle and only a little longer than the others, so no early stop is safe.
    n, dice = 900000 // divisor, Dice(1069)
    lengths = [dice.number(90000, 110000) // divisor for _ in range(7)]
    lengths.insert(4, 120011 // divisor)
    out, last = [], ""
    for k in lengths:
        last = "ACGT"[("ACGT".find(last) + dice.number(1, 3)) % 4]
        out.append(last * k)
    text = "".join(out)
    tail = "".join("ACGT"[i % 4] for i in range(max(0, n - len(text))))
    return (text + tail)[:n] + "\n"
