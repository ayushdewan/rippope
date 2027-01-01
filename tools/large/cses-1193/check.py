import sys

def fail():
    sys.exit(1)

def main():
    try:
        in_lines = open(sys.argv[1]).read().splitlines()
        exp_tokens = open(sys.argv[2]).read().split()
        act_tokens = open(sys.argv[3]).read().split()
    except Exception:
        fail()

    if not exp_tokens or not act_tokens:
        fail()

    header = in_lines[0].split()
    n, m = int(header[0]), int(header[1])
    grid = in_lines[1:1 + n]
    ar = ac = br = bc = -1
    for r in range(n):
        for c in range(m):
            if grid[r][c] == 'A':
                ar, ac = r, c
            elif grid[r][c] == 'B':
                br, bc = r, c

    if exp_tokens[0] == "NO":
        if act_tokens == ["NO"]:
            sys.exit(0)
        fail()

    if exp_tokens[0] != "YES" or len(exp_tokens) < 2:
        fail()

    best_len = int(exp_tokens[1])
    if len(act_tokens) != 3:
        fail()
    if act_tokens[0] != "YES":
        fail()
    if not act_tokens[1].isdigit():
        fail()
    reported_len = int(act_tokens[1])
    if reported_len != best_len:
        fail()
    path = act_tokens[2]
    if len(path) != best_len:
        fail()

    moves = {'L': (0, -1), 'R': (0, 1), 'U': (-1, 0), 'D': (1, 0)}
    r, c = ar, ac
    for ch in path:
        if ch not in moves:
            fail()
        dr, dc = moves[ch]
        r += dr
        c += dc
        if not (0 <= r < n and 0 <= c < m):
            fail()
        if grid[r][c] == '#':
            fail()

    if (r, c) != (br, bc):
        fail()
    sys.exit(0)

if __name__ == "__main__":
    main()
