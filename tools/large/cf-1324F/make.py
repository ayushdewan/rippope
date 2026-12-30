from shared import Dice, line, repeat

ID = "cf/1324F"
SIZE = "a tree of 150,000 vertices"
LIMIT_MS = 2000
SMALL = 50


def make(divisor=1):
    # Slow: walking the whole tree from every vertex takes n * n steps. Two thirds of the vertices are leaves around vertex 1, so
    # remembering the result of each direction, but going through all neighbours for it, takes 100,000 * 100,000 steps there.
    # The others are in 1,000 paths of 50 that begin at vertex 1: short enough for solutions that call themselves. With 200,000
    # vertices the file would be too large, and nothing would be harder.
    leaves, others, paths = 100000 // divisor, 50000 // divisor, 1000 // divisor
    edges = [f"1 {i}" for i in range(2, leaves + 1)]
    edges += (f"{leaves + i - paths if i > paths else 1} {leaves + i}" for i in range(1, others + 1))
    colors = repeat(Dice(1324).numbers(1000, 0, 1), leaves + others)
    return "\n".join([str(leaves + others), line(colors), *edges]) + "\n"
