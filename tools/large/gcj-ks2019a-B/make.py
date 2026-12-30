ID = "gcj/ks2019a-B"
SIZE = "a grid of 250 x 250"
LIMIT_MS = 2000
SMALL = 4


def make(divisor=1):
    # Slow: trying each of 62,500 squares and working out the whole grid again takes 62,500 * 62,500 steps for each grid. Trying each
    # square with the old distances at hand takes as many, but quick ones, so there are three grids where only the last rows are far
    # from an office: there, stopping at the first square that is too far comes late.
    s = 250 // divisor

    def late(down, across):
        return lambda r, c: r < s - s // 10 and r % down == c % across == 0

    grids = (
        (s, s, lambda r, c: r == c == 0),
        (s, s, lambda r, c: (r, c) in ((0, 0), (0, s - 1), (s - 1, 0))),
        (s, s - s // 25, late(5, 5)),
        (s, s, late(4, 7)),
        (s, s, late(6, 3)),
        (s, s, lambda r, c: r == c),
        (s, s, lambda r, c: r == c == s // 2),
    )
    rows = (f"{h} {w}\n" + "\n".join("".join("01"[office(r, c)] for c in range(w)) for r in range(h)) for h, w, office in grids)
    return "\n".join([str(len(grids)), *rows]) + "\n"
