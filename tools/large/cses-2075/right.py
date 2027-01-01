import sys


def main():
    data = list(map(int, sys.stdin.buffer.read().split()))
    n = data[0]
    # A splay tree over the positions, one node for a number; 0 is no node. `flip` waits to be passed down.
    left, right, parent = [0] * (n + 1), [0] * (n + 1), [0] * (n + 1)
    size, flip = [1] * (n + 1), [False] * (n + 1)
    size[0] = 0

    def build(lo, hi):
        if lo > hi:
            return 0
        mid = (lo + hi) >> 1
        u = data[mid]
        a, b = build(lo, mid - 1), build(mid + 1, hi)
        left[u], right[u] = a, b
        parent[a] = parent[b] = u
        size[u] = hi - lo + 1
        return u

    def down(u):
        flip[u] = False
        a, b = left[u], right[u]
        left[u], right[u] = b, a
        flip[a] = not flip[a]
        flip[b] = not flip[b]

    def rotate(x):
        p = parent[x]
        g = parent[p]
        if left[p] == x:
            b = right[x]
            left[p] = b
            right[x] = p
        else:
            b = left[x]
            right[p] = b
            left[x] = p
        parent[b] = p
        parent[p] = x
        parent[x] = g
        if g:
            if left[g] == p:
                left[g] = x
            else:
                right[g] = x
        s = size[p]
        size[p] = s - size[x] + size[b]
        size[x] = s

    def splay(x):
        while parent[x]:
            p = parent[x]
            g = parent[p]
            if g:
                rotate(p if (left[g] == p) == (left[p] == x) else x)
            rotate(x)

    build(1, n)
    parent[0] = 0
    ops = []
    for i in range(1, n + 1):
        path = [i]
        u = parent[i]
        while u:
            path.append(u)
            u = parent[u]
        for u in reversed(path):
            if flip[u]:
                down(u)
        splay(i)
        a, b = left[i], right[i]
        d = size[a] + 1
        if d > 1:
            ops.append("%d %d" % (i, i + d - 1))
        parent[a] = parent[b] = 0
        if a:
            # The piece in front is turned round; its last number is then its first one of before.
            u = a
            while True:
                if flip[u]:
                    down(u)
                if not left[u]:
                    break
                u = left[u]
            splay(u)
            flip[u] = not flip[u]
            down(u)
            right[u] = b
            parent[b] = u
            size[u] += size[b]

    print(len(ops))
    print("\n".join(ops))


main()
