import sys

def main():
    data = sys.stdin.buffer.read().split()
    n, q = int(data[0]), int(data[1])
    size = 1
    while size < n:
        size *= 2
    total = [0] * (2 * size)
    for i, x in enumerate(map(int, data[2:n + 2])):
        total[size + i] = x
    pre = [x if x > 0 else 0 for x in total]
    suf = pre[:]
    best = pre[:]
    for i in range(size - 1, 0, -1):
        a = 2 * i
        b = a + 1
        s, t = total[a], total[b]
        total[i] = s + t
        x, y = pre[a], s + pre[b]
        pre[i] = x if x > y else y
        x, y = suf[b], t + suf[a]
        suf[i] = x if x > y else y
        x, y = best[a], best[b]
        if y > x:
            x = y
        y = suf[a] + pre[b]
        best[i] = x if x > y else y
    out = []
    for at in range(n + 2, n + 2 + 2 * q, 2):
        l = int(data[at]) - 1 + size
        r = int(data[at + 1]) + size
        # left side: its best and its best ending; right side: its best and its best beginning
        lb = ls = rb = rp = rs = 0
        while l < r:
            if l & 1:
                v = ls + pre[l]
                if v > lb:
                    lb = v
                if best[l] > lb:
                    lb = best[l]
                v = ls + total[l]
                ls = suf[l] if suf[l] > v else v
                l += 1
            if r & 1:
                r -= 1
                v = suf[r] + rp
                if v > rb:
                    rb = v
                if best[r] > rb:
                    rb = best[r]
                v = total[r] + rp
                rp = pre[r] if pre[r] > v else v
            l >>= 1
            r >>= 1
        v = ls + rp
        if lb > v:
            v = lb
        out.append(rb if rb > v else v)
    print("\n".join(map(str, out)))

main()
