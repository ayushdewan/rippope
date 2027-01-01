import sys


def main():
    data = sys.stdin.buffer.read().split()
    n = int(data[0])
    x = int(data[1])
    strengths = list(map(int, data[2:n + 2]))
    factors = list(map(int, data[n + 2:]))

    # the lines of the lower hull: slopes fall, the query points rise
    slopes = [x]
    starts = [0]
    head = 0
    cost = 0
    for i in range(n):
        s = strengths[i]
        cost = slopes[head] * s + starts[head]
        while head + 1 < len(slopes):
            after = slopes[head + 1] * s + starts[head + 1]
            if after > cost:
                break
            cost = after
            head += 1
        if i == n - 1:
            break
        m = factors[i]
        if slopes[-1] == m and len(slopes) > head:
            if starts[-1] <= cost:
                continue
            slopes.pop()
            starts.pop()
        while len(slopes) - head >= 2:
            m1, b1, m2, b2 = slopes[-2], starts[-2], slopes[-1], starts[-1]
            if (cost - b1) * (m1 - m2) > (b2 - b1) * (m1 - m):
                break
            slopes.pop()
            starts.pop()
        slopes.append(m)
        starts.append(cost)
        if head >= len(slopes):
            head = len(slopes) - 1
    print(cost)


main()
