import sys

def main():
    s = sys.stdin.buffer.read().split()[0]
    nxt, link, length = [{}], [-1], [0]
    last = 0
    for c in s:
        cur = len(nxt)
        nxt.append({})
        link.append(0)
        length.append(length[last] + 1)
        p = last
        while p != -1 and c not in nxt[p]:
            nxt[p][c] = cur
            p = link[p]
        if p != -1:
            q = nxt[p][c]
            if length[p] + 1 == length[q]:
                link[cur] = q
            else:
                clone = len(nxt)
                nxt.append(nxt[q].copy())
                link.append(link[q])
                length.append(length[p] + 1)
                while p != -1 and nxt[p].get(c) == q:
                    nxt[p][c] = clone
                    p = link[p]
                link[q] = link[cur] = clone
        last = cur
    n = len(s)
    diff = [0] * (n + 2)
    for v in range(1, len(nxt)):
        diff[length[link[v]] + 1] += 1
        diff[length[v] + 1] -= 1
    out, count = [], 0
    for d in diff[1:n + 1]:
        count += d
        out.append(count)
    print(" ".join(map(str, out)))

main()
