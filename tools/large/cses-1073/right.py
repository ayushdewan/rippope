import sys
from bisect import bisect_right


def main():
    data = sys.stdin.buffer.read().split()
    tops = []
    for x in map(int, data[1:]):
        i = bisect_right(tops, x)
        if i == len(tops):
            tops.append(x)
        else:
            tops[i] = x
    print(len(tops))


main()
