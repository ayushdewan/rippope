from shared import Dice, line, repeat

ID = "cses/1141"
LIMIT_MS = 1000
SIZE = "170,000 songs"
SMALL = 20


def make(divisor=1):
    # Slow: every song is looked for among the songs of the current stretch. A block of different songs comes again and again,
    # so it is never found there. Only one song (number 1) comes back often, and it keeps the stretch at tens of thousands.
    n, dice = 170000 // divisor, Dice(1141)
    size, gap = 55000 // divisor, 28000 // divisor
    block = dice.shuffled(range(10000, 10000 + size))
    songs = repeat(block, n)
    for at in range(gap // 2, n, gap):
        songs[at] = 1
    return f"{n}\n{line(songs)}\n"
