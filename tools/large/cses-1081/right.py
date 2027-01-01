import sys


def main():
    data = sys.stdin.buffer.read().split()
    values = list(map(int, data[1:]))
    top = max(values)
    count = [0] * (top + 1)
    for x in values:
        count[x] += 1
    for g in range(top, 0, -1):
        if sum(count[g::g]) >= 2:
            print(g)
            return


main()
