import sys

def main():
    data = sys.stdin.read().split()
    for tc in range(1, int(data[0]) + 1):
        name, n = data[2 * tc - 1], int(data[2 * tc])
        total = run = starts = 0
        for i, c in enumerate(name):
            if c in "aeiou":
                run = 0
            else:
                run += 1
                if run >= n:
                    starts = i - n + 2
            total += starts
        print(f"Case #{tc}: {total}")

main()
