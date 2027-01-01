import sys
from bisect import bisect_left, bisect_right

def main():
    data = iter(map(int, sys.stdin.buffer.read().split()))
    n, q = next(data), next(data)
    places = [[] for _ in range(30)]
    sums = [[0] for _ in range(30)]
    tables = [[[]] for _ in range(30)]
    for i in range(1, n + 1):
        x = next(data)
        k = x.bit_length() - 1
        places[k].append(i)
        sums[k].append(sums[k][-1] + x)
        tables[k][0].append(x)
    groups = []
    for pos, pre, table in zip(places, sums, tables):
        if not pos:
            continue
        half = 1
        while 2 * half <= len(pos):
            row = table[-1]
            table.append([a if a < b else b for a, b in zip(row, row[half:])])
            half *= 2
        groups.append((pos, pre, table))
    out = []
    for a, b in zip(data, data):
        reach = 0
        for pos, pre, table in groups:
            lo = bisect_left(pos, a)
            hi = bisect_right(pos, b, lo)
            if lo == hi:
                continue
            j = (hi - lo).bit_length() - 1
            row = table[j]
            x = row[lo]
            y = row[hi - (1 << j)]
            if (x if x < y else y) > reach + 1:
                break
            reach += pre[hi] - pre[lo]
        out.append(reach + 1)
    print("\n".join(map(str, out)))

main()
