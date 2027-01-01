ID = "cses/2107"
SIZE = "600,000 letters"
LIMIT_MS = 1000
SMALL = 10


def make(divisor=1):
    # One long run of a's and a b, then the same slightly shorter run and a b again and again. Every place in a run
    # matches the start of the string for the whole rest of the run, so comparing letter by letter takes
    # billions of steps, while no answer grows past the length of a run.
    n, run = 600000 // divisor, 18000 // divisor
    block = "a" * (run - 1) + "b"
    text = "a" * run + "b" + block * (n // run + 1)
    return text[:n] + "\n"
