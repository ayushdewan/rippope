import sys

def main():
    s = sys.stdin.buffer.read().split()[0]
    n = len(s)
    z = [0] * n
    l = r = 0
    for i in range(1, n):
        x = 0
        if i < r:
            x = z[i - l]
            if x > r - i:
                x = r - i
        if i + x >= r:
            while i + x < n and s[x] == s[i + x]:
                x += 1
            l, r = i, i + x
        z[i] = x
    pi = [0] * n
    j = 0
    for i in range(1, n):
        c = s[i]
        while j and c != s[j]:
            j = pi[j - 1]
        if c == s[j]:
            j += 1
        pi[i] = j
    print(" ".join(map(str, z)))
    print(" ".join(map(str, pi)))

main()
