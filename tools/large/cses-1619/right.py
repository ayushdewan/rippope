import sys

def main():
    data = sys.stdin.buffer.read().split()
    arrive = sorted(map(int, data[1::2]))
    leave = sorted(map(int, data[2::2]))
    best = gone = 0
    for inside, a in enumerate(arrive, 1):
        while leave[gone] < a:
            gone += 1
        if inside - gone > best:
            best = inside - gone
    print(best)

main()
