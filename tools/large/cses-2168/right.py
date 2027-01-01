import sys

def main():
    data = sys.stdin.buffer.read().split()
    n = int(data[0])
    xs = list(map(int, data[1::2]))
    ys = list(map(int, data[2::2]))
    # left end rising, then right end falling, as one number
    keys = [x * 2000000000 - y for x, y in zip(xs, ys)]
    order = sorted(range(n), key=keys.__getitem__)
    contains = ["0"] * n
    contained = ["0"] * n
    top = 0
    for i in order:
        y = ys[i]
        if y <= top:
            contained[i] = "1"
        else:
            top = y
    low = 2000000000
    for i in reversed(order):
        y = ys[i]
        if y >= low:
            contains[i] = "1"
        else:
            low = y
    print(" ".join(contains))
    print(" ".join(contained))

main()
