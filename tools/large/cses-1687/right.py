import sys

def main():
    data = sys.stdin.buffer.read().split()
    n, q = int(data[0]), int(data[1])
    up = [0, 0]
    up += map(int, data[2:n + 1])
    xs = list(map(int, data[n + 1::2]))
    ks = list(map(int, data[n + 2::2]))
    for j in range(n.bit_length()):
        xs = [up[x] if k >> j & 1 else x for x, k in zip(xs, ks)]
        up = [up[u] for u in up]
    print("\n".join([str(x) if x else "-1" for x in xs]))

main()
