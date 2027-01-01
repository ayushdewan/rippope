import sys


def main():
    data = sys.stdin.buffer.read().split()
    m = 1000000
    count = [0] * (m + 1)
    for x in map(int, data[1:]):
        count[x] += 1
    # the Moebius function, prime by prime
    mu = [1] * (m + 1)
    composite = bytearray(m + 1)
    for p in range(2, m + 1):
        if not composite[p]:
            composite[p * p::p] = b"\1" * len(range(p * p, m + 1, p))
            mu[p::p] = [-v for v in mu[p::p]]
            if p * p <= m:
                mu[p * p::p * p] = [0] * (m // (p * p))
    total = 0
    for d in range(1, m + 1):
        if mu[d]:
            c = sum(count[d::d])
            total += mu[d] * (c * (c - 1) // 2)
    print(total)


main()
