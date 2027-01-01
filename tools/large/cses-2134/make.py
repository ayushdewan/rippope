from shared import Dice

ID = "cses/2134"
SIZE = "50,000 nodes and 25,000 queries"
LIMIT_MS = 1000
SMALL = 6


def make(divisor=1):
    # Slow: the tree is one long path and every question joins a node near one end with a node near the other, so a walk
    # takes almost 50,000 steps. No walk can stop early: the largest value on the path changes with the updates.
    n, q, dice = 50000 // divisor, 25000 // divisor, Dice(2134)
    end = n // 50
    values = [1 + i % 9 for i in range(n)]
    edges = [f"{i} {i + 1}" for i in range(1, n)]
    queries, raised = [], []
    for i in range(q):
        if i % 10 == 9:
            # Raise a node in the middle, or put the oldest of those back.
            if len(raised) > 20:
                queries.append(f"1 {raised.pop(0)} {1 + i % 9}")
            else:
                raised.append(dice.number(end + 1, n - end))
                queries.append(f"1 {raised[-1]} {dice.number(10, 999999999)}")
        else:
            a, b = 1 + i * 7 % end, n - i * 11 % end
            queries.append(f"2 {a} {b}" if i % 2 else f"2 {b} {a}")
    return "\n".join([f"{n} {q}", " ".join(map(str, values)), *edges, *queries]) + "\n"
