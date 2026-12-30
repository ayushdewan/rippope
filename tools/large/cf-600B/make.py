from shared import Dice, line

ID = "cf/600B"
SIZE = "200,000 numbers and 200,000 questions"
LIMIT_MS = 2000
SMALL = 20


def make(divisor=1):
    # Slow: every question looks at all n numbers. No two numbers are equal and no two questions, so neither counting equal numbers
    # together nor remembering answers saves anything. The questions are the numbers themselves in another order: "or equal" matters.
    # NOT PROVEN for every computer: slow.cpp takes 1.25 times the limit on the M1 Pro that the limits were set on, where the others take
    # at least 1.6 times. The compiler has it compare many numbers at once, whatever they are, and more of them are not allowed. A
    # computer that much faster lets it pass.
    n, ends = 200000 // divisor, Dice(600).different(1000, 10**6, 10**7 - 1)
    plus = [i // 1000 * 10**7 + ends[i % 1000] for i in range(n // 2)]
    minus = [-x for x in plus]
    return f"{2 * len(plus)} {2 * len(plus)}\n{line(minus + plus)}\n{line(plus + minus)}\n"
