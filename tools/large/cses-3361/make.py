from shared import Dice, line, repeat

ID = "cses/3361"
SIZE = "two arrays of 100,000 numbers"
LIMIT_MS = 1000
SMALL = 10


def make(divisor=1):
    # Slow: every pair of prefix lengths, 10^10 of them. Both arrays get richer in steps and end in a poor tail, so the best
    # prefixes are long ones ending inside the arrays. The numbers jump up and down everywhere, so very many places look like
    # the end of a prefix, and nothing near the start says where the best one is.
    n, dice = 100000 // divisor, Dice(3361)

    # Both arrays have the same average in their rich part, the second one over 4/5 of the length, so long prefixes of both are
    # wanted and their lengths differ.
    shares = [(0.25, 2000, 5000), (0.2, 3000, 6000), (0.4, 7000, 9999), (0.15, 1000, 3000)]
    blocks = [dice.numbers(500, low, high) for _, low, high in shares]

    def array(blocks, part):
        out = []
        for (share, _, _), block in zip(shares, blocks):
            out += repeat(block, int(share * part * n))
        return out + repeat(blocks[-1], n - len(out))

    a = array(blocks, 1)
    b = array([dice.shuffled(block) for block in blocks], 0.8)
    return f"{n}\n{line(a)}\n{line(b)}\n"
