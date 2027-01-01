import sys


def main():
    data = sys.stdin.buffer.read().split()
    n, k = int(data[0]), int(data[1])
    x = data[2:]
    count = dict.fromkeys(x, 0)
    distinct = 0
    for v in x[:k]:
        if not count[v]:
            distinct += 1
        count[v] += 1
    answer = [distinct]
    for out, v in zip(x, x[k:]):
        if not count[v]:
            distinct += 1
        count[v] += 1
        count[out] -= 1
        if not count[out]:
            distinct -= 1
        answer.append(distinct)
    print(" ".join(map(str, answer)))


main()
