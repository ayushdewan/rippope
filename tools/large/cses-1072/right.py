import sys

n = int(sys.stdin.buffer.read().split()[0])
print("\n".join([str(k * k * (k * k - 1) // 2 - 4 * (k - 1) * (k - 2)) for k in range(1, n + 1)]))
