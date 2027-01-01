import decimal
import sys


def main():
    s = sys.stdin.buffer.read().split()[0].decode()
    n, w = len(s), 6
    decimal.getcontext().prec = decimal.MAX_PREC
    decimal.getcontext().Emax = decimal.MAX_EMAX
    pad = "0" * (w - 1)
    # One number holds the string, the other its reverse, with a block of w digits for every position.
    a = decimal.Decimal(pad + pad.join(s[::-1]))
    b = decimal.Decimal(pad + pad.join(s))
    size = w * (2 * n - 1)
    p = str(a * b).zfill(size)
    end = size - w * n
    print(" ".join([str(int(p[i - w:i])) for i in range(end, end - w * (n - 1), -w)]))


main()
