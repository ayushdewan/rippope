import sys

def main():
    data = iter(map(int, sys.stdin.buffer.read().split()))
    n = next(data)
    top = 100000
    A = [0] * (1 << 19)
    B = [0] * (1 << 19)
    has = bytearray(1 << 19)
    out = []
    for _ in range(n):
        if next(data) == 1:
            a = next(data)
            b = next(data)
            v, l, r = 1, 0, top
            while has[v]:
                c = A[v]
                d = B[v]
                m = (l + r) >> 1
                if a * m + b > c * m + d:
                    A[v] = a
                    B[v] = b
                    a, b, c, d = c, d, a, b
                if l == r:
                    break
                if a * l + b > c * l + d:
                    v += v
                    r = m
                elif a * r + b > c * r + d:
                    v += v + 1
                    l = m + 1
                else:
                    break
            else:
                A[v] = a
                B[v] = b
                has[v] = 1
        else:
            x = next(data)
            v, l, r = 1, 0, top
            best = -1 << 62
            while has[v]:
                y = A[v] * x + B[v]
                if y > best:
                    best = y
                if l == r:
                    break
                m = (l + r) >> 1
                if x <= m:
                    v += v
                    r = m
                else:
                    v += v + 1
                    l = m + 1
            out.append(best)
    print("\n".join(map(str, out)))

main()
