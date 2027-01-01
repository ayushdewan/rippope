import sys

# A 5 by 9 rectangle, which no blocks of 2 by 3 can fill.
CORNER = [
    [0, 0, 1, 1, 2, 2, 3, 3, 4],
    [0, 5, 1, 6, 2, 7, 3, 4, 4],
    [5, 5, 8, 6, 6, 7, 7, 9, 9],
    [10, 8, 8, 11, 12, 12, 13, 9, 14],
    [10, 10, 11, 11, 12, 13, 13, 14, 14],
]


def tile(rows, cols):
    grid = [[0] * cols for _ in range(rows)]
    pieces = 0

    def blocks(top, left, height, width, tall):
        nonlocal pieces
        h, w = (3, 2) if tall else (2, 3)
        for r in range(top, top + height, h):
            for c in range(left, left + width, w):
                a, b = pieces, pieces + 1
                pieces += 2
                if tall:
                    grid[r][c] = grid[r][c + 1] = grid[r + 1][c] = a
                    grid[r + 1][c + 1] = grid[r + 2][c] = grid[r + 2][c + 1] = b
                else:
                    grid[r][c] = grid[r][c + 1] = grid[r + 1][c] = a
                    grid[r][c + 2] = grid[r + 1][c + 1] = grid[r + 1][c + 2] = b

    if rows % 2 == 0:
        blocks(0, 0, rows, cols, False)
    elif cols % 2 == 0:
        blocks(0, 0, 3, cols, True)
        blocks(3, 0, rows - 3, cols, False)
    else:
        for r in range(5):
            grid[r][:9] = CORNER[r]
        pieces = 15
        if cols > 9:
            blocks(0, 9, 3, cols - 9, True)
            blocks(3, 9, 2, cols - 9, False)
        if rows > 5:
            blocks(5, 0, rows - 5, cols, False)
    return grid, pieces


def letters(grid, pieces):
    near = [[] for _ in range(pieces)]
    for row in grid:
        for u, v in zip(row, row[1:]):
            if u != v:
                near[u].append(v)
                near[v].append(u)
    for upper, lower in zip(grid, grid[1:]):
        for u, v in zip(upper, lower):
            if u != v:
                near[u].append(v)
                near[v].append(u)
    letter = [""] * pieces
    for u in range(pieces):
        used = {letter[v] for v in near[u]}
        for c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
            if c not in used:
                letter[u] = c
                break
    return ["".join(map(letter.__getitem__, row)) for row in grid]


def main():
    data = list(map(int, sys.stdin.buffer.read().split()))
    out = []
    for n, m in zip(data[1::2], data[2::2]):
        if n * m % 3 or n == 1 or m == 1 or (n == 3 and m % 2) or (m == 3 and n % 2):
            out.append("NO")
            continue
        turned = m % 3 != 0
        rows, cols = (m, n) if turned else (n, m)
        grid, pieces = tile(rows, cols)
        if turned:
            grid = list(map(list, zip(*grid)))
        out.append("YES")
        out += letters(grid, pieces)
    print("\n".join(out))


main()
