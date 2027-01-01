import sys
from itertools import accumulate


def main():
    a = list(map(int, sys.stdin.buffer.read().split()[1:]))
    print(sum(accumulate(a, max)) - sum(a))


main()
