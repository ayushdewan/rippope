import sys
from heapq import heappush, heappop


def main():
    data = sys.stdin.buffer.read().split()
    n, k = int(data[0]), int(data[1])
    # Each number with its place as one key, so that no two are equal. lower holds the keys negated.
    keys = [(int(v) << 18) | i for i, v in enumerate(data[2:])]
    lower, upper, below = [], [], [False] * n
    size, want, out = 0, (k + 1) // 2, []
    total, small = 0, 0  # the sums of the window and of its lower part
    for i, key in enumerate(keys):
        gone = i - k
        total += key >> 18
        if gone >= 0:
            total -= keys[gone] >> 18
            if below[gone]:
                size -= 1
                small -= keys[gone] >> 18
        while lower and (-lower[0] & 262143) <= gone:
            heappop(lower)
        if lower and key < -lower[0]:
            heappush(lower, -key)
            below[i] = True
            size += 1
            small += key >> 18
        else:
            heappush(upper, key)
        while size > want:
            top = -heappop(lower)
            j = top & 262143
            if j > gone:
                below[j] = False
                heappush(upper, top)
                size -= 1
                small -= top >> 18
        while size < want and upper:
            top = heappop(upper)
            j = top & 262143
            if j > gone:
                below[j] = True
                heappush(lower, -top)
                size += 1
                small += top >> 18
        if i >= k - 1:
            while (-lower[0] & 262143) <= gone:
                heappop(lower)
            median = -lower[0] >> 18
            out.append(median * want - small + (total - small) - median * (k - want))
    print(*out)


main()
