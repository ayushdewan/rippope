import sys


def main():
    s = sys.stdin.buffer.read().split()[0]
    n = len(s)
    length = [0, -1]
    link = [1, 1]
    next_ = {}
    last = 0
    out = []
    for i in range(n):
        c = s[i]
        cur = last
        while i - 1 - length[cur] < 0 or s[i - 1 - length[cur]] != c:
            cur = link[cur]
        key = cur * 128 + c
        node = next_.get(key)
        if node is None:
            node = len(length)
            length.append(length[cur] + 2)
            if cur == 1:
                link.append(0)
            else:
                t = link[cur]
                while i - 1 - length[t] < 0 or s[i - 1 - length[t]] != c:
                    t = link[t]
                link.append(next_[t * 128 + c])
            next_[key] = node
        last = node
        out.append(length[node])
    print(" ".join(map(str, out)))


main()
