import sys

def main():
    data = sys.stdin.buffer.read().split()
    n, m = int(data[0]), int(data[1])
    w = m + 1
    # A wall around the map, so no step has to be checked for leaving it.
    g = b"#" * w + b"#".join(data[2:2 + n]) + b"#" * (w + 1)
    start, target = g.index(b"A"), g.index(b"B")
    came = [None] * len(g)
    free = [c != 35 for c in g]
    free[start] = False
    moves = ((-1, "L"), (1, "R"), (-w, "U"), (w, "D"))
    queue = [start]
    push = queue.append
    for u in queue:
        if u == target:
            break
        for step, letter in moves:
            v = u + step
            if free[v]:
                free[v] = False
                came[v] = (step, letter)
                push(v)
    if came[target] is None:
        print("NO")
        return
    path = []
    u = target
    while u != start:
        step, letter = came[u]
        path.append(letter)
        u -= step
    path.reverse()
    print("YES")
    print(len(path))
    print("".join(path))

main()
