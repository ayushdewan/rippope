import sys

def main():
    n = int(sys.stdin.buffer.read())
    total = n * (n + 1) // 2
    if total % 2:
        print("NO")
        return
    target = total // 2
    a, b = [], []
    for i in range(n, 0, -1):
        if i <= target:
            a.append(i)
            target -= i
        else:
            b.append(i)
    print("YES")
    for part in (a, b):
        print(len(part))
        print(" ".join(map(str, part)))

main()
