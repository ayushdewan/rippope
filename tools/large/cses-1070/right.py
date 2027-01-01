import sys

def main():
    n = int(sys.stdin.buffer.read())
    if n == 2 or n == 3:
        print("NO SOLUTION")
        return
    print(" ".join(map(str, list(range(2, n + 1, 2)) + list(range(1, n + 1, 2)))))

main()
