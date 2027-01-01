import sys

def main():
    data = iter(map(int, sys.stdin.buffer.read().split()))
    n = next(data)
    X = 100001
    none = -1 << 62
    A = [0] * (1 << 19)
    B = [0] * (1 << 19)
    has = bytearray(1 << 19)
    out = []
    for _ in range(n):
        if next(data) == 1:
            a = next(data)
            b = next(data)
            left = next(data)
            right = next(data)
            stack = [(1, 0, X - 1)]
            while stack:
                v, lo, hi = stack.pop()
                if left > lo or hi > right:
                    mid = (lo + hi) >> 1
                    if left <= mid:
                        stack.append((v + v, lo, mid))
                    if right > mid:
                        stack.append((v + v + 1, mid + 1, hi))
                    continue
                p, q = a, b
                while has[v]:
                    c = A[v]
                    d = B[v]
                    mid = (lo + hi) >> 1
                    if p * mid + q > c * mid + d:
                        A[v] = p
                        B[v] = q
                        p, q, c, d = c, d, p, q
                    if lo == hi:
                        break
                    if p * lo + q > c * lo + d:
                        v += v
                        hi = mid
                    elif p * hi + q > c * hi + d:
                        v += v + 1
                        lo = mid + 1
                    else:
                        break
                else:
                    A[v] = p
                    B[v] = q
                    has[v] = 1
        else:
            x = next(data)
            v, lo, hi = 1, 0, X - 1
            best = none
            while True:
                if has[v]:
                    y = A[v] * x + B[v]
                    if y > best:
                        best = y
                if lo == hi:
                    break
                mid = (lo + hi) >> 1
                if x <= mid:
                    v += v
                    hi = mid
                else:
                    v += v + 1
                    lo = mid + 1
            out.append("NO" if best == none else str(best))
    print("\n".join(out))

main()
