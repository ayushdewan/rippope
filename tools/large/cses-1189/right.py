import sys

def main():
    data = list(map(int, sys.stdin.buffer.read().split()))
    n = data[0]
    pref, p = 0, []
    for x, y in zip(data[1:n + 1], data[n + 1:]):
        pref += x - y
        p.append(pref)
    p.sort()
    mid = p[n // 2]
    print(sum([abs(v - mid) for v in p]))

main()
