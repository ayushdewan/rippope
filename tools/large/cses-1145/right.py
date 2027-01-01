import sys
from bisect import bisect_left

def main():
    data = sys.stdin.buffer.read().split()
    tails = []
    size = 0
    for x in map(int, data[1:]):
        i = bisect_left(tails, x)
        if i == size:
            tails.append(x)
            size += 1
        else:
            tails[i] = x
    print(size)

main()
