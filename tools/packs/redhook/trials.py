"""Local trials and reference solutions for the Red Hook Floor-1 Syntax Loom exercises (redhook/001..008).
`tools/build_pack.py` and `tools/reorganize_redhook.py` execute these reference solutions to verify outputs."""
from functools import lru_cache
from math import gcd

TRIALS = {}
CHECKERS = {}


class In:
    def __init__(self, text):
        self.t = iter(text.split())

    def s(self):
        return next(self.t)

    def i(self):
        return int(next(self.t))

    def l(self, n):
        return [self.i() for _ in range(n)]


def trial(tid, given, wanted, *inputs):
    def wrap(fn):
        TRIALS[str(tid)] = (given, wanted, fn, [str(x) for x in inputs])
        return fn

    return wrap


@trial(
    "001",
    "A single line containing one non-empty word S (no spaces).",
    "Print one line: Welcome to Red Hook, S!",
    "Ada",
    "Loom7",
    "Babbage",
    "Rippope",
)
def _(r):
    name = r.s()
    return f"Welcome to Red Hook, {name}!"


@trial(
    "002",
    "A single line containing two space-separated integers a and b.",
    "Print two space-separated integers: a + b and a * b.",
    "3 5",
    "-4 7",
    "0 999999999",
    "1000000000 1000000000",
    "-1000000000 999999999",
)
def _(r):
    a, b = r.i(), r.i()
    return f"{a + b} {a * b}"


@trial(
    "003",
    "A single line containing one integer n.",
    "Print EVEN if n is divisible by 2, or ODD otherwise.",
    "42",
    "7",
    "0",
    "-13",
    "-1000000000000000000",
    "999999999999999999",
)
def _(r):
    n = r.i()
    return "EVEN" if n % 2 == 0 else "ODD"


@trial(
    "004",
    "A single line containing one positive integer n.",
    "First line: the integers 1 to n separated by single spaces. Second line: the sum of those integers.",
    "5",
    "1",
    "10",
    "15",
    "25",
)
def _(r):
    n = r.i()
    nums = " ".join(str(i) for i in range(1, n + 1))
    total = n * (n + 1) // 2
    return f"{nums}\n{total}"


@trial(
    "005",
    "The first line contains an integer n. The second line contains n space-separated integers a₁, a₂, …, aₙ.",
    "Print two space-separated integers: the minimum and maximum of the array.",
    "5\n4 -2 9 1 7",
    "1\n-42",
    "4\n-10 -3 -50 -1",
    "6\n1000000000 -1000000000 0 5 -5 42",
    "8\n7 7 7 7 7 7 7 7",
)
def _(r):
    n = r.i()
    arr = r.l(n)
    return f"{min(arr)} {max(arr)}"


@trial(
    "006",
    "A single line containing one non-empty string S without whitespace.",
    "First line: S reversed. Second line: the integer length of S.",
    "redhook",
    "A",
    "racecar",
    "Jacquard1842",
    "abracadabra",
)
def _(r):
    s = r.s()
    return f"{s[::-1]}\n{len(s)}"


@trial(
    "007",
    "The first line contains an integer n. Each of the next n lines contains two positive integers a and b.",
    "Print n lines, where the i-th line is gcd(a, b) for the i-th pair.",
    "3\n12 18\n7 13\n100 25",
    "2\n48 18\n1 1",
    "3\n270 192\n1071 462\n999999937 999999937",
    "3\n1000000000000000000 750000000000000000\n987654321012345678 123456789098765432\n17 51",
    "4\n89 55\n144 233\n36 60\n81 27",
)
def _(r):
    n = r.i()
    out = []
    for _ in range(n):
        a, b = r.i(), r.i()
        out.append(str(gcd(a, b)))
    return "\n".join(out)


@lru_cache(None)
def _fib(n):
    if n <= 1:
        return n
    return _fib(n - 1) + _fib(n - 2)


@trial(
    "008",
    "A single line containing one integer n.",
    "Print a single integer: F(n), where F(0) = 0, F(1) = 1, and F(k) = F(k - 1) + F(k - 2) for k ≥ 2.",
    "6",
    "0",
    "1",
    "10",
    "20",
    "30",
)
def _(r):
    return str(_fib(r.i()))


def answers():
    """Every trial as (input format, output format, [[input, answer], ...]), by task id."""
    return {
        tid: (given, wanted, [[text, str(fn(In(text)))] for text in inputs])
        for tid, (given, wanted, fn, inputs) in sorted(TRIALS.items())
    }


def check(examples):
    """Compares reference solutions with supplied examples {task: [[input, output], ...]}. Returns mismatch count."""
    bad = 0
    for tid, cases in examples.items():
        key = str(tid)
        if key not in TRIALS or key in CHECKERS:
            continue
        for given, wanted in cases:
            try:
                got = str(TRIALS[key][2](In(given)))
            except Exception as e:
                got = f"crashed: {e!r}"
            if got.split() != wanted.split():
                bad += 1
                print("MISMATCH", key, repr(got[:150]), "wanted", repr(wanted[:150]))
    return bad
