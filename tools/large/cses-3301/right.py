import sys

def main():
    data = sys.stdin.buffer.read().split()
    n = int(data[0])
    # blocks ending here, each with a higher average than the one before it cannot be merged away
    sums = []
    lens = []
    out = []
    for x in data[1:n + 1]:
        s = int(x)
        k = 1
        while sums and sums[-1] * k >= s * lens[-1]:
            s += sums.pop()
            k += lens.pop()
        sums.append(s)
        lens.append(k)
        out.append(k)
    print(" ".join(map(str, out)))

main()
