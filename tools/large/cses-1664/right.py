import sys


def main():
    data = list(map(int, sys.stdin.buffer.read().split()))
    n = data[0]
    starts, ends = data[2:2 * n + 2:2], data[3:2 * n + 2:2]
    top = max(ends)
    far = 1000001
    size = top + 2
    nxt = [far] * size
    for a, b in zip(starts, ends):
        if b < nxt[a]:
            nxt[a] = b
    for t in range(top, 0, -1):
        if nxt[t + 1] < nxt[t]:
            nxt[t] = nxt[t + 1]
    jumps = [(1, nxt)]
    step, table = 1, nxt
    while step * 2 <= n:
        step *= 2
        table = [table[t] if t <= top else far for t in table]
        jumps.append((step, table))
    jumps.reverse()
    out = []
    at = 2 * n + 2
    for a, b in zip(data[at::2], data[at + 1::2]):
        if a > top:
            out.append(0)
            continue
        found = 0
        for step, table in jumps:
            t = table[a]
            if t <= b:
                a = t
                found += step
        out.append(found)
    print("\n".join(map(str, out)))


main()
