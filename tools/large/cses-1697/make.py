from shared import Dice, line, repeat, with_sum

ID = "cses/1697"
LIMIT_MS = 1000
SIZE = "100,000 players and 100,000 games"
SMALL = 10


def make(divisor=1):
    # Almost everybody wants about two games, so the list of players with games left stays long for tens of thousands of
    # rounds: re-sorting or merging it once a round is far too slow.
    n, dice = 100000 // divisor, Dice(1697)
    block = [2] * 1000
    for i in range(0, 1000, 10):
        block[i + dice.number(0, 4)] = 1
        block[i + 5 + dice.number(0, 4)] = 3
    for i in range(7, 1000, 250):
        block[i] = 40
    block = with_sum(block, 2000, 1, 40)
    return f"{n}\n{line(repeat(block, n))}\n"
