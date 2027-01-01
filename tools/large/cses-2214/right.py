import sys


def main():
    n, k = map(int, sys.stdin.buffer.read().split())
    low, high = 1, n
    out = []
    for rest in range(n - 1, -1, -1):
        if k >= rest:
            out.append(high)
            high -= 1
            k -= rest
        else:
            out.append(low)
            low += 1
    print(" ".join(map(str, out)))


main()
