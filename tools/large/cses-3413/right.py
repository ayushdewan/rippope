import sys
def main():
    data = sys.stdin.buffer.read().split()
    n, k = int(data[0]), int(data[1])
    total = [0] * 91
    above = bytes(n)
    side = [0] * n
    for row in data[2:n + 2]:
        now = []
        add = now.append
        left = corner_side = 0
        before = corner = 0
        for ch, up, up_side in zip(row, above, side):
            if ch == up == before == corner:
                if up_side < left:
                    left = up_side
                if corner_side < left:
                    left = corner_side
                left += 1
            else:
                left = 1
            add(left)
            total[ch] += left
            before, corner, corner_side = ch, up, up_side
        above, side = row, now
    print("\n".join(map(str, total[65:65 + k])))
main()
