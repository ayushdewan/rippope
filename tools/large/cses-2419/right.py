import sys


def main():
    data = sys.stdin.buffer.read().split()
    n = int(data[0])
    m = n - 1
    total = 0
    for i, x in enumerate(data[1:]):
        if i & m == i:
            total ^= int(x)
    print(total)


main()
