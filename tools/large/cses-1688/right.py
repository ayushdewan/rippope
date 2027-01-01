import sys

def main():
    data = sys.stdin.buffer.read().split()
    n, q = int(data[0]), int(data[1])
    par = [0, 0]
    par += map(int, data[2:n + 1])
    # heavy paths: bosses always have smaller numbers
    size = [1] * (n + 1)
    heavy = [0] * (n + 1)
    for i in range(n, 1, -1):
        p = par[i]
        size[p] += size[i]
        h = heavy[p]
        if not h or size[i] > size[h]:
            heavy[p] = i
    head = [1] * (n + 1)
    depth = [0] * (n + 1)
    for i in range(2, n + 1):
        p = par[i]
        depth[i] = depth[p] + 1
        head[i] = head[p] if heavy[p] == i else i
    out = []
    for a, b in zip(map(int, data[n + 1::2]), map(int, data[n + 2::2])):
        x, y = head[a], head[b]
        while x != y:
            if depth[x] > depth[y]:
                a = par[x]
                x = head[a]
            else:
                b = par[y]
                y = head[b]
        out.append(a if depth[a] < depth[b] else b)
    print("\n".join(map(str, out)))

main()
