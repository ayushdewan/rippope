import sys

def main():
    data = list(map(int, sys.stdin.buffer.read().split()))
    p = 1
    for tc in range(1, data[0] + 1):
        n = data[p]
        v = data[p + 1:p + 1 + n]
        p += 1 + n
        v[::2] = sorted(v[::2])
        v[1::2] = sorted(v[1::2])
        bad = next((i for i in range(n - 1) if v[i] > v[i + 1]), "OK")
        print(f"Case #{tc}: {bad}")

main()
