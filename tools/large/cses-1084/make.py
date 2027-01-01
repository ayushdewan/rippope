from shared import Dice, line, repeat

ID = "cses/1084"
SIZE = "180,000 applicants and 180,000 apartments"
LIMIT_MS = 1000
SMALL = 20


def make(divisor=1):
    # Few different sizes, close together: the apartments an applicant accepts form long runs that are mostly taken,
    # so whoever walks over taken apartments one by one does it again for every applicant.
    n, dice = 180000 // divisor, Dice(1084)
    want = [dice.number(50, 54) for _ in range(997)]
    have = [dice.number(50, 53) if i % 5 else dice.number(60, 99) for i in range(991)]
    return "\n".join([f"{n} {n} 4", line(repeat(want, n)), line(repeat(have, n))]) + "\n"
