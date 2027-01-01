import sys


def main():
    d = sys.stdin.buffer.read().split()
    x = int(d[1])
    p = sorted(map(int, d[2:]))
    l, r, ans = 0, len(p) - 1, 0
    while l <= r:
        if l < r and p[l] + p[r] <= x:
            l += 1
        r -= 1
        ans += 1
    print(ans)


main()
