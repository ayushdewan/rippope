import sys

def main():
    data = sys.stdin.read().split()
    p = 1
    for tc in range(1, int(data[0]) + 1):
        R, C = int(data[p]), int(data[p + 1])
        g = data[p + 2:p + 2 + R]
        p += 2 + R
        dist = [[-1] * C for _ in range(R)]
        rings = [[(r, c) for r in range(R) for c in range(C) if g[r][c] == "1"]]  # squares by their distance to an office
        for r, c in rings[0]:
            dist[r][c] = 0
        while rings[-1]:
            ring = []
            d = len(rings)
            for r, c in rings[-1]:
                for u, v in ((r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)):
                    if 0 <= u < R and 0 <= v < C and dist[u][v] < 0:
                        dist[u][v] = d
                        ring.append((u, v))
            rings.append(ring)

        # bounds[K]: the smallest diamond around all squares farther than K
        far = len(rings) - 2
        bounds = [None] * far + [(-10 ** 9, 10 ** 9, -10 ** 9, 10 ** 9)]
        for K in range(far - 1, -1, -1):
            hs, ls, hd, ld = bounds[K + 1]
            for r, c in rings[K + 1]:
                hs = max(hs, r + c)
                ls = min(ls, r + c)
                hd = max(hd, r - c)
                ld = min(ld, r - c)
            bounds[K] = hs, ls, hd, ld

        def fits(K):  # is one square within K of them all?
            hs, ls, hd, ld = bounds[K]
            for r in range(R):
                for c in range(C):
                    if hs - K <= r + c <= ls + K and hd - K <= r - c <= ld + K:
                        return True
            return False

        lo, hi = 0, far
        while lo < hi:
            mid = (lo + hi) // 2
            if fits(mid):
                hi = mid
            else:
                lo = mid + 1
        print(f"Case #{tc}: {lo}")

main()
