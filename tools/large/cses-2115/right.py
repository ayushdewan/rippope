import decimal
import sys


def main():
    s = sys.stdin.buffer.read().split()[0].decode()
    n = len(s)
    # c[k]: how many prefixes have k ones. A block of the string before a 1 is one more count.
    c = [len(part) + 1 for part in s.split("1")]
    m = len(c)
    w = 12
    decimal.getcontext().prec = decimal.MAX_PREC
    decimal.getcontext().Emax = decimal.MAX_EMAX
    words = [str(v).rjust(w, "0") for v in c]
    a = decimal.Decimal("".join(words[::-1]))
    b = decimal.Decimal("".join(words))
    size = w * (2 * m - 1)
    p = str(a * b).zfill(size)
    end = size - w * m
    ans = [sum(v * (v - 1) // 2 for v in c)]
    ans += [int(p[i - w:i]) for i in range(end, end - w * (m - 1), -w)]
    ans += [0] * (n + 1 - m)
    print(" ".join(map(str, ans)))


main()
