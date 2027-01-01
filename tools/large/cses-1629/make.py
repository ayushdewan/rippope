ID = "cses/1629"
SIZE = "88,000 movies"
LIMIT_MS = 1000
SMALL = 8


def make(divisor=1):
    # Three of four movies can be watched one after another, so tens of thousands are chosen: a program that searches all movies
    # for the next one each time does billions of steps. The fourth overlaps two of them. The lines come latest first.
    n = 88000 // divisor
    out = [str(n)]
    for k in reversed(range(n // 4)):
        t = 16 * k + 1
        out += [f"{t + 2} {t + 6}", f"{t + 8} {t + 11}", f"{t + 12} {t + 15}", f"{t + 4} {t + 9}"]
    return "\n".join(out) + "\n"
