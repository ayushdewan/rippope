from shared import Dice

ID = "cses/1203"
SIZE = "54,001 cities and 72,000 flights"
LIMIT_MS = 1000
SMALL = 12


def make(divisor=1):
    # A chain of diamonds: between two junctions, two routes of the same price through one city each. Every path is 36,000 flights
    # long, so trying to leave out each city of it in turn searches the chain thousands of times. All cities have different distances.
    d, dice = 18000 // divisor, Dice(1203)
    out = [f"{3 * d + 1} {4 * d}"]
    for i in range(d):
        j, a, b, k = 3 * i + 1, 3 * i + 2, 3 * i + 3, 3 * i + 4
        first, second = (a, b) if dice.number(0, 1) else (b, a)
        out += [f"{j} {first} 1", f"{first} {k} 3", f"{j} {second} 2", f"{second} {k} 2"]
    return "\n".join(out) + "\n"
