import sys

def main():
    data = sys.stdin.buffer.read().split()
    x = int(data[1])
    a = list(map(int, data[2:]))
    total = count = left = 0
    for v in a:
        total += v
        while total > x:
            total -= a[left]
            left += 1
        if total == x:
            count += 1
    print(count)

main()
