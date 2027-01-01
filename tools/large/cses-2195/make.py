from shared import Dice

ID = "cses/2195"
LIMIT_MS = 1000
SIZE = "52,000 points, nearly all on the hull"
SMALL = 8


def make(divisor=1):
    # Two parabolas facing each other: nearly every point is a corner of the hull, so wrapping it point by point looks at all
    # points once for each of them. The two upright sides carry points in the middle of a side, and a few points are inside.
    m, dice = 13000 // divisor, Dice(2195)
    step = [i * (i - 1) // 2 for i in range(m + 1)]
    top = 2 * step[m] + 2 * m
    points = []
    for i in range(-m, m + 1):
        low = step[abs(i)]
        points.append((i, low))
        points.append((i, top - low))
        if i % 200 == 7:
            points.append((i, step[m] + m + dice.number(-m, m)))
    for x in (-m, m):
        points += [(x, step[m] + j) for j in range(1, 2 * m, 40)]
    return f"{len(points)}\n" + "".join(f"{x} {y}\n" for x, y in points)
