import decimal
import sys


def main():
    data = sys.stdin.buffer.read().split()
    n, m = int(data[0]), int(data[1])
    a = data[2:n + 2]
    b = data[n + 2:n + 2 + m]
    w = 11
    decimal.getcontext().prec = decimal.MAX_PREC
    decimal.getcontext().Emax = decimal.MAX_EMAX
    # A block of w digits for every value; the signal is written last value first, the mask first value first.
    x = decimal.Decimal(b"".join([v.rjust(w, b"0") for v in reversed(a)]).decode())
    y = decimal.Decimal(b"".join([v.rjust(w, b"0") for v in b]).decode())
    count = n + m - 1
    size = w * count
    p = str(x * y).zfill(size)
    print(" ".join([str(int(p[i - w:i])) for i in range(size, 0, -w)]))


main()
