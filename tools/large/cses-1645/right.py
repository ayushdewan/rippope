import sys

def main():
    data = sys.stdin.buffer.read().split()
    values, places, out = [0], [0], []
    for i, x in enumerate(map(int, data[1:]), 1):
        while values[-1] >= x:
            values.pop()
            places.pop()
        out.append(places[-1])
        values.append(x)
        places.append(i)
    print(*out)

main()
