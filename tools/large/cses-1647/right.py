import sys

def main():
    data = sys.stdin.buffer.read().split()
    n = int(data[0])
    rows = [list(map(int, data[2:n + 2]))]
    half = 1
    while 2 * half <= n:
        row = rows[-1]
        rows.append([x if x < y else y for x, y in zip(row, row[half:])])
        half *= 2
    out = []
    rest = iter(data[n + 2:])
    for a, b in zip(rest, rest):
        a, b = int(a) - 1, int(b)
        k = (b - a).bit_length() - 1
        row = rows[k]
        x, y = row[a], row[b - (1 << k)]
        out.append(x if x < y else y)
    print("\n".join(map(str, out)))

main()
