import sys


def main():
    s = sys.stdin.buffer.read().split()[0]
    n = len(s)
    z = [0] * n
    l = r = 0
    for i in range(1, n):
        k = 0
        if i < r:
            k = z[i - l]
            if k > r - i:
                k = r - i
        if i + k >= r:
            while i + k < n and s[k] == s[i + k]:
                k += 1
            l, r = i, i + k
        z[i] = k
    out = [p for p in range(1, n) if p + z[p] == n]
    out.append(n)
    print(" ".join(map(str, out)))


main()
