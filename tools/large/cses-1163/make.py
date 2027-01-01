from shared import line

ID = "cses/1163"
SIZE = "140,000 traffic lights"
LIMIT_MS = 700
SMALL = 10


def make(divisor=1):
    # Every light goes near the middle of one of the longest passages, so the longest one is split again and again and can
    # never just be remembered. All lights but the last few stay in the list for good.
    n = 140000 // divisor
    x = 2**23
    lights, parts = [], 2
    while len(lights) < n:
        lights.extend(range(x // parts, x, 2 * x // parts))
        parts *= 2
    del lights[n:]
    return f"{x} {n}\n{line(lights)}\n"
