import sys

def main():
    data = list(map(int, sys.stdin.buffer.read().split()))
    n = data[0]
    s = data[1:n + 1]
    c = data[n + 1:]
    INF = 10 ** 9
    best = INF
    for j in range(n):
        x = s[j]
        left = right = INF
        for i in range(j):
            if s[i] < x and c[i] < left:
                left = c[i]
        for k in range(j + 1, n):
            if s[k] > x and c[k] < right:
                right = c[k]
        if left < INF and right < INF:
            best = min(best, left + c[j] + right)
    print(-1 if best == INF else best)

main()
