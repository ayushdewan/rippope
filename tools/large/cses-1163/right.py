import sys

def main():
    data = list(map(int, sys.stdin.buffer.read().split()))
    x, n = data[0], data[1]
    lights = data[2:]
    spots = sorted(lights)
    spots = [0] + spots + [x]
    m = len(spots)
    at = dict(zip(spots, range(m)))
    prev = list(range(-1, m - 1))
    nxt = list(range(1, m + 1))
    best = max(spots[i] - spots[i - 1] for i in range(1, m))
    out = []
    for p in reversed(lights):
        out.append(best)
        i = at[p]
        l, r = prev[i], nxt[i]
        nxt[l] = r
        prev[r] = l
        if spots[r] - spots[l] > best:
            best = spots[r] - spots[l]
    out.reverse()
    print(" ".join(map(str, out)))

main()
