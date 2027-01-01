import sys

MOD = 10**9 + 7


def main():
    s = sys.stdin.buffer.read().split()[0]
    n = len(s)
    fact = [1] * (n + 1)
    f = 1
    for i in range(2, n + 1):
        f = f * i % MOD
        fact[i] = f
    bottom = 1
    for c in b"abcdefghijklmnopqrstuvwxyz":
        bottom = bottom * fact[s.count(c)] % MOD
    print(f * pow(bottom, -1, MOD) % MOD)


main()
