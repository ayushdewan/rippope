import sys

def main():
    data = list(map(int, sys.stdin.buffer.read().split()))
    p = 1
    for tc in range(1, data[0] + 1):
        R, k, n = data[p:p + 3]
        g = data[p + 3:p + 3 + n]
        p += 3 + n
        nxt, load = [], []
        for i in range(n):
            s, j, c = 0, i, 0
            while c < n and s + g[j] <= k:
                s += g[j]
                j = j + 1 if j + 1 < n else 0
                c += 1
            nxt.append(j)
            load.append(s)
        seen = {}  # group at the front -> (ride, money so far)
        total = at = r = 0
        while r < R:
            if at in seen:
                first, money = seen[at]
                length = r - first
                times = (R - r) // length
                total += times * (total - money)
                r += times * length
                seen = {}
                if r >= R:
                    break
            seen[at] = r, total
            total += load[at]
            at = nxt[at]
            r += 1
        print(f"Case #{tc}: {total}")

main()
