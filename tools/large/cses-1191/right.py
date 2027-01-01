import sys

def main():
    data = list(map(int, sys.stdin.buffer.read().split()))
    n, k = data[0], data[1]
    a = data[2:]
    a += a
    m = 2 * n
    up = []
    r, total = 0, 0
    for l in range(m):
        while r < m and r - l < n and total + a[r] <= k:
            total += a[r]
            r += 1
        up.append(r)
        total -= a[l]
    up.append(m)
    ups = [up]
    for _ in range(17):
        up = [up[x] for x in up]
        ups.append(up)
    ups = [(1 << j, ups[j]) for j in range(17, -1, -1)]
    # The first cut can be taken inside the first part.
    cur = list(range(n))
    steps = [1] * n
    for size, up in ups:
        for s, c in enumerate(cur):
            t = up[c]
            if t < s + n:
                cur[s] = t
                steps[s] += size
    print(min(steps))

main()
