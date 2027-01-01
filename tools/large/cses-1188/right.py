import sys
from heapq import heappush, heappop

def main():
    data = sys.stdin.buffer.read().split()
    s = bytearray(data[0])
    n = len(s)
    # A segment tree over the string would be slower: keep the cuts and a heap of run lengths.
    cut = bytearray(n + 1)
    cut[0] = cut[n] = 1
    for i in range(1, n):
        if s[i] != s[i - 1]:
            cut[i] = 1
    cnt = [0] * (n + 1)
    last = 0
    for i in range(1, n + 1):
        if cut[i]:
            cnt[i - last] += 1
            last = i
    heap = [-v for v in range(n, 0, -1) if cnt[v]]
    out = []
    find, rfind = cut.find, cut.rfind
    for x in map(int, data[2:]):
        for p in (x - 1, x):
            if 0 < p < n:
                left = rfind(1, 0, p)
                right = find(1, p + 1)
                a, b, c = p - left, right - p, right - left
                if cut[p]:
                    cut[p] = 0
                    cnt[a] -= 1
                    cnt[b] -= 1
                    if not cnt[c]:
                        heappush(heap, -c)
                    cnt[c] += 1
                else:
                    cut[p] = 1
                    cnt[c] -= 1
                    if not cnt[a]:
                        heappush(heap, -a)
                    cnt[a] += 1
                    if not cnt[b]:
                        heappush(heap, -b)
                    cnt[b] += 1
        while not cnt[-heap[0]]:
            heappop(heap)
        out.append(-heap[0])
    print(" ".join(map(str, out)))

main()
