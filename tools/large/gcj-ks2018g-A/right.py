import sys

def main():
    data = list(map(int, sys.stdin.buffer.read().split()))
    p = 1
    for tc in range(1, data[0] + 1):
        n = data[p]
        a = sorted(data[p + 1:p + 1 + n])
        p += 1 + n
        z = a.count(0)
        a = a[z:]
        total = z * (z - 1) // 2 * (n - z) + z * (z - 1) * (z - 2) // 6  # two zeros and anything
        count = [0] * 200001  # the numbers right of j
        for j in range(len(a) - 1, -1, -1):
            y = a[j]
            for i in range(j):
                product = a[i] * y
                if product > 200000:
                    break
                total += count[product]
            count[y] += 1
        print(f"Case #{tc}: {total}")

main()
