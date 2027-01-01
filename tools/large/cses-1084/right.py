import sys


def main():
    d = sys.stdin.buffer.read().split()
    n, m, k = int(d[0]), int(d[1]), int(d[2])
    a = sorted(map(int, d[3:3 + n]))
    b = sorted(map(int, d[3 + n:3 + n + m]))
    i = j = ans = 0
    while i < n and j < m:
        gap = b[j] - a[i]
        if gap < -k:
            j += 1
        elif gap > k:
            i += 1
        else:
            ans += 1
            i += 1
            j += 1
    print(ans)


main()
