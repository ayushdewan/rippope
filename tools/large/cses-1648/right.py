import sys

def main():
    data = list(map(int, sys.stdin.buffer.read().split()))
    n = data[0]
    value = [0] + data[2:n + 2]
    tree = value[:]
    for i in range(1, n + 1):
        j = i + (i & -i)
        if j <= n:
            tree[j] += tree[i]
    out = []
    rest = iter(data[n + 2:])
    for kind, a, b in zip(rest, rest, rest):
        if kind == 1:
            change = b - value[a]
            value[a] = b
            while a <= n:
                tree[a] += change
                a += a & -a
        else:
            total = 0
            while b:
                total += tree[b]
                b &= b - 1
            a -= 1
            while a:
                total -= tree[a]
                a &= a - 1
            out.append(total)
    print("\n".join(map(str, out)))

main()
