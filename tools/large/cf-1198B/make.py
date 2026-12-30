from shared import Dice, line, repeat

ID = "cf/1198B"
SIZE = "200,000 citizens"
LIMIT_MS = 2000
SMALL = 40


def make(divisor=1):
    # Slow: each of 133,332 payouts walks over all citizens. No two payouts are equal, and none can be skipped, since the receipt
    # before it leaves a citizen poorer. At most two in a row could be paid as one, which leaves half of the work.
    n, dice = 200000 // divisor, Dice(1198)
    begin = [dice.number(10**8, 10**9) if i % 10 == 3 else dice.number(10000, 99999) for i in range(1000)]
    receipts = [dice.number(10**8, 10**9) if i % 10 == 7 else dice.number(10000, 99999) for i in range(500)]
    # First every payout is higher than the last and changes everybody, then they fall and everybody ends up with another amount.
    groups = n // 3
    up = [2 * i for i in range(groups // 2)]
    down = [2 * i + 1 for i in reversed(range(groups - groups // 2))]
    events = [f"1 {n // 2 + s} {receipts[i % 500]}\n2 {300000 + s}\n2 {400000 + s}" for part in (up, down) for i, s in enumerate(part)]
    return "\n".join([str(n), line(repeat(begin, n)), str(3 * groups), *events]) + "\n"
