import sys


def main():
    data = list(map(int, sys.stdin.buffer.read().split()))
    n = data[0]
    jump = [0] + data[2:n + 2]
    ends = data[n + 2::2]
    steps = data[n + 3::2]
    # all queries take one power of two at a time
    for bit in range(30):
        ends = [jump[x] if k >> bit & 1 else x for x, k in zip(ends, steps)]
        if bit < 29:
            jump = list(map(jump.__getitem__, jump))
    print("\n".join(map(str, ends)))


main()
