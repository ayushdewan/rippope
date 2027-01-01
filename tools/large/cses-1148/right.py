import sys
from itertools import accumulate

def main():
    data = sys.stdin.buffer.read().split()
    n, m = int(data[0]), int(data[1])
    diff = [[0] * (m + 2) for _ in range(n + 2)]
    height = [0] * m
    for row in data[2:]:
        height = [h + 1 if c == 46 else 0 for h, c in zip(height, row)]
        heights, starts = [0], [0]
        for c, cur in enumerate(height + [0]):
            start = c
            while heights[-1] > cur:
                h = heights.pop()
                start = starts.pop()
                width = c - start
                low = heights[-1]
                if cur > low:
                    low = cur
                diff[h][width] += 1
                diff[low][width] -= 1
            if cur > heights[-1]:
                heights.append(cur)
                starts.append(start)
    above = [0] * (m + 2)
    out = []
    for h in range(n, 0, -1):
        above = [x + y for x, y in zip(above, diff[h])]
        total = accumulate(accumulate(above[m:0:-1]))
        out.append(" ".join(map(str, list(total)[::-1])))
    out.reverse()
    print("\n".join(out))

main()
