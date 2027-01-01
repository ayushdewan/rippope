import sys
from operator import xor


def main():
    data = sys.stdin.buffer.read().split()
    n = int(data[0])
    m = 1
    while m < n:
        m *= 2
    f = list(map(int, data[1:])) + [0] * (m - n)
    bit = 1
    while bit < m:
        for start in range(bit, m, 2 * bit):
            f[start:start + bit] = map(xor, f[start:start + bit], f[start - bit:start])
        bit *= 2
    print(" ".join(map(str, f[:n])))


main()
