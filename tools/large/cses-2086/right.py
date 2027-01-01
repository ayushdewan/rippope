import sys
from itertools import accumulate


def main():
    data = sys.stdin.buffer.read().split()
    n = int(data[0])
    k = int(data[1])
    prefix = [0] + list(accumulate(map(int, data[2:])))
    squares = [p * p for p in prefix]
    before = squares[:]  # the best cost of the first i numbers in one part
    for parts in range(2, k + 1):
        now = [0] * (n + 1)
        slopes = []
        starts = []
        head = 0
        # later parts need a number each, so i stops at n - (k - parts)
        for i in range(parts, n - k + parts + 1):
            p = prefix[i - 1]
            m = -2 * p
            b = before[i - 1] + squares[i - 1]
            while len(slopes) - head >= 2:
                m1 = slopes[-2]
                b1 = starts[-2]
                if (b - b1) * (m1 - slopes[-1]) > (starts[-1] - b1) * (m1 - m):
                    break
                slopes.pop()
                starts.pop()
            slopes.append(m)
            starts.append(b)
            if head >= len(slopes):
                head = len(slopes) - 1
            x = prefix[i]
            value = slopes[head] * x + starts[head]
            last = len(slopes) - 1
            while head < last:
                after = slopes[head + 1] * x + starts[head + 1]
                if after > value:
                    break
                value = after
                head += 1
            now[i] = squares[i] + value
        before = now
    print(before[n])


main()
