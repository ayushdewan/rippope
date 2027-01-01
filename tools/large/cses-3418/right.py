import sys
def main():
    data = sys.stdin.buffer.read().split()
    n, k = int(data[0]), int(data[1])
    rows = data[2:n + 2]
    res = []
    for t in range(k):
        ch = 65 + t
        table = bytes(49 if x == ch else 48 for x in range(256))
        masks = [int(r.translate(table), 2) for r in rows]
        total = 0
        for a in range(n):
            top = masks[a]
            if not top:
                continue
            sides = top
            for b in range(a, n):
                low = masks[b]
                sides &= low
                if not sides:
                    break
                both = top & low
                left = sides
                while left:
                    # the run of `both` that starts at the lowest side still left
                    run = both & ~(both + (left & -left))
                    c = bin(left & run).count("1")
                    total += c * (c + 1) // 2
                    left &= ~run
        res.append(total)
    print("\n".join(map(str, res)))
main()
