import sys


def main():
    data = sys.stdin.buffer.read().split()
    n, k = int(data[0]), int(data[1])
    words = [int(s, 2) for s in data[2:n + 2]]
    ones = int.from_bytes(b"\x01" * n, "little")
    high = ones * 128
    # far[j][v] holds n bytes: in how many places piece j of each string differs from v.
    far = []
    pieces = []
    for low in range(0, k, 8):
        size = 1 << min(8, k - low)
        piece = bytes([(w >> low) & (size - 1) for w in words])
        pieces.append(piece)
        table = []
        for v in range(size):
            counts = bytes([bin(u ^ v).count("1") for u in range(size)]).ljust(256, b"\0")
            table.append(int.from_bytes(piece.translate(counts), "little"))
        far.append(table)
    while len(far) < 4:
        far.append([0])
        pieces.append(bytes(n))
    a, b, c, d = far
    best = k
    add = ones * (128 - best)
    want = high
    for i, (p, q, r, s) in enumerate(zip(*pieces)):
        distances = a[p] + b[q] + c[r] + d[s]
        # A byte keeps its top bit unless its distance is below the best one. Only the strings after i count.
        later = want >> (8 * (i + 1)) << (8 * (i + 1))
        while (distances + add) & later != later:
            found = min(distances.to_bytes(n, "little")[i + 1:])
            best = found
            add = ones * (128 - best)
        if best == 0:
            break
    print(best)


main()
