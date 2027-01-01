import sys

def main():
    data = iter(map(int, sys.stdin.buffer.read().split()))
    n, q = next(data), next(data)
    size = 1
    while size < n:
        size *= 2
    total = [0] * (2 * size)
    best = [0] * (2 * size)
    for i in range(size, size + n):
        x = next(data)
        total[i] = x
        best[i] = x if x > 0 else 0
    for i in range(size - 1, 0, -1):
        left = total[2 * i]
        total[i] = left + total[2 * i + 1]
        best[i] = max(best[2 * i], left + best[2 * i + 1])
    out = []
    for kind, a, b in zip(data, data, data):
        if kind == 1:
            i = size + a - 1
            total[i] = b
            best[i] = b if b > 0 else 0
            i >>= 1
            while i:
                j = i + i
                left = total[j]
                total[i] = left + total[j + 1]
                x = left + best[j + 1]
                y = best[j]
                best[i] = x if x > y else y
                i >>= 1
        else:
            l = size + a - 1
            r = size + b
            ls = lb = rs = rb = 0
            while l < r:
                if l & 1:
                    x = ls + best[l]
                    if x > lb:
                        lb = x
                    ls += total[l]
                    l += 1
                if r & 1:
                    r -= 1
                    x = total[r] + rb
                    y = best[r]
                    rb = x if x > y else y
                    rs += total[r]
                l >>= 1
                r >>= 1
            x = ls + rb
            out.append(x if x > lb else lb)
    print("\n".join(map(str, out)))

main()
