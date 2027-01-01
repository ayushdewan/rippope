import sys

s = sys.stdin.buffer.read().split()[0]
best = cur = 0
last = None
for c in s:
    if c == last:
        cur += 1
    else:
        cur, last = 1, c
    if cur > best:
        best = cur
print(best)
