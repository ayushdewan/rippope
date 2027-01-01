import sys
from operator import xor


def main():
    data = list(map(int, sys.stdin.buffer.read().split()))
    n, k = data[0], data[1]
    a = data[2:]
    d, step = n - k, 1
    while step <= d:
        if d & step:
            a = list(map(xor, a, a[step:]))
        step *= 2
    print(" ".join(map(str, a)))


main()
