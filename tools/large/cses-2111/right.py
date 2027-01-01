import sys

def main():
    data = sys.stdin.buffer.read().split()
    k, n, m = map(int, data[:3])

    counts = []
    for weights in (data[3:3 + n], data[3 + n:3 + n + m]):
        count = [0] * (k + 1)
        for w in map(int, weights):
            count[w] += 1
        counts.append(count)
    # each count gets `width` bytes of one long number, so one multiplication does the whole convolution
    width = (min(n * max(counts[1]), m * max(counts[0])).bit_length() + 7) // 8
    x, y = (int.from_bytes(b"".join(c.to_bytes(width, "little") for c in count), "little") for count in counts)
    raw = (x * y).to_bytes(2 * width * (k + 1), "little")
    print(" ".join(str(int.from_bytes(raw[width * w:width * w + width], "little")) for w in range(2, 2 * k + 1)))

main()
