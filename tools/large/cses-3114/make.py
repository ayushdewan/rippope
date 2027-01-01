from shared import Dice

ID = "cses/3114"
SIZE = "39,000 nodes and 68,000 queries"
LIMIT_MS = 1000
SMALL = 16


def make(divisor=1):
    # Slow: a route is walked node by node, or searched, for every query. The tree is one long path, every query goes from
    # near one end to near the other, and no node on the path has a coin, so the walk can never stop early.
    n, q, dice = 39000 // divisor, 68000 // divisor, Dice(3114)
    legs = [(5, 900), (9, 410), (14, 130), (21, 7), (37, 3)]   # (where, how long) as parts of 40 of the path; a coin at each tip
    legs = [(at, max(1, length // divisor)) for at, length in legs]
    spine = n - sum(length for _, length in legs)
    end = max(2, 400 // divisor)
    # Nodes 1..end lie at the start of the path, end+1..2*end at its far end, so that the queries are short to write.
    path = list(range(1, end + 1)) + list(range(2 * end + 1, spine + 1)) + list(range(end + 1, 2 * end + 1))
    edges = [f"{u} {v}" for u, v in zip(path, path[1:])]
    coin, node = ["0"] * n, spine
    for at, length in legs:
        last = path[spine * at // 40]
        for _ in range(length):
            node += 1
            edges.append(f"{last} {node}")
            last = node
        coin[last - 1] = "1"
    queries = []
    for i in range(q):
        a = 1 + i % end
        b = end + 1 + (i // end + i * 7) % end
        queries.append(f"{a} {b}" if i % 3 else f"{b} {a}")
    return "\n".join([f"{n} {q}", " ".join(coin), *edges, *queries]) + "\n"
