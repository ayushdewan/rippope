import sys
from bisect import bisect_left

def main():
    data = list(map(int, sys.stdin.buffer.read().split()))
    n = data[0]
    projects = sorted(zip(data[2::3], data[1::3], data[3::3]))
    ends = [b for b, a, p in projects]
    best = [0] * (n + 1)
    top = 0
    for i, (b, a, p) in enumerate(projects):
        value = best[bisect_left(ends, a, 0, i)] + p
        if value > top:
            top = value
        best[i + 1] = top
    print(top)

main()
