import sys

def main():
    data = sys.stdin.buffer.read().split()
    n, q = int(data[0]), int(data[1])
    x = [0]
    x.extend(map(int, data[2:n + 2]))
    tree = [0] * (n + 1)
    out = []
    at = n + 2
    for _ in range(q):
        if data[at] == b"1":
            a, b, u = int(data[at + 1]), int(data[at + 2]), int(data[at + 3])
            at += 4
            while a <= n:
                tree[a] += u
                a += a & -a
            b += 1
            while b <= n:
                tree[b] -= u
                b += b & -b
        else:
            k = int(data[at + 1])
            at += 2
            total = x[k]
            while k:
                total += tree[k]
                k &= k - 1
            out.append(str(total))
    print("\n".join(out))

main()
