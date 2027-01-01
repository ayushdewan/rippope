import sys


def main():
    data = sys.stdin.buffer.read().split()
    x = int(data[1])
    seen = {0: 1}
    get = seen.get
    total = found = 0
    for a in map(int, data[2:]):
        total += a
        found += get(total - x, 0)
        seen[total] = get(total, 0) + 1
    print(found)


main()
