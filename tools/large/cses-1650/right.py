import sys

def main():
    data = sys.stdin.buffer.read().split()
    n = int(data[0])
    pref = [0] * (n + 1)
    s = 0
    for i, x in enumerate(data[2:n + 2], 1):
        s ^= int(x)
        pref[i] = s
    it = iter(map(int, data[n + 2:]))
    print("\n".join([str(pref[b] ^ pref[a - 1]) for a, b in zip(it, it)]))

main()
