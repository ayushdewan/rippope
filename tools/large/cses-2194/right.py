import sys


def main():
    data = sys.stdin.buffer.read().split()
    points = sorted(zip(map(int, data[1::2]), map(int, data[2::2])))
    best = 10**20

    def solve(low, high):
        # returns the points of low..high sorted by y
        nonlocal best
        if high - low <= 3:
            part = points[low:high]
            for i, (x, y) in enumerate(part):
                for u, v in part[i + 1:]:
                    d = (x - u) * (x - u) + (y - v) * (y - v)
                    if d < best:
                        best = d
            return sorted([(y, x) for x, y in part])
        mid = (low + high) // 2
        middle = points[mid][0]
        both = solve(low, mid) + solve(mid, high)
        both.sort()
        reach = int(best ** 0.5) + 1
        a, b = middle - reach, middle + reach
        strip = [p for p in both if a <= p[1] <= b]
        for i, (y, x) in enumerate(strip):
            for j in range(i + 1, len(strip)):
                v, u = strip[j]
                if (v - y) * (v - y) >= best:
                    break
                d = (x - u) * (x - u) + (y - v) * (y - v)
                if d < best:
                    best = d
        return both

    solve(0, len(points))
    print(best)


main()
