import sys

def main():
    data = sys.stdin.buffer.read().split()
    n = int(data[0])
    values = list(map(int, data[1:n + 1]))
    bits = max(values).bit_length()
    size = 1 << bits
    sub = [0] * size
    for v in values:
        sub[v] += 1
    sup = sub[:]
    for b in range(bits):
        bit = 1 << b
        for low in range(0, size, 2 * bit):
            mid = low + bit
            high = mid + bit
            sub[mid:high] = [s + t for s, t in zip(sub[mid:high], sub[low:mid])]
            sup[low:mid] = [s + t for s, t in zip(sup[low:mid], sup[mid:high])]
    full = size - 1
    print("\n".join([f"{sub[v]} {sup[v]} {n - sub[full ^ v]}" for v in values]))

main()
