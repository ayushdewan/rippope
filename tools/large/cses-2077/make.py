ID = "cses/2077"
LIMIT_MS = 1000
SIZE = "50,000 cities and 90,000 roads"
SMALL = 8


def make(divisor=1):
    # One long road through most of the cities, listed first, so that a search from city 1 goes all the way along it. Then
    # long roads from its first fifth to its last fifth: there is a way round almost every city, but never a short one.
    # Last, dead ends hanging off it: the cities they hang from are the necessary ones.
    long, ends, hang = 40000 // divisor, 8000 // divisor, 10000 // divisor
    roads = [f"{i} {i + 1}" for i in range(1, long)]
    for turn in range(5):
        roads += [f"{a} {long - ends + a - turn * 7}" for a in range(1, ends + 1)]
    roads += [f"{4 * i + 2} {long + i + 1}" for i in range(hang)]
    return f"{long + hang} {len(roads)}\n" + "\n".join(roads) + "\n"
