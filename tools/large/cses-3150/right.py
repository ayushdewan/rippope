import sys


def main():
    data = sys.stdin.buffer.read().split()
    n = int(data[0])
    last = {}
    ans = 0
    for i, v in enumerate(data[1:], 1):
        ans += (i - last.get(v, 0)) * (n - i + 1)
        last[v] = i
    print(ans)


main()
