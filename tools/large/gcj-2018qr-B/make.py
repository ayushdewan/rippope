from shared import line

ID = "gcj/2018qr-B"
SIZE = "100,000 numbers"
LIMIT_MS = 2000
SMALL = 10


def make(divisor=1):
    # Slow: the numbers fall, so the smallest have to go all the way to the front, two places in each pass: nearly n / 2 passes over
    # n numbers, three times. Leaving out the end that is sorted already saves only half.
    n, cases = 100000 // divisor, []
    for k, late in ((100, True), (2, False), (1000, True)):
        values = [(n - 1 - i) // k for i in range(n)]
        # One number too large at an even place is the only mistake, about two thirds of the way through the sorted list.
        values[n // 6 * 2] += late
        cases.append(f"{n}\n{line(values)}")
    return "\n".join(["3", *cases]) + "\n"
