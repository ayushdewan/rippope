#!/usr/bin/env python3
"""Right answers for four Code Jam problems whose official ones are placeholders, such as "UNUSED" or the letter A for every room.

usage: tools/codejam_answers.py ID < input > output

Many answers are right for each of them, and checkers in pkg/judge/codejam.blood accept those. But the judge also takes an exact
copy of the stored one, so a placeholder must not be stored. tools/fetch_codejam_tests.py puts these in their place, and
tools/build_pack.py does the same for the samples in SAMPLES.
"""
import itertools
import random
import sys


def kittens(word):
    """2011r1b-C: colors the corners of a walled polygon so that every room sees all colors, with as many colors as possible."""
    n, m = word(), word()
    starts, ends = [word() - 1 for _ in range(m)], [word() - 1 for _ in range(m)]
    after, rooms = [k + 1 for k in range(n)], []
    # The shortest wall cuts off a room, and is a side of what is left.
    for x, y in sorted(zip(starts, ends), key=lambda wall: wall[1] - wall[0]) + [(0, n - 1)]:
        room = [x]
        while room[-1] != y:
            room.append(after[room[-1]])
        rooms.append(room)
        after[x] = y
    most = min(map(len, rooms))
    color = [None] * n
    color[0], color[n - 1] = 0, 1
    # A room comes after the one on the other side of its longest wall, so two of its corners have colors already.
    for room in reversed(rooms):
        first, last = color[room[0]], color[room[-1]]
        rest = [k for k in range(most) if k not in (first, last)]
        for j, corner in enumerate(room[1:-1], 1):
            color[corner] = rest[j - 1] if j <= len(rest) else next(k for k in range(most) if k != color[room[j - 1]] and k != last)
    return f"{most}\n" + " ".join(str(c + 1) for c in color)


def equal_sums(word):
    """2012r1b-C: two different subsets with the same sum."""
    n = word()
    numbers = [word() for _ in range(n)]
    rng, small, seen = random.Random(1), sorted(numbers)[:50], {}
    if n <= 20:
        groups = (g for size in range(1, n + 1) for g in itertools.combinations(numbers, size))
    else:
        # With so many numbers, two random groups of six meet soon.
        groups = (tuple(rng.sample(small, 6)) for _ in itertools.count())
    for g in groups:
        total = sum(g)
        if total in seen and set(seen[total]) != set(g):
            return "\n" + " ".join(map(str, seen[total])) + "\n" + " ".join(map(str, g))
        seen[total] = g
    return "Impossible"


def aerobics(word):
    """2012r2-B: places circles on a mat so that none overlap, the largest first, each at a random free spot."""
    n, width, length = word(), word(), word()
    reach = [word() for _ in range(n)]
    rng, done, at = random.Random(1), [], [None] * n
    for k in sorted(range(n), key=lambda k: -reach[k]):
        while True:
            x, y = round(rng.uniform(0, width), 3), round(rng.uniform(0, length), 3)
            if all((x - a) ** 2 + (y - b) ** 2 >= (reach[k] + c) ** 2 for a, b, c in done):
                break
        done.append((x, y, reach[k]))
        at[k] = (x, y)
    return " ".join(f"{x} {y}" for x, y in at)


def mascots(word):
    """2022r3-C: a letter for each room, different from those of all rooms one or two exits away."""
    n = word()
    left, right = [word() - 1 for _ in range(n)], [word() - 1 for _ in range(n)]
    near = [set() for _ in range(n)]
    for a in range(n):
        for b in (left[a], right[a]):
            for c in (b, left[b], right[b]):
                if a == c:
                    return "IMPOSSIBLE"
                near[a].add(c)
                near[c].add(a)
    # There are at most six pairs a room, so one with 12 others at most is always left. It is taken off, and gets its letter
    # after those that were left then.
    others = [len(x) for x in near]
    todo, off, order = [k for k in range(n) if others[k] < 13], [False] * n, []
    while todo:
        k = todo.pop()
        if off[k]:
            continue
        off[k] = True
        order.append(k)
        for j in near[k]:
            others[j] -= 1
            if others[j] == 12:
                todo.append(j)
    letter = [None] * n
    for k in reversed(order):
        letter[k] = next(c for c in "ACDEHIJKMORST" if all(letter[j] != c for j in near[k]))
    return "".join(letter)


SOLVERS = {"2011r1b-C": kittens, "2012r1b-C": equal_sums, "2012r2-B": aerobics, "2022r3-C": mascots}
SAMPLES = {"2012r1b-C"}  # Its page shows only the word Possible. The samples of the others are complete.


def answer(pid, given):
    """The whole output for the input `given`."""
    words = iter(given.split())
    word = lambda: int(next(words))
    said = [SOLVERS[pid](word) for _ in range(word())]
    # The subsets of 2012r1b-C stand on lines of their own.
    return "\n".join(f"Case #{i}:{'' if s.startswith(chr(10)) else ' '}{s}" for i, s in enumerate(said, 1))


if __name__ == "__main__":
    print(answer(sys.argv[1], sys.stdin.read()))
