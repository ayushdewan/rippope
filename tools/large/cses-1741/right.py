import sys


def main():
    data = list(map(int, sys.stdin.buffer.read().split()))
    x1, y1, x2, y2 = data[1::4], data[2::4], data[3::4], data[4::4]
    ys = sorted(set(y1 + y2))
    place = {y: i for i, y in enumerate(ys)}
    size = 1
    while size < len(ys):
        size *= 2
    count = [0] * (2 * size)
    covered = [0] * (4 * size)
    # full[v] is the height that node v stands for
    full = [0] * (2 * size)
    for i in range(len(ys) - 1):
        full[size + i] = ys[i + 1] - ys[i]
    for v in range(size - 1, 0, -1):
        full[v] = full[2 * v] + full[2 * v + 1]
    events = []
    for a, b, c, d in zip(x1, y1, x2, y2):
        low, high = place[b] + size, place[d] + size
        events.append((a, 1, low, high))
        events.append((c, -1, low, high))
    events.sort()
    area = 0
    last = events[0][0]
    for x, d, l, r in events:
        area += (x - last) * covered[1]
        last = x
        a, b = l, r - 1
        while l < r:
            if l & 1:
                count[l] += d
                covered[l] = full[l] if count[l] else covered[2 * l] + covered[2 * l + 1]
                l += 1
            if r & 1:
                r -= 1
                count[r] += d
                covered[r] = full[r] if count[r] else covered[2 * r] + covered[2 * r + 1]
            l >>= 1
            r >>= 1
        a >>= 1
        b >>= 1
        while a:
            covered[a] = full[a] if count[a] else covered[2 * a] + covered[2 * a + 1]
            if a != b:
                covered[b] = full[b] if count[b] else covered[2 * b] + covered[2 * b + 1]
            a >>= 1
            b >>= 1
    print(area)


main()
