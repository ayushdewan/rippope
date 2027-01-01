import sys


def main():
    s, p = sys.stdin.buffer.read().split()
    m = len(p)
    pi = [0] * m
    j = 0
    for i in range(1, m):
        c = p[i]
        while j and c != p[j]:
            j = pi[j - 1]
        if c == p[j]:
            j += 1
        pi[i] = j
    found = j = 0
    for c in s:
        while j and c != p[j]:
            j = pi[j - 1]
        if c == p[j]:
            j += 1
            if j == m:
                found += 1
                j = pi[j - 1]
    print(found)


main()
