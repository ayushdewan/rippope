import sys


def main():
    data = sys.stdin.buffer.read().split()
    n = int(data[0])
    pos = [0] * n
    for i, x in enumerate(map(int, data[1:])):
        pos[x - 1] = i
    print(1 + sum([b < a for a, b in zip(pos, pos[1:])]))


main()
