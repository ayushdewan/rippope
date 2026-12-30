from shared import Dice, line

ID = "cf/1305C"
SIZE = "200,000 numbers"
LIMIT_MS = 1000
SMALL = 20


def make(divisor=1):
    # Slow: n * n / 2 products with a remainder each. All numbers differ, so looking for two equal ones first does not end it early;
    # only that there are more numbers than remainders does.
    n, ends = 200000 // divisor, Dice(1305).different(1000, 10000, 99999)
    return f"{n} 997\n{line(f'{100 + i // 1000}{ends[i % 1000]}' for i in range(n))}\n"
