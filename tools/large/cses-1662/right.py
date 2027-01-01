import sys


def main():
    data = sys.stdin.buffer.read().split()
    n = int(data[0])
    count = [0] * n
    count[0] = 1
    total = found = 0
    for a in map(int, data[1:]):
        total = (total + a) % n
        found += count[total]
        count[total] += 1
    print(found)


main()
