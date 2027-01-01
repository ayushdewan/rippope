from shared import Dice

ID = "cses/1148"
SIZE = "a 1,000 × 1,000 forest"
LIMIT_MS = 700
SMALL = 5


def make(divisor=1):
    # Rows of trees cut the forest into long clearings, so there are wide buildings to count, and one column stays free from
    # top to bottom, so every height has some. A few single trees keep the clearings from being all alike.
    n, dice = 1000 // divisor, Dice(1148)
    free = n // 3
    rows = []
    for r in range(n):
        if r % (41) == 40:
            row = ["*"] * n
        else:
            row = ["."] * n
        rows.append(row)
    for _ in range(n // 20):
        rows[dice.number(0, n - 1)][dice.number(0, n - 1)] = "*"
    for row in rows:
        row[free] = "."
    return f"{n} {n}\n" + "".join("".join(row) + "\n" for row in rows)
