ID = "cses/1130"
SIZE = "80,000 nodes"
LIMIT_MS = 1000
SMALL = 10


def make(divisor=1):
    # A long path 1-2-3-... with a large bunch of leaves at its far end. Peeling leaves by searching for the next one reads
    # past all peeled nodes, and every leaf of the bunch that looks for an augmenting path walks the whole path and fails.
    n = 80000 // divisor
    path = 50000 // divisor
    edges = [f"{i} {i + 1}" for i in range(1, path)]
    edges += [f"{path} {i}" for i in range(path + 1, n + 1)]
    return "\n".join([str(n), *edges]) + "\n"
