import sys


def main():
    data = sys.stdin.buffer.read().split()
    n = int(data[0])
    t = [0] + list(map(int, data[1:]))
    answer = [0] * (n + 1)
    place = [-1] * (n + 1)
    for start in range(1, n + 1):
        if answer[start]:
            continue
        path = []
        u = start
        while not answer[u] and place[u] < 0:
            place[u] = len(path)
            path.append(u)
            u = t[u]
        if answer[u]:
            total = answer[u] + len(path)
        else:
            first = place[u]
            length = len(path) - first
            for v in path[first:]:
                answer[v] = length
            del path[first:]
            total = length + first
        for v in path:
            answer[v] = total
            total -= 1
    print(" ".join(map(str, answer[1:])))


main()
