ID = "cses/2079"
LIMIT_MS = 1000
SIZE = "80,000 nodes"
SMALL = 10


def make(divisor=1):
    # A long path from node 1 with a leaf on each of its first 5,000 and its last 20,000 nodes. The centroid is node 35,000
    # (not half the number of nodes), and counting what hangs below a node again at every step of the way is far too slow.
    path, first, last = 55000 // divisor, 5000 // divisor, 20000 // divisor
    edges = [f"{i} {i + 1}" for i in range(1, path)]
    edges += [f"{i} {path + i}" for i in range(1, first + 1)]
    edges += [f"{path - last + i} {path + first + i}" for i in range(1, last + 1)]
    return f"{path + first + last}\n" + "\n".join(edges) + "\n"
