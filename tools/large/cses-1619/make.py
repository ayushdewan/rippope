ID = "cses/1619"
SIZE = "80,000 customers"
LIMIT_MS = 1000
SMALL = 8


def make(divisor=1):
    # Stays are long, so tens of thousands are inside at once; the busiest moment lies in a stretch of longer stays in the middle.
    # Every second time is an arrival and the lines come latest first. Leaving times are odd, and the two lengths differ by 2
    # modulo 4, so all times are different.
    n = 80000 // divisor
    short, long = 120000 // divisor // 4 * 4 + 1, 200000 // divisor // 4 * 4 + 3
    out = [str(n)]
    for i in reversed(range(n)):
        a = 4 * (i + 1)
        out.append(f"{a} {a + (long if n * 3 // 8 <= i < n * 5 // 8 else short)}")
    return "\n".join(out) + "\n"
