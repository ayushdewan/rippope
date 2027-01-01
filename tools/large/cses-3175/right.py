import sys


def main():
    n = int(sys.stdin.buffer.read())
    if n == 2 or n == 3:
        print("NO SOLUTION")
        return
    answer = []
    base, rest = 0, n
    while rest > 8:
        answer += (base + 1, base + 3, base + 5, base + 2, base + 4)
        base += 5
        rest -= 5
    tail = {1: (1,), 4: (2, 4, 1, 3), 5: (1, 3, 5, 2, 4), 6: (1, 3, 5, 2, 4, 6), 7: (1, 3, 5, 2, 6, 4, 7), 8: (1, 3, 5, 2, 6, 8, 4, 7)}
    answer += [base + x for x in tail[rest]]
    print(" ".join(map(str, answer)))


main()
