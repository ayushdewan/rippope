ID = "cses/1135"
SIZE = "50,000 nodes and 44,000 questions"
LIMIT_MS = 1000
SMALL = 8


def make(divisor=1):
    # Two long branches from node 1. Every question joins the deep quarter of one with the deep quarter of the other, so walking up to
    # the meeting point takes some 43,000 steps and a search visits most of the tree. The starts are too many to share work.
    n, q = 50000 // divisor, 44000 // divisor
    half = (n - 1) // 2
    edges = [(0 if i in (1, half + 1) else i - 1, i) for i in range(1, n)]
    label = lambda i: i + 1
    deep = half // 4
    asked = []
    for i in range(q):
        # Both ends step along their branch, at different speeds: every question is new, and the text still packs.
        a = 1 + half - deep + i % deep
        b = 1 + half + half - deep + (3 * i + i // deep) % deep
        if i % 2:
            a, b = b, a
        asked.append(f"{label(a)} {label(b)}")
    return "\n".join([f"{n} {q}", *(f"{label(a)} {label(b)}" for a, b in edges), *asked]) + "\n"
