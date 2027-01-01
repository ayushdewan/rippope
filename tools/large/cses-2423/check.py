import sys

def fail():
    sys.exit(1)

def main():
    try:
        in_tok = open(sys.argv[1]).read().split()
        exp_tok = open(sys.argv[2]).read().split()
        act_tok = open(sys.argv[3]).read().split()
    except Exception:
        fail()
    if not in_tok or not exp_tok or not act_tok:
        fail()

    t = int(in_tok[0])
    eidx = 0
    aidx = 0
    for tc in range(t):
        n = int(in_tok[1 + 2 * tc])
        m = int(in_tok[2 + 2 * tc])
        if eidx >= len(exp_tok) or aidx >= len(act_tok):
            fail()
        want = exp_tok[eidx]
        got = act_tok[aidx]
        eidx += 1
        aidx += 1
        if want == "NO":
            if got != "NO":
                fail()
            continue
        if want != "YES" or got != "YES":
            fail()
        eidx += n
        if aidx + n > len(act_tok):
            fail()
        grid = act_tok[aidx:aidx + n]
        aidx += n
        for row in grid:
            if len(row) != m:
                fail()
            for ch in row:
                if not ('A' <= ch <= 'Z'):
                    fail()
        vis = [[False] * m for _ in range(n)]
        for r in range(n):
            for c in range(m):
                if vis[r][c]:
                    continue
                ch = grid[r][c]
                stack = [(r, c)]
                vis[r][c] = True
                cells = []
                while stack:
                    cr, cc = stack.pop()
                    cells.append((cr, cc))
                    for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                        nr, nc = cr + dr, cc + dc
                        if 0 <= nr < n and 0 <= nc < m and not vis[nr][nc] and grid[nr][nc] == ch:
                            vis[nr][nc] = True
                            stack.append((nr, nc))
                if len(cells) != 3:
                    fail()
                rs = [p[0] for p in cells]
                cs = [p[1] for p in cells]
                if max(rs) - min(rs) != 1 or max(cs) - min(cs) != 1:
                    fail()

    if aidx != len(act_tok):
        fail()
    sys.exit(0)

if __name__ == "__main__":
    main()
