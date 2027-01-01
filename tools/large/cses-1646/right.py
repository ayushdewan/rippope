import sys
from itertools import accumulate

def main():
    data = sys.stdin.buffer.read().split()
    n = int(data[0])
    pref = [0, *accumulate(map(int, data[2:n + 2]))]
    rest = iter(data[n + 2:])
    print("\n".join([str(pref[int(b)] - pref[int(a) - 1]) for a, b in zip(rest, rest)]))

main()
