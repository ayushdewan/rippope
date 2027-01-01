ID = "cses/3430"
SIZE = "84,000 queries"
LIMIT_MS = 700
SMALL = 10


def make(divisor=1):
    # Slow, two ways. Looking at every line for every question costs lines x questions. Keeping the best value of every position
    # and walking over the range of each new line costs lines x about 80,000 positions. No two questions ask the same position,
    # so walking over the asked positions only is no cheaper than the first way. The larger k is, the shorter the range, so which
    # line wins changes from place to place.
    lines, questions = 44000 // divisor, 40000 // divisor
    late = lines // 10
    first = lines - late
    ks = [late + 1 + i * 7919 % first for i in range(first)]
    row = lambda k: f"1 {k % 3} {k * divisor} {k % 7} {99999 - k * divisor // 2000 * 2000}"
    rows = [row(k) for k in ks]
    every = questions // late
    for i in range(questions):
        if i % every == 0 and i // every < late:
            rows.append(row(late - i // every))
        rows.append(f"2 {3000 + i % 9000 * 10 + i // 9000}")
    return f"{len(rows)}\n" + "\n".join(rows) + "\n"
