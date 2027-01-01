import sys

def main():
    data = sys.stdin.buffer.read().split()
    best = -10**18
    current = 0
    for x in map(int, data[1:]):
        current = current + x if current > 0 else x
        if current > best:
            best = current
    print(best)

main()
