ID = "cses/3429"
SIZE = "114,000 queries"
LIMIT_MS = 700
SMALL = 10


def make(divisor=1):
    # Slow: every question walks over all the lines. Line k is k*x + 100000 - 3k: a greater slope always goes with a smaller b,
    # so no line lies wholly under another one and none can be thrown away that way. Lines keep arriving between the questions,
    # so an answer kept from before cannot simply be used again. Nothing lets the walk stop early.
    lines, questions = 44000 // divisor, 70000 // divisor
    late = lines // 10
    first = lines - late
    # The first nine tenths come in a mixed order, the rest, with the smallest slopes, one by one between the questions.
    ks = [late + 1 + i * 7919 % first for i in range(first)]
    row = lambda k: f"1 {k} {100000 - 3 * k}"
    rows = [row(k) for k in ks]
    every = questions // late
    for i in range(questions):
        if i % every == 0 and i // every < late:
            rows.append(row(late - i // every))
        rows.append(f"2 {i % 5000 * 7}")
    return f"{len(rows)}\n" + "\n".join(rows) + "\n"
