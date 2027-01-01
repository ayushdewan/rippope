ID = "cses/3303"
SIZE = "70,000 cities and 69,999 roads"
LIMIT_MS = 1000
SMALL = 10


def make(divisor=1):
    # City 1 is a junction with 7,000 streets of 9 to 11 roads, a shop at the far end of each. Every shop is about 20 roads
    # from the next one, and on the way there lies the whole map: a search from every shop, or from every city, is too slow.
    streets = 7000 // divisor
    shops, roads, city = [], [], 1
    for s in range(streets):
        last = 1
        for _ in range(9 + s % 3):
            city += 1
            roads.append(f"{last} {city}")
            last = city
        shops.append(last)
    return f"{city} {len(roads)} {len(shops)}\n{' '.join(map(str, shops))}\n" + "\n".join(roads) + "\n"
