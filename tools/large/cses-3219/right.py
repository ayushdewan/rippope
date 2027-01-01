import sys
from heapq import heappush, heappop


def main():
    data = list(map(int, sys.stdin.buffer.read().split()))
    n, k = data[0], data[1]
    a = data[2:]
    count = [0] * (k + 1)
    for x in a[:k]:
        if x <= k:
            count[x] += 1
    missing = [v for v in range(k + 1) if not count[v]]
    answer = [missing[0]]
    for out, x in zip(a, a[k:]):
        if out <= k:
            count[out] -= 1
            if not count[out]:
                heappush(missing, out)
        if x <= k:
            count[x] += 1
        while count[missing[0]]:
            heappop(missing)
        answer.append(missing[0])
    print(" ".join(map(str, answer)))


main()
