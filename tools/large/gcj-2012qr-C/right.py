import sys

def main():
    data = list(map(int, sys.stdin.buffer.read().split()))
    for tc in range(1, data[0] + 1):
        a, b = data[2 * tc - 1], data[2 * tc]
        top = 10 ** (len(str(a)) - 1)
        pairs = 0
        for n in range(a, b + 1):
            m = n // 10 + n % 10 * top
            while m != n:  # every turn of the digits, until n itself comes back
                if n < m <= b:
                    pairs += 1
                m = m // 10 + m % 10 * top
        print(f"Case #{tc}: {pairs}")

main()
