import sys

def main():
    data = list(map(int, sys.stdin.buffer.read().split()))
    n = data[0]
    size = 1
    while size < n:
        size *= 2
    low = [10**10] * (2 * size)
    low[size:size + n] = data[2:n + 2]
    for i in range(size - 1, 0, -1):
        low[i] = min(low[2 * i], low[2 * i + 1])
    out = []
    rest = iter(data[n + 2:])
    for kind, a, b in zip(rest, rest, rest):
        if kind == 1:
            i = size + a - 1
            low[i] = b
            while i > 1:
                other = low[i ^ 1]
                if other < b:
                    b = other
                i >>= 1
                low[i] = b
        else:
            l, r = size + a - 1, size + b
            best = 10**10
            while l < r:
                if l & 1:
                    if low[l] < best:
                        best = low[l]
                    l += 1
                if r & 1:
                    r -= 1
                    if low[r] < best:
                        best = low[r]
                l >>= 1
                r >>= 1
            out.append(best)
    print("\n".join(map(str, out)))

main()
