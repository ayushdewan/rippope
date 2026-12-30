import sys

def main():
    words = sys.stdin.buffer.read().split()[1:]
    res = bytearray(words[0])
    for w in words[1:]:
        m = len(w)
        fail = [0] * m
        k = 0
        for i in range(1, m):
            c = w[i]
            while k and c != w[k]:
                k = fail[k - 1]
            if c == w[k]:
                k += 1
            fail[i] = k
        k = 0
        for c in res[-m:]:
            while k and (k == m or c != w[k]):
                k = fail[k - 1]
            if c == w[k]:
                k += 1
        res += w[k:]
    print(res.decode())

main()
