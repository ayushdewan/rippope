from shared import Dice

ID = "cses/3360"
SIZE = "a 961 × 961 grid with 26 letters"
LIMIT_MS = 1000
SMALL = 4
LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"


def make(divisor=1):
    # Rows are the points (x, y) and columns the lines y = m x + b of a plane over p numbers. A cell shows how far its point lies
    # above its line: all cells with one such distance have no rectangle among them, since two points share only one line. So a
    # letter that has one distance for itself is NO, and every pair of rows and columns has to be looked at to know it. A few
    # letters have two distances and are YES.
    p, dice = 31, Dice(3360)
    size = p * p
    n = size // divisor
    letter = list(range(26)) + [0] + [dice.number(1, 25) for _ in range(p - 27)]  # A has two distances at least: YES
    letter = dice.shuffled(letter)
    rows_at = dice.shuffled(range(p))
    rows = []
    for i in range(n):
        x, y = rows_at[i // p], i % p
        rows.append("".join(LETTERS[letter[(y - m * x - b) % p]] for m in range(p) for b in range(p))[:n])
    return "\n".join([f"{n} 26", *rows]) + "\n"
