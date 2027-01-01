import sys
from itertools import accumulate
from operator import xor

def main():
    data = sys.stdin.buffer.read().split()
    pref = list(accumulate(map(int, data[1:]), xor, initial=0))
    top = max(pref).bit_length()
    best = 0
    for b in range(top - 1, -1, -1):
        best <<= 1
        want = best | 1
        seen = {p >> b for p in pref}
        if any(s ^ want in seen for s in seen):
            best = want
    print(best)

main()
