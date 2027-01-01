import sys

print(len(set(sys.stdin.buffer.read().split()[1:])))
