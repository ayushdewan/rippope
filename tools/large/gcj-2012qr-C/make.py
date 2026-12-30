ID = "gcj/2012qr-C"
SIZE = "1,000,000 numbers"
LIMIT_MS = 15000
SMALL = 200


def make(divisor=1):
    # Slow: trying every pair takes n * n / 2 steps, days of them. Only two cases: a right solution in Python that turns the digits
    # as text needs seconds for each.
    cases = ((1000003, 1999990), (100001, 999983))
    return "\n".join(["2", *(f"{a} {a + (b - a) // divisor}" for a, b in cases)]) + "\n"
