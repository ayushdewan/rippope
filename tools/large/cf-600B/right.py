import sys
from bisect import bisect_right

def main():
    data = list(map(int, sys.stdin.buffer.read().split()))
    n, m = data[0], data[1]
    a = sorted(data[2:2 + n])
    print(*[bisect_right(a, x) for x in data[2 + n:2 + n + m]])

main()
