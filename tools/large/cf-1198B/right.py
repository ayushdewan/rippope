import sys

def main():
    data = list(map(int, sys.stdin.buffer.read().split()))
    n = data[0]
    a = data[1:n + 1]
    when = [0] * n
    q = data[n + 1]
    pay = [0] * (q + 1)
    at = n + 2
    for i in range(q):
        if data[at] == 1:
            p = data[at + 1] - 1
            a[p] = data[at + 2]
            when[p] = i
            at += 3
        else:
            pay[i] = data[at + 1]
            at += 2
    for i in range(q - 1, -1, -1):
        if pay[i + 1] > pay[i]:
            pay[i] = pay[i + 1]
    print(*[max(x, pay[w]) for x, w in zip(a, when)])

main()
