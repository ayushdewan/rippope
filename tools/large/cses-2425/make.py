ID = "cses/2425"
SIZE = "100,000 coins"
LIMIT_MS = 700
SMALL = 20


def make(divisor=1):
    # Slow: every move walks over the coins (100,000 moves, 100,000 coins). Nearly every answer is > or <, so a scan
    # from either end can not stop early: it has to see every coin to be sure.
    n = 100000 // divisor
    top = n // 50                 # the heaviest coins: they turn the answer round
    low = 20                      # the lightest coins: the few ? at the end
    pairs = (n - top - low) // 2
    # Two neighbouring coins, the heavier one to the left: together they never change who is ahead.
    order = [p for start in range(16) for p in range(start, pairs, 16)]
    heavy, moves, used = n - top + 1, [], 0
    every = 2 * pairs // top
    for i, p in enumerate(order):
        a = low + 2 * p + 1
        moves += [(a + 1, 1), (a, 2)]
        while used < top and len(moves) >= (used + 1) * every:
            # Each is heavier than all before it: right, left, right, ... turns the answer between < and >.
            moves.append((heavy + used, 2 if used % 2 == 0 else 1))
            used += 1
    moves += [(heavy + i, 2 - i % 2) for i in range(used, top)]
    moves += [(c, 2) for c in range(low, 0, -1)]
    moves += [(c, 1) for c in range(low + 2 * pairs + 1, n - top + 1)]
    return "\n".join([str(n), *[f"{c} {s}" for c, s in moves]]) + "\n"
