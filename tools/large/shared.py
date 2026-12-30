"""What the make.py files share: numbers that come out the same with every Python, and lists that pack well.

Each folder here is one large test. Its make.py has
  ID        the problem, for example "cf/1198B"
  SIZE      what is large, as the player reads it: "too slow: stopped after 2 s with 200,000 numbers"
  LIMIT_MS  the time limit of this test
  SMALL     a divisor that makes the test so small that slow.cpp ends within a few seconds
  make      the input as text, all sizes divided by `divisor`
right.* are fast solutions and slow.cpp is the plain slow one that has to fail. tools/build_large.py makes the files from them.

A test has to be large for the program and small as a file, so blocks of numbers repeat. What a program could look up again,
its questions, must not: a counter makes each of them different."""
import random


class Dice:
    """Python promises only that `random()` of a seeded Random stays the same, so everything here is made from it."""

    def __init__(self, seed):
        self.next = random.Random(seed).random

    def number(self, low, high):
        return low + int(self.next() * (high - low + 1))

    def numbers(self, count, low, high):
        return [self.number(low, high) for _ in range(count)]

    def different(self, count, low, high):
        found = {}
        while len(found) < count:
            found[self.number(low, high)] = True
        return list(found)

    def shuffled(self, items):
        items = list(items)
        for i in range(len(items) - 1, 0, -1):
            j = self.number(0, i)
            items[i], items[j] = items[j], items[i]
        return items


def line(items):
    return " ".join(map(str, items))


def repeat(block, count):
    """The first `count` of `block`, `block`, `block`..."""
    return (block * (count // len(block) + 1))[:count]


def with_sum(block, total, low, high):
    """`block` with as many of its first numbers changed as it takes to make them add up to `total`."""
    gap, out = total - sum(block), []
    for x in block:
        y = max(low, min(high, x + gap))
        gap -= y - x
        out.append(y)
    return out
