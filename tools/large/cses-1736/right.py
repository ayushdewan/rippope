import sys


def main():
    data = iter(map(int, sys.stdin.buffer.read().split()))
    n, q = next(data), next(data)
    begin = [0] * (n + 1)
    for i in range(1, n + 1):
        begin[i] = begin[i - 1] + next(data)
    # Twice what was added to the first x positions is A x^2 + B x + C, each coefficient in a Fenwick tree.
    A = [0] * (n + 2)
    B = [0] * (n + 2)
    C = [0] * (n + 2)
    out = []
    for kind, a, b in zip(data, data, data):
        if kind == 1:
            u = 3 - 2 * a
            v = (a - 1) * (a - 2)
            i = a
            while i <= n:
                A[i] += 1
                B[i] += u
                C[i] += v
                i += i & -i
            length = b - a + 1
            w = length * (length + 1) - v
            u = -u
            i = b + 1
            while i <= n:
                A[i] -= 1
                B[i] += u
                C[i] += w
                i += i & -i
        else:
            total = begin[b] - begin[a - 1]
            x = y = z = 0
            i = b
            while i:
                x += A[i]
                y += B[i]
                z += C[i]
                i &= i - 1
            high = (x * b + y) * b + z
            x = y = z = 0
            i = a - 1
            while i:
                x += A[i]
                y += B[i]
                z += C[i]
                i &= i - 1
            low = (x * (a - 1) + y) * (a - 1) + z
            out.append(total + (high - low) // 2)
    print("\n".join(map(str, out)))


main()
