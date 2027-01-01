import sys

def main():
    s = sys.stdin.buffer.read().split()[0].decode()
    t = "^#" + "#".join(s) + "#$"
    m = len(t)
    p = [0] * m
    center = right = 0
    for i in range(1, m - 1):
        k = 0
        if i < right:
            k = p[2 * center - i]
            if k > right - i:
                k = right - i
        while t[i + k + 1] == t[i - k - 1]:
            k += 1
        p[i] = k
        if i + k > right:
            center = i
            right = i + k
    best = max(p)
    start = (p.index(best) - best) // 2
    print(s[start:start + best])

main()
