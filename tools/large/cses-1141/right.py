import sys

def main():
    data = sys.stdin.buffer.read().split()
    last = {}
    left = best = 0
    for i, x in enumerate(data[1:]):
        if x in last and last[x] >= left:
            left = last[x] + 1
        last[x] = i
        if i - left >= best:
            best = i - left + 1
    print(best)

main()
