import sys

def main():
    data = list(map(int, sys.stdin.buffer.read().split()))
    p = 1
    for tc in range(1, data[0] + 1):
        b, n = data[p], data[p + 1]
        m = data[p + 2:p + 2 + b]
        p += 2 + b

        def begun(time):  # haircuts begun up to then
            return sum(time // x + 1 for x in m) if time >= 0 else 0

        lo, hi = 0, n * max(m)
        while lo < hi:
            mid = (lo + hi) // 2
            if begun(mid) >= n:
                hi = mid
            else:
                lo = mid + 1
        left = n - begun(lo - 1)
        free = [i for i in range(b) if lo % m[i] == 0]
        print(f"Case #{tc}: {free[left - 1] + 1}")

main()
