from shared import line

ID = "cses/1073"
SIZE = "200,000 cubes"
LIMIT_MS = 1000
SMALL = 20


def make(divisor=1):
    # Slow: a walk along the towers to the first larger top. 70,000 towers with a small top and 70,000 with a large one stand
    # first; each of the other 60,000 cubes is one smaller than the one before, so it belongs exactly between the two halves:
    # 70,000 towers to pass from the left and 70,000 from the right. The all-pairs method is slower still.
    towers, rest = 70000 // divisor, 60000 // divisor
    cubes = [1] * towers + [70000] * towers + list(range(69999, 69999 - rest, -1))
    return f"{len(cubes)}\n{line(cubes)}\n"
