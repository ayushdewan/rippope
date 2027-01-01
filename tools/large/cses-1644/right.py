import sys
from itertools import accumulate
from collections import deque

def main():
    data = list(map(int, sys.stdin.buffer.read().split()))
    n, a, b = data[:3]
    pref = [0, *accumulate(data[3:])]
    starts, values = deque(), deque()
    best = -10**18
    for r in range(a, n + 1):
        new = pref[r - a]
        while values and values[-1] >= new:
            values.pop()
            starts.pop()
        starts.append(r - a)
        values.append(new)
        if starts[0] < r - b:
            starts.popleft()
            values.popleft()
        if pref[r] - values[0] > best:
            best = pref[r] - values[0]
    print(best)

main()
