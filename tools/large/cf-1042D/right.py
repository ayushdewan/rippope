import sys
from bisect import bisect_left, bisect_right

def main():
    data = sys.stdin.buffer.read().split()
    n, t = int(data[0]), int(data[1])
    p = [0]
    for x in data[2:2 + n]:
        p.append(p[-1] + int(x))
    s = sorted(set(p))
    m = len(s)
    bit = [0] * (m + 1)
    ans = 0
    for r, x in enumerate(p):
        ans += r
        i = bisect_right(s, x - t)
        while i:
            ans -= bit[i]
            i &= i - 1
        i = bisect_left(s, x) + 1
        while i <= m:
            bit[i] += 1
            i += i & -i
    print(ans)

main()
