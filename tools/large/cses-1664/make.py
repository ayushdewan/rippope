from shared import Dice, repeat

ID = "cses/1664"
SIZE = "50,000 movies and 40,000 questions"
LIMIT_MS = 1000
SMALL = 10


def make(divisor=1):
    # Slow: almost a movie starts every minute and a visit spans almost the whole festival, so going from movie to movie takes
    # about 45,000 steps a question, and a walk over the sorted movies 50,000. No two questions are the same.
    n, q, dice = 50000 // divisor, 40000 // divisor, Dice(1664)
    block = [1 if dice.number(0, 9) else dice.number(2, 6) for _ in range(997)]
    movies = [f"{i} {i + d}" for i, d in enumerate(repeat(block, n), 1)]
    spread = n // 50
    asked = [f"{1 + i % spread} {n - i // spread * 7 % (n // 5)}" for i in range(q)]
    return "\n".join([f"{n} {q}", *movies, *asked]) + "\n"
