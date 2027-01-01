import sys

def main():
    data = sys.stdin.buffer.read().split()
    text = data[0]
    nxt, link, length, occ = [{}], [-1], [0], [0]
    last = 0
    for c in text:
        cur = len(nxt)
        nxt.append({})
        link.append(0)
        length.append(length[last] + 1)
        occ.append(1)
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
                occ.append(0)
                while p != -1 and nxt[p].get(c) == q:
                    nxt[p][c] = clone
                    p = link[p]
                link[q] = link[cur] = clone
        last = cur
    for v in sorted(range(1, len(nxt)), key=length.__getitem__, reverse=True):
        occ[link[v]] += occ[v]
    out = []
    for pattern in data[2:]:
        u = 0
        for c in pattern:
            u = nxt[u].get(c)
            if u is None:
                out.append(0)
                break
        else:
            out.append(occ[u])
    print("\n".join(map(str, out)))

main()
