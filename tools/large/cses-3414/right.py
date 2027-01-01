import sys
def main():
    data = sys.stdin.buffer.read().split()
    n, k = int(data[0]), int(data[1])
    total = [0] * 91
    h = [0] * n
    prv = bytes(n)
    for row in data[2:n + 2]:
        h = [x + 1 if a == b else 1 for x, a, b in zip(h, row, prv)]
        stack = []
        last = None
        j = 0
        for ch, x in zip(row, h):
            if ch != last:
                stack = []
                start = j
                last = ch
            while stack and stack[-1][0] >= x:
                stack.pop()
            if stack:
                y, i, s = stack[-1]
                s += x * (j - i)
            else:
                s = x * (j - start + 1)
            stack.append((x, j, s))
            total[ch] += s
            j += 1
        prv = row
    print("\n".join(map(str, total[65:65 + k])))
main()
