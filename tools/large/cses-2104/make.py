from shared import Dice, repeat

ID = "cses/2104"
SIZE = "100,000 letters and about 30,000 patterns"
LIMIT_MS = 1000
SMALL = 40


def make(divisor=1):
    # Nine tenths of the text is one block of a's and b's over and over; only the last tenth also has c's. Almost every
    # pattern starts with an a and has a c in it, so it is found near the very end or not at all, and a search looks at
    # the whole text first. All patterns differ.
    n, dice = 100000 // divisor, Dice(2104)
    block = "".join("b" if dice.number(1, 7) == 1 else "a" for _ in range(1000))
    tail_length = n // 10
    head = repeat(block, n - tail_length)
    tail = "".join("aaaaaaaaaaaabc"[dice.number(0, 13)] for _ in range(tail_length))
    text = head + tail
    found = {}
    total, limit = 0, 500000 // divisor

    def add(piece):
        nonlocal total
        if piece not in found and total + len(piece) <= limit:
            found[piece] = True
            total += len(piece)

    # many different lengths: a few early answers, and no shortcut of one length at a time
    for length in range(1, 500, 1 if divisor == 1 else divisor):
        add((block + block)[length:2 * length])
    # pieces of the last tenth, in order, and every ninth of them spoiled so that it is nowhere
    for length in (14, 17, 11, 20, 23):
        for start in range(tail_length - length):
            piece = tail[start:start + length]
            if piece[0] == "a" and "c" in piece:
                add(piece[:-2] + "cc" if start % 9 == 4 else piece)
    patterns = list(found)
    return "\n".join([text, str(len(patterns)), *patterns]) + "\n"
