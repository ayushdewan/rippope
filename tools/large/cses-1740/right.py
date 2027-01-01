import sys
from bisect import bisect_left


def main():
    data = list(map(int, sys.stdin.buffer.read().split()))
    events = []
    ys = set()
    for x1, y1, x2, y2 in zip(data[1::4], data[2::4], data[3::4], data[4::4]):
        ys.add(y1)
        ys.add(y2)
        if y1 == y2:
            events.append((x1, 2, y1, y1))
            events.append((x2, 0, y1, y1))
        else:
            events.append((x1, 1, y1, y2))
    ys = sorted(ys)
    place = {y: i + 1 for i, y in enumerate(ys)}
    size = len(ys)
    tree = [0] * (size + 1)
    events.sort()
    total = 0
    for x, kind, y1, y2 in events:
        if kind == 1:
            i = place[y2]
            while i:
                total += tree[i]
                i &= i - 1
            i = place[y1] - 1
            while i:
                total -= tree[i]
                i &= i - 1
        else:
            d = 1 if kind == 2 else -1
            i = place[y1]
            while i <= size:
                tree[i] += d
                i += i & -i
    print(total)


main()
