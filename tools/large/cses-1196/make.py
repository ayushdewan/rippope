from shared import Dice

ID = "cses/1196"
SIZE = "40,000 cities and 60,000 flights"
LIMIT_MS = 1000
SMALL = 10


def make(divisor=1):
    # A chain of L cities, each with a flight to a hub, and behind the hub a tail of as many cities. Going further along the chain
    # makes the way to the hub cheaper, so a program that corrects prices in queue order sends a new wave down the whole tail for
    # every chain city, and a Dijkstra without a limit of k visits per city walks the tail once for nearly every spoke.
    half, dice = 20000 // divisor, Dice(1196)
    n = 2 * half
    hub = half + 1
    # Labels and lines run against the direction of the flights, so that rounds over all flights advance one city each.
    label = lambda p: (1 if p == 1 else half + 2 - p) if p <= half else (n if p == n else n + half - p)
    flights = []
    for i in range(1, half + 1):
        if i < half:
            flights.append(f"{label(i)} {label(i + 1)} 1")
        flights.append(f"{label(i)} {label(hub)} {900000 - 3 * i + dice.number(0, 1)}")
    for i in range(hub, n):
        flights.append(f"{label(i)} {label(i + 1)} 1")
    return "\n".join([f"{n} {len(flights)} 10", *reversed(flights)]) + "\n"
