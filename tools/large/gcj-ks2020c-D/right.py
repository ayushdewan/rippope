import sys

def main():
    data = sys.stdin.buffer.read().split()
    p = 1
    for tc in range(1, int(data[0]) + 1):
        n, q = int(data[p]), int(data[p + 1])
        a = [0] + list(map(int, data[p + 2:p + 2 + n]))
        p += 2 + n
        one = [0] * (n + 1)  # Fenwick trees of +-a and of +-a * i
        many = [0] * (n + 1)
        for i in range(1, n + 1):
            s = a[i] if i % 2 else -a[i]
            one[i] += s
            many[i] += s * i
            j = i + (i & -i)
            if j <= n:
                one[j] += one[i]
                many[j] += many[i]
        total = 0
        for _ in range(q):
            x, y = int(data[p + 1]), int(data[p + 2])
            if data[p] == b"U":
                s = y - a[x] if x % 2 else a[x] - y
                a[x] = y
                i, t = x, s * x
                while i <= n:
                    one[i] += s
                    many[i] += t
                    i += i & -i
            else:
                s = t = 0
                i = y
                while i:
                    s += one[i]
                    t += many[i]
                    i &= i - 1
                i = x - 1
                while i:
                    s -= one[i]
                    t -= many[i]
                    i &= i - 1
                t -= (x - 1) * s
                total += t if x % 2 else -t
            p += 3
        print(f"Case #{tc}: {total}")

main()
