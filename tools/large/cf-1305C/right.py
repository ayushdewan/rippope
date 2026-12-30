import sys

def main():
    data = list(map(int, sys.stdin.buffer.read().split()))
    n, m = data[0], data[1]
    a = data[2:]
    if n > m:
        print(0)
        return
    res = 1 % m
    for i in range(n):
        x = a[i]
        for j in range(i):
            res = res * abs(x - a[j]) % m
    print(res)

main()
