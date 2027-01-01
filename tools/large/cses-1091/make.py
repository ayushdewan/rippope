from shared import Dice, line, repeat

ID = "cses/1091"
SIZE = "200,000 tickets and 200,000 customers"
LIMIT_MS = 1000
SMALL = 20


def make(divisor=1):
    # Few different prices, so sold tickets lie in long runs. Customers come nearly in order of what they can pay, so they buy
    # the front of a sorted list while everything dearer is still behind it. Every thousandth of them has only 1 to spend.
    n, dice = 200000 // divisor, Dice(1091)
    tickets = repeat([1 + i % 6 for i in range(996)], n)
    customers = sorted(dice.number(1, 6) for _ in range(n))
    customers = [1 if i % 1000 == 999 else v for i, v in enumerate(customers)]
    return f"{n} {n}\n{line(tickets)}\n{line(customers)}\n"
