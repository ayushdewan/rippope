from shared import Dice, repeat

ID = "cses/1740"
SIZE = "50,000 segments"
LIMIT_MS = 700
SMALL = 5


def make(divisor=1):
    # Slow: 25,000 horizontal against 25,000 vertical segments are 625 million pairs, and about one in three of them cross.
    # The vertical ones come in a jumbled order, so whether a pair passes a comparison cannot be guessed.
    # Horizontal ends are odd and vertical lines even (the other way round for y), so no end ever touches another segment.
    m, dice = 25000 // divisor, Dice(1740)
    ends = [(dice.number(0, 4), dice.number(5, 9)) for _ in range(499)]
    across, up = repeat(ends[:100], m), repeat(ends, m)
    tenth, hundredth = m // 10, m // 100
    jumbled = dice.shuffled(range(100))
    out = [f"{2 * a * tenth + 1} {2 * i} {2 * b * tenth + 1} {2 * i}" for i, (a, b) in enumerate(across)]
    for j, (c, d) in enumerate(up):
        x = 2 * (hundredth * jumbled[j % 100] + j // 100) + 2
        out.append(f"{x} {2 * c * tenth - 1} {x} {2 * d * tenth + 1}")
    return "\n".join([str(2 * m), *out]) + "\n"
