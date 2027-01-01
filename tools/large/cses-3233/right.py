import sys

def main():
    data = sys.stdin.buffer.read().split()
    n = int(data[0])
    p = 0
    prefixes = [0]
    for x in data[1:n + 1]:
        p ^= int(x)
        prefixes.append(p)
    size = 1
    while size <= max(prefixes):
        size *= 2
    cnt = [0] * size
    for v in prefixes:
        cnt[v] += 1
    a = [1 if c else 0 for c in cnt]

    def transform(a):
        # the Walsh-Hadamard transform, one slice at a time so that map does the work
        h = 1
        while h < size:
            if h < 64:
                step = 2 * h
                for j in range(h):
                    u = a[j::step]
                    v = a[j + h::step]
                    a[j::step] = map(int.__add__, u, v)
                    a[j + h::step] = map(int.__sub__, u, v)
            else:
                for i in range(0, size, 2 * h):
                    u = a[i:i + h]
                    v = a[i + h:i + 2 * h]
                    a[i:i + h] = map(int.__add__, u, v)
                    a[i + h:i + 2 * h] = map(int.__sub__, u, v)
            h *= 2

    transform(a)
    a = [x * x for x in a]
    transform(a)
    # a[0] counts each prefix with itself: 0 is there only if some prefix comes twice
    a[0] = 1 if max(cnt) > 1 else 0
    found = [v for v, c in enumerate(a) if c]
    print(len(found))
    print(" ".join(map(str, found)))

main()
