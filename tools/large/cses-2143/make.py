from shared import Dice

ID = "cses/2143"
SIZE = "40,000 nodes and 35,000 queries"
LIMIT_MS = 1000
SMALL = 10


def make(divisor=1):
    # Nodes 1..h are one long path, node h+p hangs from node p. "No" asks for the leaf just behind the start, so the search
    # from the start runs to the end of the path, and one back from the leaf runs to its beginning.
    h, q, dice = 20000 // divisor, 35000 // divisor, Dice(2143)
    edges = []
    for p in range(1, h + 1):
        step = [f"{p} {p + 1}"] if p < h else []
        leaf = [f"{p} {h + p}"]
        edges += step + leaf if dice.number(0, 1) else leaf + step
        if p % 50 == 0 and p < h:
            edges.append(f"{p + 1} {p}")
    asked = []
    for i in range(q):
        if i * 7 % 10 < 6:
            p = h * 3 // 20 + i * 7919 % (h * 7 // 10)
            asked.append(f"{p + 1 + i % 3} {h + p}")
        else:
            a = 1 + i * 13 % (h // 4)
            b = h * 3 // 4 + i * 11 % (h // 4)
            asked.append(f"{a} {b + h * (i % 2)}")
    return "\n".join([f"{2 * h} {len(edges)} {q}", *edges, *asked]) + "\n"
