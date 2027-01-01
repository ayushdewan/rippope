import sys

def main():
    data = sys.stdin.buffer.read().split()
    last = {}
    get = last.get
    total = start = 0
    for r, x in enumerate(data[1:]):
        p = get(x, -1)
        if p >= start:
            start = p + 1
        last[x] = r
        total += r - start + 1
    print(total)

main()
