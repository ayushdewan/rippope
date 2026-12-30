import sys
from itertools import accumulate

def main():
    data = list(map(int, sys.stdin.buffer.read().split()))
    squares = [i * i for i in range(3200)]
    p = 1
    for tc in range(1, data[0] + 1):
        n = data[p]
        sums = list(accumulate(data[p + 1:p + 1 + n], initial=0))
        p += 1 + n
        low = min(sums)
        count = [0] * (max(sums) - low + 1)  # earlier prefix sums
        least = total = 0
        for x in sums:
            if x < least:
                least = x
            room = x - least
            x -= low
            for s in squares:
                if s > room:
                    break
                total += count[x - s]
            count[x] += 1
        print(f"Case #{tc}: {total}")

main()
