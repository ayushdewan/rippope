import sys


def main():
    data = sys.stdin.buffer.read().split()
    rows = [int(row, 2) for row in data[1:]]
    total = 0
    for i, a in enumerate(rows):
        total += sum([c * (c - 1) for c in [(a & b).bit_count() for b in rows[i + 1:]]])
    print(total // 2)


main()
