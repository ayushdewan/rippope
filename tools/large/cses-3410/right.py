import sys
def main():
    data = sys.stdin.buffer.read().split()
    big = 1 << 62
    a, b, c, d = big, -big, big, -big
    out = []
    for x, y in zip(map(int, data[1::2]), map(int, data[2::2])):
        s, t = x + y, x - y
        if s < a: a = s
        if s > b: b = s
        if t < c: c = t
        if t > d: d = t
        out.append(b - a if b - a > d - c else d - c)
    print("\n".join(map(str, out)))
main()
