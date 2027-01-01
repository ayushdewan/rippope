from shared import Dice, line, repeat

ID = "cses/1144"
LIMIT_MS = 700
SIZE = "180,000 employees and 70,000 queries"
SMALL = 20


def make(divisor=1):
    # Slow: every question looks at every employee. Some thousands of salaries differ and the questions cover most of them, so
    # counting by salary in a map is no faster.
    n, q, dice = 180000 // divisor, 70000 // divisor, Dice(1144)
    many = 8000 // divisor
    salaries = repeat(dice.numbers(1000, 1, 9), n)
    for i, x in enumerate(dice.shuffled(range(1000, 1000 + many))):
        salaries[i * (n // many)] = x
    block = [(dice.number(1, n), dice.number(1, 9), dice.number(1, 9), dice.number(5000, 9999)) for _ in range(1000)]
    queries = []
    for i in range(q):
        k, x, a, b = block[i % 1000]
        queries.append(f"! {k} {x}" if i % 20 == 19 else f"? {a} {b - i // 1000}")
    return "\n".join([f"{n} {q}", line(salaries), *queries]) + "\n"
