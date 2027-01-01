import sys
def main():
    data = sys.stdin.buffer.read().split()
    total = 0
    for part in (data[1::2], data[2::2]):
        a = sorted(map(int, part))
        n = len(a)
        total += sum(v * k for v, k in zip(a, range(1 - n, n, 2)))
    print(total)
main()
