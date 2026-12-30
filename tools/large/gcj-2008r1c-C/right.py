import sys

def main():
    data = list(map(int, sys.stdin.buffer.read().split()))
    MOD = 1000000007
    p = 1
    for tc in range(1, data[0] + 1):
        n, m, X, Y, Z = data[p:p + 5]
        A = data[p + 5:p + 5 + m]
        p += 5 + m
        signs = []
        for i in range(n):
            a = A[i % m]
            signs.append(a)
            A[i % m] = (X * a + Y * (i + 1)) % Z
        rank = {v: i for i, v in enumerate(sorted(set(signs)))}
        k = len(rank)
        tree = [0] * (k + 1)  # Fenwick tree: increasing subsequences by their last value
        total = 0
        for a in signs:
            r = rank[a]
            i, c = r, 1
            while i:
                c += tree[i]
                i &= i - 1
            c %= MOD
            total += c
            i = r + 1
            while i <= k:
                tree[i] += c
                i += i & -i
        print(f"Case #{tc}: {total % MOD}")

main()
