#!/usr/bin/env python3
"""Builds app/rippope/trials_data.blood: local trials for the dungeon's rooms.

Every input here is made for this game. Expected answers come from the deliberately simple
reference solutions below, which are checked against the official examples when a
{task id: [[input, output], ...]} JSON file is passed as the first argument.
"""
import heapq
import itertools
import json
import pathlib
import random
import sys
from bisect import bisect_left, bisect_right
from collections import Counter, defaultdict, deque
from fractions import Fraction
from functools import lru_cache, reduce
from math import comb, factorial, gcd, inf, isqrt, lcm
from operator import or_, xor

ROOT = pathlib.Path(__file__).resolve().parent.parent
P = 10**9 + 7
R = random.Random(2026)
TRIALS = {}
# Several outputs are valid for these; pkg/judge/checkers.blood verifies them.
MULTI = {1070, 1092, 1755, 2205, 3399, 3311, 1641, 1642, 1164, 3403, 1666, 1667, 1668, 1679, 1669, 1678}


class In:
    def __init__(self, text): self.t = iter(text.split())
    def s(self): return next(self.t)
    def i(self): return int(next(self.t))
    def l(self, n): return [self.i() for _ in range(n)]
    def p(self, n, k=2): return [tuple(self.l(k)) for _ in range(n)]


def trial(tid, given, wanted, *inputs):
    def wrap(fn):
        TRIALS[tid] = (given, wanted, fn, [str(x) for x in inputs])
        return fn
    return wrap


def J(xs): return " ".join(map(str, xs))
def L(*rows): return "\n".join(J(r) if isinstance(r, (list, tuple)) else str(r) for r in rows)
def A(n, lo, hi): return [R.randint(lo, hi) for _ in range(n)]
def rng(n): return tuple(sorted(A(2, 1, n)))
def perm(n): return R.sample(range(1, n + 1), n)
def tree(n): return [(R.randint(max(1, i - 6), i - 1), i) for i in range(2, n + 1)]


def adj(n, es, directed=False):
    g = [[] for _ in range(n + 1)]
    for e in es:
        g[e[0]].append(e[1])
        if not directed: g[e[1]].append(e[0])
    return g


def bfs(g, s):
    d = {s: 0}; q = deque([s])
    while q:
        u = q.popleft()
        for v in g[u]:
            if v not in d: d[v] = d[u] + 1; q.append(v)
    return d


def edges(n, m, w=0, dag=False):
    out = set()
    while len(out) < m:
        a, b = R.sample(range(1, n + 1), 2)
        out.add((min(a, b), max(a, b)) if dag or not w else (a, b))
    return [e + ((R.randint(1, w),) if w else ()) for e in sorted(out)]


def letters(n, m, al): return L(*["".join(R.choice(al) for _ in range(m)) for _ in range(n)])


ARR = "n, then n integers"

# ---------------------------------------------------------------- Introductory
@trial(1070, "One integer n.", "The arrangement, or NO SOLUTION.", 6, 1, 3, 4, 11, 500)
def _(r):
    n = r.i()
    return "1" if n == 1 else "NO SOLUTION" if n < 4 else J([*range(2, n + 1, 2), *range(1, n + 1, 2)])

@trial(1071, "t, then t lines with row y and column x.", "The number at each position.", L(4, (1, 1), (3, 2), (2, 5), (4, 4)), L(3, (10**9, 1), (1, 10**9), (999999999, 10**9)), L(20, *[A(2, 1, 60) for _ in range(20)]))
def _(r):
    o = []
    for y, x in r.p(r.i()):
        m = max(x, y); lo, hi = (m - 1) ** 2, m * m
        if m % 2: o.append(hi - y + 1 if x == m else lo + x)
        else: o.append(hi - x + 1 if y == m else lo + y)
    return L(*o)

@trial(1072, "One integer n.", "One count for each board size 1..n.", 5, 1, 2, 60)
def _(r): return L(*[k*k*(k*k-1)//2 - 4*(k-1)*(k-2) for k in range(1, r.i() + 1)])

@trial(1092, "One integer n.", "YES or NO. After YES, print each group as its size and then its members.", 8, 1, 2, 3, 6, 200)
def _(r):
    n = r.i(); t = n * (n + 1) // 2
    if t % 2: return "NO"
    t //= 2; a = []
    for x in range(n, 0, -1):
        if x <= t: a.append(x); t -= x
    b = [x for x in range(1, n + 1) if x not in a]
    return L("YES", len(a), a, len(b), b)

@trial(1618, "One integer n.", "The number of trailing zeros.", 30, 1, 4, 5, 10**9)
def _(r):
    n = r.i(); c = 0
    while n: n //= 5; c += n
    return c

@trial(1754, "t, then t lines with the two pile sizes.", "YES or NO for each pair.", L(4, (3, 3), (4, 2), (5, 1), (0, 0)), L(5, (10**9, 5 * 10**8), (10**9, 10**9), (0, 1), (1, 1), (7, 11)))
def _(r): return L(*["YES" if (a + b) % 3 == 0 and 2 * min(a, b) >= max(a, b) else "NO" for a, b in r.p(r.i())])

@trial(1755, "One string of letters A-Z.", "A palindrome, or NO SOLUTION.", "LEVELSS", "A", "AB", "ZZXXY", "ABABABCC" * 6, "QQQWWWEE")
def _(r):
    c = Counter(r.s()); odd = [k for k in c if c[k] % 2]
    if len(odd) > 1: return "NO SOLUTION"
    h = "".join(k * (v // 2) for k, v in sorted(c.items()))
    return h + "".join(odd) + h[::-1]

@trial(2205, "One integer n.", "All binary strings of length n, one per line.", 3, 1, 2, 7)
def _(r):
    n = r.i(); return L(*[format(i ^ i >> 1, f"0{n}b") for i in range(2**n)])

@trial(2165, "One integer n: the number of disks.", "The move count, then each move as two peg numbers.", 3, 1, 2, 6)
def _(r):
    o = []
    def go(n, a, b, c):
        if n: go(n - 1, a, c, b); o.append((a, c)); go(n - 1, b, a, c)
    go(r.i(), 1, 2, 3); return L(len(o), *o)

@trial(1622, "One string.", "The number of arrangements, then each one per line.", "noon", "z", "aaab", "abcde", "aabbc")
def _(r):
    o = sorted(set(map("".join, itertools.permutations(r.s())))); return L(len(o), *o)

@trial(1623, ARR + ": the weights.", "The smallest possible difference.", L(4, (6, 1, 9, 5)), L(1, (10**9,)), L(2, (7, 7)), L(14, A(14, 1, 10**9)), L(13, A(13, 1, 50)))
def _(r):
    a = r.l(r.i()); s = {0}
    for x in a: s |= {y + x for y in s}
    return min(abs(sum(a) - 2 * x) for x in s)

def board(k):
    g = [["."] * 8 for _ in range(8)]
    for c in R.sample(range(64), k): g[c // 8][c % 8] = "*"
    return L(*["".join(x) for x in g])
@trial(1624, "Eight lines of eight characters: . is free and * is reserved.", "The number of placements.", board(6), board(0), board(14), board(30), board(64))
def _(r):
    g = [r.s() for _ in range(8)]
    return sum(all(g[i][p[i]] == "." for i in range(8)) and len({i + p[i] for i in range(8)}) == 8 == len({i - p[i] for i in range(8)}) for p in itertools.permutations(range(8)))

@trial(3399, "t, then t lines with n and the final scores a and b.", "YES or NO. After YES, print both players' card orders.", L(4, (3, 1, 1), (2, 0, 1), (4, 2, 2), (3, 3, 0)), L(6, (1, 0, 0), (1, 1, 0), (5, 3, 1), (5, 0, 4), (2, 1, 1), (7, 6, 1)), L(2, (100, 40, 59), (100, 50, 51)))
def _(r):
    o = []
    for n, a, b in r.p(r.i(), 3):
        k = a + b
        if k > n or (k and not (a and b)): o.append("NO"); continue
        o += ["YES", J(range(1, n + 1)), J((i + a) % k + 1 if i < k else i + 1 for i in range(n))]
    return L(*o)

@trial(3419, "One integer n.", "The n x n grid.", 4, 1, 7, 20)
def _(r): n = r.i(); return L(*[[i ^ j for j in range(n)] for i in range(n)])

@trial(3217, "One integer n.", "n lines of n distances.", 5, 4, 9, 20)
def _(r):
    n = r.i(); d = {(0, 0): 0}; q = deque(d)
    while q:
        y, x = q.popleft()
        for a, b in ((1, 2), (2, 1), (-1, 2), (2, -1), (1, -2), (-2, 1), (-1, -2), (-2, -1)):
            t = (y + a, x + b)
            if 0 <= t[0] < n and 0 <= t[1] < n and t not in d: d[t] = d[y, x] + 1; q.append(t)
    return L(*[[d[i, j] for j in range(n)] for i in range(n)])

@trial(3311, "n and m, then n lines of m letters A-D.", "The repainted grid, or IMPOSSIBLE.", "2 3\nABC\nDDA", "1 1\nC", "3 3\nAAA\nAAA\nAAA", "12 14\n" + letters(12, 14, "ABCD"))
def _(r):
    n, m = r.l(2); g = [r.s() for _ in range(n)]
    return L(*["".join(next(c for c in ("AB" if (i + j) % 2 else "CD") if c != g[i][j]) for j in range(m)) for i in range(n)])

@trial(2431, "q, then q positions k.", "The digit at each position.", L(4, 5, 10, 15, 190), L(4, 1, 9, 10**18, 987654321987), L(20, *A(20, 1, 5000)))
def _(r):
    o = []
    for k in r.l(r.i()):
        d = 1
        while k > d * 9 * 10 ** (d - 1): k -= d * 9 * 10 ** (d - 1); d += 1
        o.append(str(10 ** (d - 1) + (k - 1) // d)[(k - 1) % d])
    return L(*o)

@trial(1743, "One string of letters A-Z.", "The first valid ordering, or -1.", "BANANAS", "A", "AAB", "AAAB", "ZZZYX", "MISSISSIPPI" * 5)
def _(r):
    c = Counter(r.s()); n = sum(c.values()); o = ""
    if max(c.values()) > (n + 1) // 2: return -1
    while n:
        for k in sorted(c):
            if c[k] and k != o[-1:]:
                c[k] -= 1; n -= 1
                if all(v <= (n // 2 if x == k else (n + 1) // 2) for x, v in c.items()): o += k; break
                c[k] += 1; n += 1
    return o

walk = "RRRRRRD" + "DDDDDLUUUUUL" * 3 + "DDDDD"
@trial(1625, "48 characters: U, D, L, R or ? for an unknown step.", "The number of matching walks.", walk, walk[:22] + "?" * 26, "".join("?" if i % 3 else c for i, c in enumerate(walk)), "R" * 7 + "?" * 41, "?" * 14 + walk[14:])
def _(r):
    s = r.s(); D = dict(U=(-1, 0), D=(1, 0), L=(0, -1), R=(0, 1))
    v = [[y in (0, 8) or x in (0, 8) for x in range(9)] for y in range(9)]
    def go(y, x, i):
        if (y, x) == (7, 1): return int(i == 48)
        if i == 48: return 0
        u, d, l, q = v[y-1][x], v[y+1][x], v[y][x-1], v[y][x+1]
        if (u and d and not l and not q) or (l and q and not u and not d): return 0
        v[y][x] = True; t = 0
        for c in (D if s[i] == "?" else s[i]):
            a, b = y + D[c][0], x + D[c][1]
            if not v[a][b]: t += go(a, b, i + 1)
        v[y][x] = False; return t
    return go(1, 1, 0)

# ---------------------------------------------------------------- Sorting and searching
@trial(1084, "n, m and k, then n wished sizes, then m apartment sizes.", "The number of matches.", L((3, 4, 2), (50, 71, 64), (66, 48, 80, 70)), L((1, 1, 0), (5,), (6,)), L((60, 50, 9), A(60, 1, 500), A(50, 1, 500)))
def _(r):
    n, m, k = r.l(3); a, b = sorted(r.l(n)), sorted(r.l(m)); i = j = c = 0
    while i < n and j < m:
        if b[j] < a[i] - k: j += 1
        elif b[j] > a[i] + k: i += 1
        else: i += 1; j += 1; c += 1
    return c

@trial(1090, "n and the limit x, then n weights.", "The number of gondolas.", L((5, 9), (4, 8, 5, 3, 6)), L((1, 1), (1,)), L((4, 10), (5, 5, 5, 5)), L((80, 100), A(80, 1, 100)))
def _(r):
    n, x = r.l(2); a = deque(sorted(r.l(n))); c = 0
    while a:
        t = a.pop(); c += 1
        if a and a[0] + t <= x: a.popleft()
    return c

@trial(1091, "n and m, then n ticket prices, then m offers.", "The price each customer pays, or -1.", L((4, 3), (9, 4, 6, 4), (5, 3, 20)), L((1, 2), (7,), (7, 7)), L((50, 60), A(50, 1, 99), A(60, 1, 99)))
def _(r):
    n, m = r.l(2); h = sorted(r.l(n)); o = []
    for t in r.l(m):
        i = bisect_right(h, t); o.append(h.pop(i - 1) if i else -1)
    return L(*o)

def spans(n, hi):
    x = R.sample(range(1, hi), 2 * n); return [tuple(sorted(x[2*i:2*i+2])) for i in range(n)]
@trial(1619, "n, then n lines with arrival and leaving times.", "The largest crowd.", L(4, (1, 9), (2, 4), (3, 6), (7, 8)), L(1, (1, 2)), L(60, *spans(60, 500)))
def _(r): v = r.p(r.i()); return max(sum(a <= t < b for a, b in v) for t, _ in v)

@trial(1629, "n, then n lines with start and end times.", "The most films you can see.", L(4, (1, 4), (4, 6), (2, 5), (6, 9)), L(1, (3, 4)), L(60, *spans(60, 400)))
def _(r):
    e = c = 0
    for b, a in sorted((b, a) for a, b in r.p(r.i())):
        if a >= e: e = b; c += 1
    return c

@trial(1074, ARR + ": the lengths.", "The lowest total cost.", L(5, (4, 1, 6, 2, 9)), L(1, (8,)), L(4, (10**9, 1, 10**9, 1)), L(70, A(70, 1, 10**9)))
def _(r): a = sorted(r.l(r.i())); return sum(abs(x - a[len(a) // 2]) for x in a)

def least(z):
    s = 1
    for x in sorted(z):
        if x > s: break
        s += x
    return s
trial(2183, ARR + ": the coin values.", "The smallest impossible sum.", L(5, (1, 4, 2, 13, 1)), L(1, (2,)), L(1, (1,)), L(40, A(40, 1, 60)), L(30, [2**i for i in range(30)]))(lambda r: least(r.l(r.i())))

def rounds(a):
    pos = {x: i for i, x in enumerate(a)}; return 1 + sum(pos[x] > pos[x + 1] for x in range(1, len(a)))
trial(2216, "n, then a permutation of 1..n.", "The number of rounds.", L(6, (3, 1, 5, 2, 6, 4)), L(1, (1,)), L(5, (5, 4, 3, 2, 1)), L(80, perm(80)))(lambda r: rounds(r.l(r.i())))

@trial(2217, "n and m, then a permutation, then m lines with two positions to swap.", "The number of rounds after each swap.", L((4, 3), (2, 4, 1, 3), (1, 3), (2, 4), (1, 2)), L((2, 2), (1, 2), (1, 1), (1, 2)), L((40, 30), perm(40), *[A(2, 1, 40) for _ in range(30)]))
def _(r):
    n, m = r.l(2); a = r.l(n); o = []
    for i, j in r.p(m): a[i-1], a[j-1] = a[j-1], a[i-1]; o.append(rounds(a))
    return L(*o)

def distinct_runs(a):
    last, s = {}, 0
    for i, x in enumerate(a): s = max(s, last.get(x, -1) + 1); last[x] = i; yield i - s + 1
trial(1141, ARR + ": the song ids.", "The longest stretch without repeats.", L(7, (4, 7, 4, 9, 2, 7, 9)), L(1, (5,)), L(4, (3, 3, 3, 3)), L(90, A(90, 1, 25)))(lambda r: max(distinct_runs(r.l(r.i()))))

@trial(1073, ARR + ": the cube sizes in order.", "The fewest towers.", L(6, (5, 3, 4, 2, 6, 1)), L(1, (9,)), L(4, (2, 2, 2, 2)), L(90, A(90, 1, 200)))
def _(r):
    t = []
    for x in r.l(r.i()): i = bisect_right(t, x); t[i:i+1] = [x]
    return len(t)

@trial(1163, "Street length x and n, then n light positions.", "The longest gap after each light.", L((10, 3), (4, 8, 2)), L((2, 1), (1,)), L((1000, 50), R.sample(range(1, 1000), 50)))
def _(r):
    x, n = r.l(2); s = [0, x]; o = []
    for p in r.l(n): s = sorted(s + [p]); o.append(max(b - a for a, b in zip(s, s[1:])))
    return J(o)

trial(3420, ARR + ".", "The number of subarrays without repeats.", L(5, (1, 3, 1, 2, 2)), L(1, (7,)), L(80, A(80, 1, 20)))(lambda r: sum(distinct_runs(r.l(r.i()))))
trial(3421, ARR + ".", "The count modulo 10^9+7.", L(4, (5, 2, 5, 8)), L(1, (3,)), L(90, A(90, 1, 40)))(lambda r: (reduce(lambda p, c: p * (c + 1), Counter(r.l(r.i())).values(), 1) - 1) % P)

def josephus(n, k):
    a, i, o = list(range(1, n + 1)), 0, []
    while a: i = (i + k) % len(a); o.append(a.pop(i))
    return o
trial(2162, "One integer n.", "The leaving order.", 9, 1, 2, 100)(lambda r: J(josephus(r.i(), 1)))
trial(2163, "n and k.", "The leaving order.", "6 3", "1 0", "5 0", "80 1000000000")(lambda r: J(josephus(*r.l(2))))

nest60 = R.sample(sorted({tuple(sorted(R.sample(range(1, 80), 2))) for _ in range(60)}), 55)
def nested(v): return [[sum(a <= c and d <= b for c, d in v) - 1 for a, b in v], [sum(c <= a and b <= d for c, d in v) - 1 for a, b in v]]
for tid, cap, w in ((2168, 1, "Two lines of 0 or 1: contains another, then is contained."), (2169, 999, "Two lines of counts: ranges contained, then ranges containing.")):
    trial(tid, "n, then n lines with the ends of each range.", w, L(4, (2, 9), (3, 5), (1, 9), (4, 11)), L(1, (1, 2)), L(55, *nest60))(lambda r, cap=cap: L(*[[min(x, cap) for x in side] for side in nested(r.p(r.i()))]))

@trial(1164, "n, then n lines with arrival and departure days.", "The number of rooms, then the room given to each guest.", L(4, (1, 3), (2, 5), (4, 6), (3, 3)), L(1, (1, 1)), L(2, (1, 2), (2, 3)), L(50, *[rng(70) for _ in range(50)]))
def _(r):
    v = r.p(r.i()); o = [0] * len(v); busy = []; free = []; k = 0
    for i in sorted(range(len(v)), key=lambda i: v[i]):
        while busy and busy[0][0] < v[i][0]: free.append(heapq.heappop(busy)[1])
        if free: o[i] = free.pop()
        else: k += 1; o[i] = k
        heapq.heappush(busy, (v[i][1], o[i]))
    return L(k, o)

@trial(1620, "n and t, then the seconds each machine needs per product.", "The earliest finishing time.", L((3, 8), (4, 2, 7)), L((1, 1), (10**9,)), L((2, 10**9), (10**9, 10**9)), L((40, 12345), A(40, 1, 999)))
def _(r):
    n, t = r.l(2); a = r.l(n); lo, hi = 0, min(a) * t
    while lo < hi:
        m = (lo + hi) // 2
        if sum(m // x for x in a) >= t: hi = m
        else: lo = m + 1
    return lo

@trial(1630, "n, then n lines with duration and deadline.", "The best total reward.", L(3, (4, 9), (2, 5), (7, 10)), L(1, (10, 1)), L(60, *[A(2, 1, 10**6) for _ in range(60)]))
def _(r):
    t = s = 0
    for a, d in sorted(r.p(r.i())): t += a; s += d - t
    return s

@trial(1631, ARR + ": the reading times.", "The shortest total time.", L(4, (3, 1, 5, 2)), L(1, (6,)), L(3, (10, 2, 1)), L(60, A(60, 1, 10**9)))
def _(r): a = r.l(r.i()); return max(sum(a), 2 * max(a))

def ksum(k):
    def f(r):
        n, x = r.l(2); a = r.l(n)
        return next((J(i + 1 for i in c) for c in itertools.combinations(range(n), k) if sum(a[i] for i in c) == x), "IMPOSSIBLE")
    return f
trial(1641, "n and x, then n integers.", "Three positions, or IMPOSSIBLE.", L((5, 12), (3, 8, 1, 4, 5)), L((2, 5), (2, 3)), L((3, 6), (2, 2, 2)), L((40, 900), A(40, 1, 600)), L((30, 1), A(30, 1, 9)))(ksum(3))
trial(1642, "n and x, then n integers.", "Four positions, or IMPOSSIBLE.", L((6, 20), (3, 8, 1, 4, 5, 9)), L((3, 6), (2, 2, 2)), L((4, 8), (2, 2, 2, 2)), L((30, 1200), A(30, 1, 600)), L((20, 3), A(20, 1, 9)))(ksum(4))

@trial(1645, ARR + ".", "For each position, the nearest smaller position before it, or 0.", L(6, (4, 2, 6, 5, 5, 1)), L(1, (1,)), L(80, A(80, 1, 60)))
def _(r): a = r.l(r.i()); return J(next((j + 1 for j in range(i - 1, -1, -1) if a[j] < a[i]), 0) for i in range(len(a)))

def subs(a):
    for i in range(len(a)): yield from itertools.accumulate(a[i:])
def count_sum(r): n, x = r.l(2); return sum(s == x for s in subs(r.l(n)))
trial(1660, "n and x, then n positive integers.", "The number of subarrays.", L((5, 6), (1, 5, 1, 2, 3)), L((1, 2), (1,)), L((90, 30), A(90, 1, 12)))(count_sum)
trial(1661, "n and x, then n integers.", "The number of subarrays.", L((5, 4), (3, -1, 2, 4, -4)), L((3, 0), (0, 0, 0)), L((90, 5), A(90, -9, 9)))(count_sum)

@trial(1662, ARR + ".", "The number of subarrays with a sum divisible by n.", L(4, (2, -2, 5, 3)), L(1, (-7,)), L(80, A(80, -10**9, 10**9)), L(12, A(12, -9, 9)))
def _(r): n = r.i(); return sum(s % n == 0 for s in subs(r.l(n)))

@trial(2428, "n and k, then n integers.", "The number of subarrays.", L((5, 2), (4, 1, 4, 3, 3)), L((1, 1), (5,)), L((80, 6), A(80, 1, 15)))
def _(r): n, k = r.l(2); a = r.l(n); return sum(len(set(a[i:j])) <= k for i in range(n) for j in range(i + 1, n + 1))

@trial(1085, "n and k, then n positive integers.", "The smallest possible largest sum.", L((6, 3), (4, 2, 7, 1, 3, 5)), L((1, 1), (9,)), L((4, 4), (3, 8, 2, 5)), L((60, 9), A(60, 1, 10**9)))
def _(r):
    n, k = r.l(2); a = r.l(n); lo, hi = max(a), sum(a)
    while lo < hi:
        m = (lo + hi) // 2; c, s = 1, 0
        for x in a:
            if s + x > m: c += 1; s = 0
            s += x
        if c <= k: hi = m
        else: lo = m + 1
    return lo

@trial(1632, "n and k, then n lines with start and end times.", "The most films seen in total.", L((4, 2), (1, 5), (2, 4), (3, 7), (5, 8)), L((1, 1), (1, 2)), L((60, 4), *spans(60, 300)))
def _(r):
    n, k = r.l(2); e = [0] * k; c = 0
    for b, a in sorted((b, a) for a, b in r.p(n)):
        i = bisect_right(e, a)
        if i: e.pop(i - 1); e = sorted(e + [b]); c += 1
    return c

@trial(1644, "n and the length bounds a and b, then n integers.", "The best sum.", L((6, 2, 3), (4, -6, 5, 1, -2, 3)), L((1, 1, 1), (-5,)), L((5, 5, 5), (1, 1, -9, 1, 1)), L((70, 5, 20), A(70, -10**9, 10**9)))
def _(r): n, a, b = r.l(3); x = r.l(n); return max(sum(x[i:i+k]) for k in range(a, b + 1) for i in range(n - k + 1))

# ---------------------------------------------------------------- Sliding window
def windows(a, k): return (a[i:i+k] for i in range(len(a) - k + 1))
GEN = "n and k, then x, a, b and c. The array starts at x and each next value is (a * previous + b) mod c."
for tid, f, w in ((3220, sum, "sums"), (3221, min, "minimums"), (3426, lambda z: reduce(xor, z), "xors"), (3405, lambda z: reduce(or_, z), "ors")):
    def g(r, f=f):
        n, k, x, a, b, c = r.l(6); v = [x]
        for _ in range(n - 1): v.append((a * v[-1] + b) % c)
        return reduce(xor, map(f, windows(v, k)))
    trial(tid, GEN, f"The xor of all window {w}.", L((7, 3), (2, 5, 3, 17)), L((1, 1), (9, 1, 1, 10)), L((5, 5), (1, 2, 3, 100)), L((3000, 40), (123456, 654321, 777, 10**9)))(g)

def slide(tid, w, f, lo=1):
    def g(r): n, k = r.l(2); return J(map(f, windows(r.l(n), k)))
    trial(tid, "n and k, then n integers.", w, L((7, 3), (3, 1, 3, 2, 5, 5, 2)), L((1, 1), (4,)), L((5, 5), (2, 9, 2, 9, 1)), L((60, 8), A(60, lo, 12)), L((50, 7), A(50, lo, 10**9)))(g)
slide(3222, "The distinct count in each window.", lambda z: len(set(z)))
slide(3224, "The mode of each window; on ties, the smallest.", lambda z: min(z, key=lambda x: (-z.count(x), x)))
slide(3219, "The mex of each window.", lambda z: next(i for i in range(len(z) + 1) if i not in z), 0)
slide(1076, "The median of each window; for even k, the lower middle.", lambda z: sorted(z)[(len(z) - 1) // 2])
slide(1077, "The lowest cost for each window.", lambda z: sum(abs(x - sorted(z)[len(z) // 2]) for x in z))
slide(3223, "The inversions in each window.", lambda z: sum(z[i] > z[j] for i in range(len(z)) for j in range(i + 1, len(z))))
slide(3227, "The largest poster area for each window.", lambda z: max(min(z[i:j]) * (j - i) for i in range(len(z)) for j in range(i + 1, len(z) + 1)))

# ---------------------------------------------------------------- Dynamic programming
def coins(tid, w, ordered):
    def g(r):
        n, x = r.l(2); c = r.l(n); d = [1] + [0] * x
        if ordered:
            for s in range(1, x + 1): d[s] = sum(d[s - k] for k in c if k <= s) % P
        else:
            for k in c:
                for s in range(k, x + 1): d[s] = (d[s] + d[s - k]) % P
        return d[x]
    trial(tid, "n and x, then n coin values.", w, L((3, 8), (2, 3, 6)), L((1, 3), (2,)), L((2, 50), (1, 2)), L((12, 4000), R.sample(range(1, 90), 12)))(g)
coins(1635, "The number of ordered ways modulo 10^9+7.", True)
coins(1636, "The number of unordered ways modulo 10^9+7.", False)

@trial(1637, "One integer n.", "The fewest steps.", 34, 1, 10, 99999, 1000000)
def _(r):
    n = r.i(); c = 0
    while n: n -= int(max(str(n))); c += 1
    return c

g20 = ["".join("*" if R.random() < .12 and 0 < i + j < 38 else "." for j in range(20)) for i in range(20)]
@trial(1638, "n, then n lines of n characters: . is free and * is a trap.", "The number of routes modulo 10^9+7.", "3\n...\n.*.\n...", "1\n.", "1\n*", "2\n.*\n*.", L(20, *g20))
def _(r):
    n = r.i(); d = [1] + [0] * n
    for row in [r.s() for _ in range(n)]:
        for j in range(n): d[j] = 0 if row[j] == "*" else (d[j] + (d[j - 1] if j else 0)) % P
    return d[n - 1]

@trial(1158, "n and the budget x, then n prices, then n page counts.", "The most pages.", L((4, 11), (5, 4, 6, 3), (8, 6, 11, 4)), L((1, 1), (2,), (9,)), L((30, 700), A(30, 1, 120), A(30, 1, 1000)))
def _(r):
    n, x = r.l(2); h, s = r.l(n), r.l(n); d = [0] * (x + 1)
    for a, b in zip(h, s):
        for t in range(x, a - 1, -1): d[t] = max(d[t], d[t - a] + b)
    return d[x]

@trial(1746, "n and the upper bound m, then n values where 0 is unknown.", "The number of arrays modulo 10^9+7.", L((4, 4), (0, 3, 0, 2)), L((1, 9), (0,)), L((2, 5), (1, 4)), L((60, 40), [0] * 25 + [20] + [0] * 34))
def _(r):
    n, m = r.l(2); a = r.l(n); d = [0] + [int(a[0] in (0, v)) for v in range(1, m + 1)] + [0]
    for x in a[1:]: d = [0] + [(d[v-1] + d[v] + d[v+1]) % P if x in (0, v) else 0 for v in range(1, m + 1)] + [0]
    return sum(d) % P

@trial(2413, "t, then t heights.", "The number of towers modulo 10^9+7 for each.", L(3, 1, 3, 5), L(3, 2, 100, 99999))
def _(r):
    o = []
    for n in r.l(r.i()):
        a = b = 1
        for _ in range(n - 1): a, b = (2 * a + b) % P, (4 * b + a) % P
        o.append((a + b) % P)
    return L(*o)

@trial(1639, "Two words, one per line.", "The edit distance.", "LANTERN\nLATENT", "A\nA", "A\nBCD", letters(1, 60, "ABC") + "\n" + letters(1, 50, "ABC"))
def _(r):
    a, b = r.s(), r.s(); d = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        e = [i]
        for j, y in enumerate(b, 1): e.append(min(e[-1] + 1, d[j] + 1, d[j - 1] + (x != y)))
        d = e
    return d[-1]

@trial(3403, "n and m, then the two arrays.", "The length, then one such sequence.", L((5, 4), (2, 7, 3, 7, 5), (7, 3, 5, 2)), L((1, 1), (1,), (2,)), L((40, 45), A(40, 1, 8), A(45, 1, 8)))
def _(r):
    n, m = r.l(2); a, b = r.l(n), r.l(m); d = [[()] * (m + 1) for _ in range(n + 1)]
    for i in range(n):
        for j in range(m): d[i+1][j+1] = d[i][j] + (a[i],) if a[i] == b[j] else max(d[i][j+1], d[i+1][j], key=len)
    return L(len(d[n][m]), d[n][m])

@trial(1744, "The sides a and b.", "The fewest cuts.", "4 7", "1 1", "1 30", "56 91", "60 47")
def _(r):
    a, b = r.l(2); d = [[0] * (b + 1) for _ in range(a + 1)]
    for i in range(1, a + 1):
        for j in range(1, b + 1):
            if i != j: d[i][j] = 1 + min([d[k][j] + d[i-k][j] for k in range(1, i)] + [d[i][k] + d[i][j-k] for k in range(1, j)])
    return d[a][b]

@trial(3359, "n, then n lines of n letters.", "The first string in alphabetical order.", "3\nCAB\nABA\nBAC", "1\nQ", "16\n" + letters(16, 16, "ABC"), "5\n" + "\n".join(["AAAAA"] * 5))
def _(r):
    n = r.i(); g = [r.s() for _ in range(n)]; f = {(0, 0)}; o = g[0][0]
    for _ in range(2 * n - 2):
        f = {q for y, x in f for q in ((y + 1, x), (y, x + 1)) if max(q) < n}; c = min(g[y][x] for y, x in f)
        f = {q for q in f if g[q[0]][q[1]] == c}; o += c
    return o

@trial(1745, ARR + ": the coin values.", "How many sums there are, then the sums in order.", L(3, (3, 5, 3)), L(1, (8,)), L(12, A(12, 1, 9)))
def _(r):
    s = {0}
    for x in r.l(r.i()): s |= {y + x for y in s}
    return L(len(s) - 1, sorted(s)[1:])

@trial(1097, ARR + ".", "The first player's best score.", L(4, (3, 8, 2, 5)), L(1, (-4,)), L(60, A(60, -10**9, 10**9)))
def _(r):
    n = r.i(); a = r.l(n); d = a[:]
    for k in range(1, n): d = [max(a[i] - d[i + 1], a[i + k] - d[i]) for i in range(n - k)]
    return (sum(a) + d[0]) // 2

@trial(1093, "One integer n.", "The number of splits modulo 10^9+7.", 8, 1, 3, 5, 300)
def _(r):
    n = r.i(); t = n * (n + 1) // 2
    if t % 2: return 0
    d = [1] + [0] * (t // 2)
    for x in range(1, n):
        for s in range(t // 2, x - 1, -1): d[s] += d[s - x]
    return d[-1] % P

@trial(3314, ARR + ": the heights.", "The most mountains on one route.", L(7, (5, 2, 9, 4, 6, 1, 3)), L(1, (3,)), L(4, (6, 6, 6, 6)), L(60, A(60, 1, 100)))
def _(r):
    n = r.i(); h = r.l(n); d = [1] * n
    for i in sorted(range(n), key=lambda i: h[i]):
        for step in (-1, 1):
            j = i + step
            while 0 <= j < n and h[j] < h[i]: d[i] = max(d[i], d[j] + 1); j += step
    return max(d)

@trial(1145, ARR + ".", "The length.", L(7, (4, 9, 2, 5, 3, 7, 8)), L(1, (1,)), L(4, (5, 5, 5, 5)), L(90, A(90, 1, 10**9)))
def _(r):
    t = []
    for x in r.l(r.i()): i = bisect_left(t, x); t[i:i+1] = [x]
    return len(t)

@trial(1140, "n, then n lines with first day, last day and reward.", "The greatest total reward.", L(4, (1, 3, 5), (3, 6, 9), (4, 5, 6), (6, 8, 4)), L(1, (1, 1, 10**9)), L(60, *[(*rng(300), R.randint(1, 10**9)) for _ in range(60)]))
def _(r):
    e, d = [0], [0]
    for b, a, p in sorted((b, a, p) for a, b, p in r.p(r.i(), 3)): d.append(max(d[-1], d[bisect_left(e, a) - 1] + p)); e.append(b)
    return d[-1]

@trial(1653, "n and the limit x, then n weights.", "The fewest rides.", L((5, 10), (7, 3, 5, 4, 6)), L((1, 9), (9,)), L((12, 100), A(12, 20, 70)), L((11, 50), A(11, 1, 50)))
def _(r):
    n, x = r.l(2); w = r.l(n); d = [(1, 0)]
    for s in range(1, 2**n):
        o = []
        for i in range(n):
            if s >> i & 1: k, t = d[s ^ 1 << i]; o.append((k, t + w[i]) if t + w[i] <= x else (k + 1, w[i]))
        d.append(min(o))
    return d[-1][0]

@trial(2181, "The board size n and m.", "The number of tilings modulo 10^9+7.", "4 5", "1 1", "3 3", "1 2", "8 9", "10 30")
def _(r):
    n, m = r.l(2); d = {0: 1}
    for _ in range(m):
        for i in range(n):
            e = defaultdict(int)
            for s, c in d.items():
                if s >> i & 1: e[s ^ 1 << i] += c
                else:
                    e[s | 1 << i] += c
                    if i + 1 < n and not s >> (i + 1) & 1: e[s | 1 << (i + 1)] += c
            d = e
    return d[0] % P

@trial(2220, "The bounds a and b.", "How many valid integers lie between them.", "95 130", "0 0", "11 11", "0 1000000000000000000", "123456 98765432")
def _(r):
    def f(n):
        if n < 0: return 0
        s = str(n); c = 1 + sum(9**k for k in range(1, len(s))); prev = ""
        for i, x in enumerate(s):
            c += sum(str(d) != prev for d in range(i == 0, int(x))) * 9 ** (len(s) - i - 1)
            if x == prev: return c
            prev = x
        return c + (n > 0)
    a, b = r.l(2); return f(b) - f(a - 1)

@trial(1748, ARR + ".", "The count modulo 10^9+7.", L(4, (3, 1, 4, 4)), L(1, (8,)), L(80, A(80, 1, 10**9)))
def _(r):
    a = r.l(r.i()); d = []
    for i, x in enumerate(a): d.append(1 + sum(d[j] for j in range(i) if a[j] < x))
    return sum(d) % P

# ---------------------------------------------------------------- Graphs
UG = "n and m, then m lines with the two ends of each connection."
@trial(1666, UG, "How many roads to add, then each road.", L((5, 2), (1, 2), (4, 5)), L((1, 0)), L((3, 2), (1, 2), (2, 3)), L((40, 22), *edges(40, 22)))
def _(r):
    n, m = r.l(2); g = adj(n, r.p(m)); seen = set(); heads = []
    for v in range(1, n + 1):
        if v not in seen: heads.append(v); seen |= set(bfs(g, v))
    return L(len(heads) - 1, *zip(heads, heads[1:]))

def route(g, s, t):
    par = {s: 0}; q = deque([s])
    while q:
        u = q.popleft()
        for v in g[u]:
            if v not in par: par[v] = u; q.append(v)
    if t not in par: return None
    o = [t]
    while par[o[-1]]: o.append(par[o[-1]])
    return o[::-1]
@trial(1667, UG, "The number of computers and the route, or IMPOSSIBLE.", L((5, 5), (1, 2), (2, 3), (3, 5), (1, 4), (4, 5)), L((2, 0)), L((40, 60), *edges(40, 60)))
def _(r): n, m = r.l(2); o = route(adj(n, r.p(m)), 1, n); return L(len(o), o) if o else "IMPOSSIBLE"

bip = [(a, b) for a, b in edges(30, 90) if (a + b) % 2]
@trial(1668, UG, "A team, 1 or 2, for each pupil, or IMPOSSIBLE.", L((4, 3), (1, 2), (2, 3), (1, 4)), L((3, 3), (1, 2), (2, 3), (1, 3)), L((1, 0)), L((30, len(bip)), *bip))
def _(r):
    n, m = r.l(2); es = r.p(m); g = adj(n, es); c = {}
    for v in range(1, n + 1):
        if v not in c: c.update({u: d % 2 + 1 for u, d in bfs(g, v).items()})
    return "IMPOSSIBLE" if any(c[a] == c[b] for a, b in es) else J(c[v] for v in range(1, n + 1))

@trial(1669, UG, "The number of cities and the round trip, or IMPOSSIBLE.", L((5, 5), (1, 2), (2, 3), (3, 4), (4, 2), (4, 5)), L((4, 3), (1, 2), (2, 3), (3, 4)), L((30, 40), *edges(30, 40)))
def _(r):
    n, m = r.l(2); es = r.p(m)
    for i, (a, b) in enumerate(es):
        o = route(adj(n, es[:i] + es[i+1:]), a, b)
        if o: return L(len(o) + 1, o + [a])
    return "IMPOSSIBLE"

DG = "n and m, then m one-way lines a b."
@trial(1678, DG, "The number of cities and the round trip, or IMPOSSIBLE.", L((4, 5), (1, 2), (2, 3), (3, 1), (3, 4), (1, 4)), L((3, 2), (1, 2), (1, 3)), L((20, 45), *[e[:2] for e in edges(20, 45, 1)]))
def _(r):
    n, m = r.l(2); es = r.p(m); g = adj(n, es, True)
    for a, b in es:
        o = route(g, b, a)
        if o: return L(len(o) + 1, [a] + o)
    return "IMPOSSIBLE"

@trial(1679, DG + " Course a comes before b.", "A valid order, or IMPOSSIBLE.", L((5, 4), (1, 3), (2, 3), (3, 5), (4, 5)), L((2, 2), (1, 2), (2, 1)), L((3, 0)), L((40, 70), *edges(40, 70, 0, True)))
def _(r):
    n, m = r.l(2); g = adj(n, r.p(m), True); deg = Counter(v for u in g for v in u); q = deque(v for v in range(1, n + 1) if not deg[v]); o = []
    while q:
        u = q.popleft(); o.append(u)
        for v in g[u]:
            deg[v] -= 1
            if not deg[v]: q.append(v)
    return J(o) if len(o) == n else "IMPOSSIBLE"

WG = "n and m, then m one-way lines with a, b and the length c."
def dist(n, es, s):
    g = defaultdict(list); d = [inf] * (n + 1); d[s] = 0; h = [(0, s)]
    for a, b, c in es: g[a].append((b, c))
    while h:
        x, u = heapq.heappop(h)
        if x == d[u]:
            for v, c in g[u]:
                if x + c < d[v]: d[v] = x + c; heapq.heappush(h, (d[v], v))
    return d
@trial(1672, "n, m and q, then m two-way roads with lengths, then q pairs of cities.", "Each shortest distance, or -1.", L((4, 3, 3), (1, 2, 5), (2, 3, 4), (1, 3, 12), (1, 3), (4, 1), (2, 2)), L((20, 30, 25), *[(*e, R.randint(1, 10**9)) for e in edges(20, 30)], *[A(2, 1, 20) for _ in range(25)]))
def _(r):
    n, m, q = r.l(3); es = r.p(m, 3); es += [(b, a, c) for a, b, c in es]; d = {v: dist(n, es, v) for v in range(1, n + 1)}
    return L(*[d[a][b] if d[a][b] < inf else -1 for a, b in r.p(q)])

chain = [(i, i + 1, R.randint(1, 10**9)) for i in range(1, 25)]
@trial(1673, "n and m, then m one-way tunnels with a, b and the score x.", "The best score, or -1 if it is unlimited.", L((4, 4), (1, 2, 5), (2, 4, -3), (1, 3, 2), (3, 4, 6)), L((3, 3), (1, 2, 4), (2, 1, 1), (2, 3, 1)), L((4, 4), (1, 4, 7), (1, 2, 1), (2, 3, 5), (3, 2, 5)), L((25, 64), *chain, *[(a, b, R.randint(-10**9, 10**9)) for a, b in edges(25, 40, 0, True)]))
def _(r):
    n, m = r.l(2); es = r.p(m, 3); d = [-inf] * (n + 1); d[1] = 0; ok = bfs(adj(n, [(b, a) for a, b, _ in es], True), n); es = [e for e in es if e[1] in ok]
    for i in range(n):
        for a, b, x in es:
            if d[a] + x > d[b]:
                if i == n - 1: return -1
                d[b] = d[a] + x
    return d[n]

wg = chain + edges(25, 60, 10**9)
@trial(1195, WG, "The cheapest price with one coupon.", L((3, 4), (1, 2, 4), (2, 3, 9), (1, 3, 11), (2, 1, 5)), L((2, 1), (1, 2, 7)), L((25, len(wg)), *wg))
def _(r): n, m = r.l(2); es = r.p(m, 3); a = dist(n, es, 1); b = dist(n, [(y, x, c) for x, y, c in es], n); return min(a[x] + c // 2 + b[y] for x, y, c in es)

wg2 = [(i, i + 1, R.randint(1, 50)) for i in range(1, 12)] + edges(12, 30, 90)
@trial(1196, "n, m and k, then m one-way lines with a, b and the price c.", "The k lowest prices in order.", L((4, 6, 3), (1, 2, 1), (1, 3, 3), (2, 3, 2), (2, 4, 6), (3, 2, 8), (3, 4, 1)), L((2, 2, 2), (1, 2, 5), (1, 2, 5)), L((12, len(wg2), 9), *wg2))
def _(r):
    n, m, k = r.l(3); g = defaultdict(list); seen = Counter(); h = [(0, 1)]; o = []
    for a, b, c in r.p(m, 3): g[a].append((b, c))
    while len(o) < k:
        x, u = heapq.heappop(h); seen[u] += 1
        if u == n: o.append(x)
        if seen[u] <= k:
            for v, c in g[u]: heapq.heappush(h, (x + c, v))
    return J(o)

@trial(1681, DG + " There are no cycles.", "The number of routes modulo 10^9+7.", L((4, 5), (1, 2), (1, 3), (2, 4), (3, 4), (1, 4)), L((2, 0)), L((30, 200), *edges(30, 200, 0, True)))
def _(r):
    n, m = r.l(2); g = adj(n, r.p(m), True)
    @lru_cache(None)
    def f(u): return 1 if u == n else sum(map(f, g[u])) % P
    return f(1)

wg3 = [(i, i + 1, 2) for i in range(1, 15)] + edges(15, 60, 4)
@trial(1202, WG, "The lowest price, the number of such routes modulo 10^9+7, and their fewest and most flights.", L((4, 5), (1, 4, 6), (1, 2, 3), (2, 4, 3), (1, 3, 2), (3, 4, 5)), L((2, 1), (1, 2, 1)), L((15, len(wg3)), *wg3))
def _(r):
    n, m = r.l(2); es = r.p(m, 3); d = dist(n, es, 1); f = {1: (1, 0, 0)}
    for v in sorted((v for v in range(2, n + 1) if d[v] < inf), key=lambda v: d[v]):
        q = [f[a] for a, b, c in es if b == v and d[a] + c == d[v]]; f[v] = (sum(x[0] for x in q), 1 + min(x[1] for x in q), 1 + max(x[2] for x in q))
    c, lo, hi = f[n]; return J((d[n], c % P, lo, hi))

tele = A(30, 1, 30)
def trail(t, x):
    o = []
    while x not in o: o.append(x); x = t[x - 1]
    return o, o.index(x)
@trial(1750, "n and q, then each planet's destination, then q lines with a planet and k.", "The planet reached.", L((4, 3), (2, 3, 1, 3), (1, 2), (4, 1), (4, 100)), L((1, 1), (1,), (1, 10**9)), L((30, 25), tele, *[(R.randint(1, 30), R.randint(0, 10**9)) for _ in range(25)]))
def _(r):
    n, q = r.l(2); t = r.l(n); res = []
    for x, k in r.p(q): o, s = trail(t, x); res.append(o[k] if k < len(o) else o[s + (k - s) % (len(o) - s)])
    return L(*res)

@trial(1160, "n and q, then each planet's destination, then q pairs a b.", "The fewest teleports, or -1.", L((5, 3), (2, 3, 2, 3, 1), (1, 3), (3, 1), (5, 5)), L((30, 40), tele, *[A(2, 1, 30) for _ in range(40)]))
def _(r):
    n, q = r.l(2); t = r.l(n); res = []
    for a, b in r.p(q): o, _ = trail(t, a); res.append(o.index(b) if b in o else -1)
    return L(*res)

trial(1751, "n, then each planet's destination.", "The number of teleports from each planet.", L(5, (2, 3, 2, 1, 5)), L(1, (1,)), L(30, tele))(lambda r: (lambda t: J(len(trail(t, x)[0]) for x in range(1, len(t) + 1)))(r.l(r.i())))

def dsu(n):
    p = list(range(n + 1))
    def f(x):
        while p[x] != x: p[x] = p[p[x]]; x = p[x]
        return x
    def u(a, b): a, b = f(a), f(b); p[a] = b; return a != b
    return f, u
@trial(1675, "n and m, then m roads with a, b and the repair cost c.", "The lowest total cost, or IMPOSSIBLE.", L((4, 5), (1, 2, 4), (2, 3, 1), (1, 3, 2), (3, 4, 7), (2, 4, 6)), L((3, 1), (1, 2, 5)), L((1, 0)), L((30, 90), *[(*e, R.randint(1, 10**9)) for e in edges(30, 90)]))
def _(r):
    n, m = r.l(2); f, u = dsu(n); used = [c for c, a, b in sorted((c, a, b) for a, b, c in r.p(m, 3)) if u(a, b)]
    return sum(used) if len(used) == n - 1 else "IMPOSSIBLE"

@trial(1676, "n and m, then m roads in building order.", "Components and largest size after each road.", L((5, 3), (1, 2), (4, 5), (2, 4)), L((2, 1), (1, 2)), L((40, 35), *R.sample(edges(40, 35), 35)))
def _(r):
    n, m = r.l(2); f, u = dsu(n); o = []
    for a, b in r.p(m): u(a, b); c = Counter(map(f, range(1, n + 1))); o.append((len(c), max(c.values())))
    return L(*o)

@trial(1686, "n and m, then the coins in each room, then m one-way tunnels.", "The most coins.", L((4, 4), (3, 5, 1, 9), (1, 2), (2, 1), (1, 3), (3, 4)), L((1, 0), (7,)), L((25, 45), A(25, 1, 10**9), *[e[:2] for e in edges(25, 45, 1)]))
def _(r):
    n, m = r.l(2); k = [0] + r.l(n); g = adj(n, r.p(m), True); reach = [set()] + [set(bfs(g, v)) for v in range(1, n + 1)]
    @lru_cache(None)
    def f(u):
        comp = {v for v in reach[u] if u in reach[v]}
        return sum(k[v] for v in comp) + max((f(v) for v in reach[u] - comp), default=0)
    return max(f(v) for v in range(1, n + 1))

@trial(1690, DG, "The number of routes modulo 10^9+7.", L((4, 6), (1, 2), (1, 3), (2, 3), (3, 2), (2, 4), (3, 4)), L((2, 1), (1, 2)), L((3, 1), (1, 2)), L((11, 85), *[e[:2] for e in edges(11, 85, 1)]))
def _(r):
    n, m = r.l(2); d = {(1, 1): 1}; g = adj(n, r.p(m), True)
    for _ in range(n - 1):
        e = defaultdict(int)
        for (s, u), c in d.items():
            for v in g[u]:
                if not s >> (v - 1) & 1 and (v != n or s.bit_count() == n - 1): e[s | 1 << (v - 1), v] += c
        d = e
    return sum(c for (s, u), c in d.items() if u == n) % P

@trial(1694, "n and m, then m one-way lines with a, b and the speed c.", "The greatest total rate.", L((4, 5), (1, 2, 5), (1, 3, 4), (2, 3, 2), (2, 4, 3), (3, 4, 9)), L((3, 1), (1, 2, 8)), L((20, 80), *edges(20, 80, 10**9)))
def _(r):
    n, m = r.l(2); c = defaultdict(int); t = 0
    for a, b, x in r.p(m, 3): c[a, b] += x
    while True:
        o = route([[v for v in range(1, n + 1) if c[u, v] > 0] for u in range(n + 1)], 1, n)
        if not o: return t
        f = min(c[e] for e in zip(o, o[1:])); t += f
        for a, b in zip(o, o[1:]): c[a, b] -= f; c[b, a] += f

# ---------------------------------------------------------------- Range queries
def static(tid, w, f, small, lo=1, hi=10**9):
    def g(r): n, q = r.l(2); a = r.l(n); return L(*[f(a[x-1:y]) for x, y in r.p(q)])
    trial(tid, "n and q, then n integers, then q lines with a and b.", w, L((6, 3), small, (1, 6), (2, 4), (5, 5)), L((1, 1), (lo,), (1, 1)), L((60, 40), A(60, lo, hi), *[rng(60) for _ in range(40)]))(g)
def best(a):
    m = c = 0
    for x in a: c = max(0, c + x); m = max(m, c)
    return m
static(1647, "The minimum of each range.", min, (5, 3, 8, 4, 9, 2))
static(1650, "The xor of each range.", lambda z: reduce(xor, z), (5, 3, 8, 4, 9, 2))
static(3304, "The number of visible buildings in each range.", lambda z: len(set(itertools.accumulate(z, max))), (3, 1, 4, 4, 2, 6))
static(3226, "The best subarray sum in each range; empty counts as 0.", best, (3, -5, 4, 1, -2, 6), -10**9)
static(1734, "The distinct count in each range.", lambda z: len(set(z)), (3, 2, 3, 1, 2, 2), 1, 30)
static(2416, "The cost of fixing each range.", lambda z: sum(itertools.accumulate(z, max)) - sum(z), (3, 1, 4, 2, 2, 6))
static(2184, "The smallest impossible sum for each range.", least, (2, 1, 1, 6, 3, 9), 1, 40)

def dynamic(tid, given, w, small, big, ops):
    def g(r):
        n, q = r.l(2); a = r.l(n); o = []
        for _ in range(q):
            arity, f = ops[r.i()]; v = f(a, *r.l(arity))
            if v is not None: o.append(v)
        return L(*o)
    trial(tid, given, w, small, big)(g)
def setv(a, k, u): a[k - 1] = u
def addr(a, x, y, u):
    for i in range(x - 1, y): a[i] += u
def setr(a, x, y, u): a[x - 1:y] = [u] * (y - x + 1)
def ramp(a, x, y):
    for i in range(x - 1, y): a[i] += i - x + 2
def over(f): return (2, lambda a, x, y: f(a[x - 1:y]))
def coin(): return R.random() < .5
def updates(hi): return [(1, R.randint(1, 50), R.randint(1, hi)) if coin() else (2, *rng(50)) for _ in range(60)]
SMALL = L((5, 4), (4, 2, 7, 1, 3), (2, 1, 4), (1, 2, 9), (2, 2, 3), (2, 5, 5))
SET = "n and q, then n integers, then q lines: 1 k u sets position k, 2 a b asks."
dynamic(1648, SET, "Each range sum.", SMALL, L((50, 60), A(50, 1, 10**9), *updates(10**9)), {1: (2, setv), 2: over(sum)})
dynamic(1649, SET, "Each range minimum.", SMALL, L((50, 60), A(50, 1, 10**9), *updates(10**9)), {1: (2, setv), 2: over(min)})
dynamic(3356, SET, "YES or NO for each question.", SMALL, L((50, 60), A(50, 1, 200), *updates(200)), {1: (2, setv), 2: over(lambda z: "YES" if len(set(z)) == len(z) else "NO")})
dynamic(2166, SET, "The largest prefix sum of each range; empty counts as 0.", L((5, 4), (4, -2, 7, -1, 3), (2, 1, 4), (1, 3, -9), (2, 2, 3), (2, 1, 5)), L((50, 60), A(50, -10**9, 10**9), *updates(10**9)), {1: (2, setv), 2: over(lambda z: max(0, *itertools.accumulate(z)))})
dynamic(1651, "n and q, then n integers, then q lines: 1 a b u adds to a range, 2 k asks.", "Each value asked for.", L((5, 4), (4, 2, 7, 1, 3), (2, 4), (1, 2, 4, 5), (2, 4), (2, 5)), L((50, 60), A(50, 1, 10**9), *[(1, *rng(50), R.randint(1, 10**9)) if coin() else (2, R.randint(1, 50)) for _ in range(60)]), {1: (3, addr), 2: (1, lambda a, k: a[k - 1])})
dynamic(1735, "n and q, then n integers, then q lines: 1 a b x adds, 2 a b x assigns, 3 a b asks.", "Each range sum.", L((5, 5), (4, 2, 7, 1, 3), (3, 1, 4), (1, 2, 4, 5), (3, 1, 5), (2, 1, 3, 2), (3, 1, 5)), L((50, 70), A(50, 1, 10**6), *[(3, *rng(50)) if coin() else (R.randint(1, 2), *rng(50), R.randint(1, 10**6)) for _ in range(70)]), {1: (3, addr), 2: (3, setr), 3: over(sum)})
dynamic(1736, "n and q, then n integers, then q lines: 1 a b adds 1, 2, 3 and so on, 2 a b asks.", "Each range sum.", L((5, 4), (4, 2, 7, 1, 3), (2, 1, 4), (1, 2, 5), (2, 2, 3), (2, 1, 5)), L((50, 70), A(50, 1, 10**6), *[(R.randint(1, 2), *rng(50)) for _ in range(70)]), {1: (2, ramp), 2: over(sum)})
dynamic(2206, "n and q, then n prices, then q lines: 1 k x sets a price, 2 k asks.", "The lowest total for each question.", L((5, 4), (8, 6, 4, 5, 9), (2, 2), (2, 5), (1, 5, 1), (2, 4)), L((50, 60), A(50, 1, 99), *[(1, R.randint(1, 50), R.randint(1, 99)) if coin() else (2, R.randint(1, 50)) for _ in range(60)]), {1: (2, setv), 2: (1, lambda a, k: min(x + abs(i + 1 - k) for i, x in enumerate(a)))})

def forest(n): return ["".join(R.choice("..*") for _ in range(n)) for _ in range(n)]
def rect(n): a, b = rng(n); c, d = rng(n); return a, c, b, d
def trees(g, a, b, c, d): return sum(z[b-1:d].count("*") for z in g[a-1:c])
@trial(1652, "n and q, then n lines of n characters where * is a tree, then q lines y1 x1 y2 x2.", "The trees in each rectangle.", L((3, 2), ".*.", "**.", "..*", (1, 1, 2, 2), (2, 2, 3, 3)), L((1, 1), "*", (1, 1, 1, 1)), L((20, 25), *forest(20), *[rect(20) for _ in range(25)]))
def _(r): n, q = r.l(2); g = [r.s() for _ in range(n)]; return L(*[trees(g, *z) for z in r.p(q, 4)])

@trial(1739, "n and q, then the forest, then q lines: 1 y x toggles a square, 2 y1 x1 y2 x2 asks.", "The trees in each rectangle.", L((3, 4), ".*.", "**.", "..*", (2, 1, 1, 2, 2), (1, 1, 2), (1, 3, 1), (2, 1, 1, 3, 3)), L((18, 50), *forest(18), *[(1, *A(2, 1, 18)) if coin() else (2, *rect(18)) for _ in range(50)]))
def _(r):
    n, q = r.l(2); g = [list(r.s()) for _ in range(n)]; o = []
    for _ in range(q):
        if r.i() == 1: y, x = r.l(2); g[y-1][x-1] = "*" if g[y-1][x-1] == "." else "."
        else: o.append(trees(g, *r.l(4)))
    return L(*o)

@trial(1143, "n and m, then free rooms per hotel, then m group sizes.", "The hotel for each group, or 0.", L((4, 4), (3, 5, 2, 6), (4, 3, 5, 6)), L((1, 1), (1,), (2,)), L((40, 60), A(40, 1, 60), A(60, 1, 40)))
def _(r):
    n, m = r.l(2); h = r.l(n); o = []
    for x in r.l(m):
        i = next((i for i in range(n) if h[i] >= x), -1); o.append(i + 1)
        if i >= 0: h[i] -= x
    return J(o)

@trial(1749, "n, then the list, then n positions to remove.", "The removed values in order.", L(4, (7, 3, 9, 5), (2, 3, 1, 1)), L(1, (8,), (1,)), L(50, A(50, 1, 10**9), [R.randint(1, 50 - i) for i in range(50)]))
def _(r): n = r.i(); a = r.l(n); return J(a.pop(p - 1) for p in r.l(n))

@trial(1144, "n and q, then n salaries, then q lines: ! k x changes one, ? a b asks.", "The employees within each pay range.", L((4, 3), (5, 9, 2, 7), "? 3 8", "! 3 6", "? 6 7"), L((40, 60), A(40, 1, 99), *[f"! {R.randint(1, 40)} {R.randint(1, 99)}" if coin() else "? " + J(rng(99)) for _ in range(60)]))
def _(r):
    n, q = r.l(2); a = r.l(n); o = []
    for _ in range(q):
        c, x, y = r.s(), r.i(), r.i()
        if c == "!": a[x - 1] = y
        else: o.append(sum(x <= z <= y for z in a))
    return L(*o)

@trial(3163, "n and q, then n integers, then q lines a b c d.", "How many positions a..b hold values c..d.", L((5, 2), (4, 1, 6, 3, 4), (1, 4, 3, 6), (2, 5, 1, 1)), L((60, 40), A(60, 1, 99), *[(*rng(60), *rng(99)) for _ in range(40)]))
def _(r): n, q = r.l(2); a = r.l(n); return L(*[sum(c <= x <= d for x in a[i-1:j]) for i, j, c, d in r.p(q, 4)])

@trial(1190, "n and m, then n integers, then m lines k x.", "The best subarray sum after each update; empty counts as 0.", L((5, 3), (2, -4, 3, 1, -2), (2, 5), (3, -9), (1, -1)), L((1, 2), (5,), (1, -5), (1, 3)), L((50, 40), A(50, -10**9, 10**9), *[(R.randint(1, 50), R.randint(-10**9, 10**9)) for _ in range(40)]))
def _(r):
    n, m = r.l(2); a = r.l(n); o = []
    for k, x in r.p(m): a[k - 1] = x; o.append(best(a))
    return L(*o)

def stay(): return tuple(sorted(R.sample(range(1, 200), 2)))
@trial(1664, "n and q, then n films with start and end, then q arrival and leaving times.", "The most complete films for each visit.", L((4, 3), (1, 4), (4, 6), (3, 8), (6, 9), (1, 9), (2, 8), (5, 6)), L((40, 30), *[stay() for _ in range(70)]))
def _(r):
    n, q = r.l(2); v = sorted(r.p(n), key=lambda z: z[1]); o = []
    for s, t in r.p(q):
        c = 0
        for a, b in v:
            if a >= s and b <= t: s = b; c += 1
        o.append(c)
    return L(*o)

def copies():
    k, o = 1, []
    for _ in range(50):
        t, i = R.randint(1, 3), R.randint(1, k)
        k += t == 3
        o.append((1, i, R.randint(1, 30), R.randint(1, 10**9)) if t == 1 else (2, i, *rng(30)) if t == 2 else (3, i))
    return o
@trial(1737, "n and q, then n integers, then q lines: 1 k a x sets, 2 k a b asks for a sum, 3 k copies array k.", "Each range sum.", L((4, 5), (3, 1, 4, 2), (3, 1), (1, 1, 2, 9), (2, 1, 1, 3), (2, 2, 1, 3), (2, 2, 4, 4)), L((30, 50), A(30, 1, 10**9), *copies()))
def _(r):
    n, q = r.l(2); v = [r.l(n)]; o = []
    for _ in range(q):
        t, k = r.l(2)
        if t == 3: v.append(v[k - 1][:]); continue
        a, b = r.l(2)
        if t == 1: v[k-1][a-1] = b
        else: o.append(sum(v[k-1][a-1:b]))
    return L(*o)

# ---------------------------------------------------------------- Trees
TR = "n, then n - 1 lines with the ends of each edge."
t5 = [(1, 2), (1, 3), (3, 4), (3, 5)]; t50 = tree(50)
def alld(n, es): g = adj(n, es); return [bfs(g, v) for v in range(1, n + 1)]
def parents(n, es):
    g = adj(n, es); p = {1: 0}; q = [1]
    for u in q:
        for v in g[u]:
            if v not in p: p[v] = u; q.append(v)
    return p, q
def up(p, v):
    o = [v]
    while p[o[-1]]: o.append(p[o[-1]])
    return o
def path(p, a, b):
    x, y = up(p, a), up(p, b); m = next(v for v in y if v in x); return x[:x.index(m) + 1] + y[:y.index(m)][::-1]
@trial(1130, TR, "The most edges in a matching.", L(5, *t5), L(1), L(2, (1, 2)), L(50, *t50))
def _(r):
    n = r.i(); p, q = parents(n, r.p(n - 1)); used = {0}; c = 0
    for v in q[::-1]:
        if v not in used and p[v] not in used: used |= {v, p[v]}; c += 1
    return c
def fromtree(tid, w, f):
    def g(r): n = r.i(); return f(alld(n, r.p(n - 1)))
    trial(tid, TR, w, L(5, *t5), L(1), L(50, *t50))(g)
fromtree(1131, "The length of the longest path.", lambda d: max(max(x.values()) for x in d))
fromtree(1132, "The farthest distance for each node.", lambda d: J(max(x.values()) for x in d))
fromtree(1133, "The distance sum for each node.", lambda d: J(sum(x.values()) for x in d))

boss = [a for a, b in t50]
@trial(1687, "n and q, then the boss of employees 2..n, then q lines x k.", "The boss k levels up, or -1.", L((5, 3), (1, 1, 3, 3), (4, 1), (4, 2), (5, 3)), L((50, 40), boss, *[(R.randint(1, 50), R.randint(1, 9)) for _ in range(40)]))
def _(r): n, q = r.l(2); p = dict(enumerate([0] + r.l(n - 1), 1)); return L(*[(up(p, x) + [-1] * k)[k] for x, k in r.p(q)])

@trial(1688, "n and q, then the boss of employees 2..n, then q pairs.", "The lowest shared boss.", L((5, 3), (1, 1, 3, 3), (4, 5), (2, 5), (1, 4)), L((50, 40), boss, *[A(2, 1, 50) for _ in range(40)]))
def _(r): n, q = r.l(2); p = dict(enumerate([0] + r.l(n - 1), 1)); return L(*[next(v for v in up(p, b) if v in up(p, a)) for a, b in r.p(q)])

@trial(1135, "n and q, then the edges, then q pairs.", "Each distance.", L((5, 3), *t5, (2, 5), (4, 4), (1, 4)), L((50, 40), *t50, *[A(2, 1, 50) for _ in range(40)]))
def _(r): n, q = r.l(2); d = alld(n, r.p(n - 1)); return L(*[d[a - 1][b] for a, b in r.p(q)])

@trial(1136, "n and m, then the edges, then the ends of m paths.", "The paths crossing each node.", L((5, 3), *t5, (2, 5), (4, 5), (3, 3)), L((50, 40), *t50, *[A(2, 1, 50) for _ in range(40)]))
def _(r): n, m = r.l(2); p, _ = parents(n, r.p(n - 1)); c = Counter(v for a, b in r.p(m) for v in path(p, a, b)); return J(c[v] for v in range(1, n + 1))

def treeq(tid, w, f, ask, small):
    def g(r):
        n, q = r.l(2); a = [0] + r.l(n); p, _ = parents(n, r.p(n - 1)); o = []
        for _ in range(q):
            if r.i() == 1: s, x = r.l(2); a[s] = x
            else: o.append(f(a, p, *r.l(ask)))
        return L(*o)
    trial(tid, "n and q, then node values, then the edges, then q lines: 1 s x sets a value, 2 " + ("s" if ask == 1 else "a b") + " asks.", w, L((5, 4), (4, 2, 5, 1, 3), *t5, *small), L((50, 50), A(50, 1, 10**9), *t50, *[(1, R.randint(1, 50), R.randint(1, 10**9)) if coin() else (2, *A(ask, 1, 50)) for _ in range(50)]))(g)
treeq(1137, "Each subtree sum.", lambda a, p, s: sum(a[v] for v in p if s in up(p, v)), 1, [(2, 3), (1, 5, 10), (2, 1), (2, 4)])
treeq(1138, "Each sum from the root to s.", lambda a, p, s: sum(a[v] for v in up(p, s)), 1, [(2, 4), (1, 3, 1), (2, 4), (2, 1)])
treeq(2134, "The largest value on each path.", lambda a, p, x, y: max(a[v] for v in path(p, x, y)), 2, [(2, 2, 4), (1, 3, 1), (2, 2, 4), (2, 5, 5)])

@trial(1139, "n, then the colors, then the edges.", "The distinct colors in each subtree.", L(5, (2, 3, 2, 2, 1), *t5), L(1, (9,)), L(50, A(50, 1, 12), *t50))
def _(r): n = r.i(); c = [0] + r.l(n); p, _ = parents(n, r.p(n - 1)); return J(len({c[v] for v in p if s in up(p, v)}) for s in range(1, n + 1))

@trial(2079, TR, "The centroid. In these trials it is unique.", L(5, *t5), L(1), L(51, *tree(51)))
def _(r):
    n = r.i(); g = adj(n, r.p(n - 1))
    for v in range(1, n + 1):
        cut = [[w for w in x if w != v] for x in g]
        if all(len(bfs(cut, u)) <= n // 2 for u in g[v]): return v

def paths(n, es, lo, hi): return sum(lo <= x <= hi for d in alld(n, es) for x in d.values()) // 2
@trial(2080, "n and k, then the edges.", "The number of paths.", L((5, 2), *t5), L((2, 1), (1, 2)), L((50, 5), *t50))
def _(r): n, k = r.l(2); return paths(n, r.p(n - 1), k, k)
@trial(2081, "n, k1 and k2, then the edges.", "The number of paths.", L((5, 2, 3), *t5), L((2, 1, 1), (1, 2)), L((50, 3, 7), *t50))
def _(r): n, a, b = r.l(3); return paths(n, r.p(n - 1), a, b)

# ---------------------------------------------------------------- Mathematics
@trial(2164, "q, then q lines n k.", "The k-th child to leave.", L(4, (9, 1), (9, 4), (9, 9), (6, 3)), L(30, *[(n, R.randint(1, n)) for n in A(30, 1, 200)]))
def _(r): return L(*[josephus(n, 1)[k - 1] for n, k in r.p(r.i())])

@trial(1712, "n, then n lines a b c.", "a raised to (b raised to c), modulo 10^9+7, for each line.", L(3, (2, 3, 2), (5, 0, 4), (7, 2, 0)), L(20, *[(R.randint(1, 10**9), *A(2, 1, 10**9)) for _ in range(20)]))
def _(r): return L(*[pow(a, pow(b, c, P - 1), P) for a, b, c in r.p(r.i(), 3)])

def divs(n): return {x for d in range(1, isqrt(n) + 1) if n % d == 0 for x in (d, n // d)}
@trial(1713, "n, then n lines with a number.", "The divisor count of each.", L(4, 12, 1, 49, 30), L(20, *A(20, 1, 10**6)), L(2, 720720, 999983))
def _(r): return L(*[len(divs(x)) for x in r.l(r.i())])

@trial(1081, ARR + ".", "The largest common divisor of any pair.", L(5, (9, 20, 6, 15, 28)), L(2, (1, 1)), L(60, A(60, 1, 10**6)))
def _(r): return max(gcd(a, b) for a, b in itertools.combinations(r.l(r.i()), 2))

@trial(1082, "One integer n.", "The sum modulo 10^9+7.", 6, 1, 100000, 10**12)
def _(r):
    n = r.i(); i, s = 1, 0
    while i <= n: q = n // i; j = n // q; s += q * (i + j) * (j - i + 1) // 2; i = j + 1
    return s % P

@trial(2182, "n, then n lines with a prime and its power.", "The count, sum and product modulo 10^9+7.", L(2, (2, 3), (5, 1)), L(1, (999983, 1)), L(5, (2, 10**9), (3, 999999999), (7, 5), (11, 1), (13, 88)))
def _(r):
    c, s, p, others = 1, 1, 1, 1
    for x, k in r.p(r.i()):
        s = s * (pow(x, k + 1, P) - 1) * pow(x - 1, -1, P) % P
        p = pow(p, k + 1, P) * pow(pow(x, k * (k + 1) // 2 % (P - 1), P), others, P) % P
        others = others * (k + 1) % (P - 1); c = c * (k + 1) % P
    return J((c, s, p))

@trial(2185, "n and k, then k primes.", "How many of 1..n are divisible.", L((30, 2), (3, 7)), L((1, 1), (2,)), L((10**18, 8), (2, 3, 5, 7, 11, 13, 17, 19)))
def _(r): n, k = r.l(2); a = r.l(k); return sum((-1) ** (m + 1) * (n // reduce(lambda x, y: x * y, s)) for m in range(1, k + 1) for s in itertools.combinations(a, m))

@trial(2417, ARR + ".", "The number of coprime pairs.", L(5, (4, 9, 6, 5, 8)), L(1, (1,)), L(90, A(90, 1, 10**6)))
def _(r): return sum(gcd(a, b) == 1 for a, b in itertools.combinations(r.l(r.i()), 2))

@trial(3396, "t, then t integers.", "The next prime after each.", L(4, 1, 7, 90, 1000), L(3, 10**9, 2, 999999999900))
def _(r):
    def f(n):
        n += 1
        while n < 2 or any(n % d == 0 for d in range(2, isqrt(n) + 1)): n += 1
        return n
    return L(*map(f, r.l(r.i())))

@trial(1079, "n, then n lines a b.", "Each binomial modulo 10^9+7.", L(3, (6, 2), (9, 0), (12, 5)), L(15, *[(a, R.randint(0, a)) for a in A(15, 1, 3000)]))
def _(r): return L(*[comb(a, b) % P for a, b in r.p(r.i())])

@trial(1715, "One string.", "The count modulo 10^9+7.", "banner", "q", "aaaa", "mississippi" * 9)
def _(r): s = r.s(); return reduce(lambda x, k: x // factorial(k), Counter(s).values(), factorial(len(s))) % P

@trial(1716, "n and m.", "The count modulo 10^9+7.", "4 3", "1 1", "1 1000", "900 1000")
def _(r): n, m = r.l(2); return comb(n + m - 1, m) % P

@trial(1717, "One integer n.", "The count modulo 10^9+7.", 5, 1, 2, 100000)
def _(r):
    d = 1
    for i in range(1, r.i() + 1): d = (d * i + (-1) ** i) % P
    return d

@trial(3397, "t, then t lines: 1 n k asks for a permutation, or 2 n and a permutation asks for k.", "Each answer.", L(3, (1, 4, 10), (2, 3, 3, 1, 2), (1, 1, 1)), L(3, (1, 20, factorial(20)), (2, 14, *perm(14)), (1, 12, 987654)))
def _(r):
    o = []
    for _ in range(r.i()):
        t, n = r.l(2); left = list(range(1, n + 1))
        if t == 1: k = r.i() - 1; o.append(J([left.pop(k // factorial(i) % (i + 1)) for i in range(n - 1, -1, -1)]))
        else:
            k = 1
            for i, x in enumerate(r.l(n)): k += left.index(x) * factorial(n - 1 - i); left.remove(x)
            o.append(k)
    return L(*o)

@trial(3398, "n, then a permutation.", "The round count modulo 10^9+7.", L(6, (2, 1, 4, 5, 3, 6)), L(1, (1,)), L(90, perm(90)))
def _(r):
    p = r.l(r.i()); return lcm(*[len(trail(p, x)[0]) for x in p]) % P

@trial(2064, "One integer n.", "The count modulo 10^9+7.", 8, 1, 2, 2000)
def _(r): n = r.i(); return 0 if n % 2 else comb(n, n // 2) // (n // 2 + 1) % P

@trial(2187, "n, then the prefix.", "The count modulo 10^9+7.", "8\n(()", "4\n())", "2\n()", "3\n(", "300\n((()((")
def _(r):
    n, s = r.i(), r.s(); b = 0
    for c in s:
        b += 1 if c == "(" else -1
        if b < 0: return 0
    d = {b: 1}
    for _ in range(n - len(s)):
        e = defaultdict(int)
        for k, c in d.items():
            e[k + 1] += c
            if k: e[k - 1] += c
        d = e
    return d.get(0, 0) % P

@trial(2209, "n and m.", "The count modulo 10^9+7.", "5 2", "1 1", "6 3", "1000 1000")
def _(r): n, m = r.l(2); return sum(m ** gcd(i, n) for i in range(n)) // n % P

@trial(2210, "One integer n.", "The count modulo 10^9+7.", 3, 1, 2, 10**9)
def _(r): q = r.i() ** 2; return (pow(2, q, P) + 2 * pow(2, (q + 3) // 4, P) + pow(2, (q + 1) // 2, P)) * pow(4, -1, P) % P

def mul(a, b): return [[sum(x * y for x, y in zip(p, q)) % P for q in zip(*b)] for p in a]
def shortest(a, b): return [[min(x + y for x, y in zip(p, q)) for q in zip(*b)] for p in a]
def mpow(a, k, f=mul):
    o = None
    while k:
        if k & 1: o = a if o is None else f(o, a)
        a = f(a, a); k >>= 1
    return o
@trial(1722, "One integer n.", "F(n) modulo 10^9+7, where F(0) is 0 and F(1) is 1.", 12, 0, 1, 10**18)
def _(r): n = r.i(); return mpow([[1, 1], [1, 0]], n)[0][1] if n else 0
@trial(1096, "One integer n.", "The count modulo 10^9+7.", 9, 1, 6, 10**18)
def _(r): return mpow([[1] * 6] + [[int(i == j) for j in range(6)] for i in range(5)], r.i())[0][0]

@trial(1723, "n, m and k, then m one-way edges.", "The count modulo 10^9+7.", L((3, 5, 4), (1, 2), (2, 1), (2, 3), (3, 2), (1, 3)), L((2, 1, 2), (1, 2)), L((12, 50, 10**9), *[e[:2] for e in edges(12, 50, 1)]))
def _(r):
    n, m, k = r.l(3); a = [[0] * n for _ in range(n)]
    for x, y in r.p(m): a[x-1][y-1] += 1
    return mpow(a, k)[0][n-1]
@trial(1724, "n, m and k, then m one-way edges with lengths.", "The shortest length, or -1.", L((3, 5, 4), (1, 2, 3), (2, 1, 1), (2, 3, 6), (3, 2, 2), (1, 3, 9)), L((2, 1, 2), (1, 2, 5)), L((12, 50, 10**9), *edges(12, 50, 10**9)))
def _(r):
    n, m, k = r.l(3); a = [[inf] * n for _ in range(n)]
    for x, y, c in r.p(m, 3): a[x-1][y-1] = min(a[x-1][y-1], c)
    v = mpow(a, k, shortest)[0][n-1]; return -1 if v == inf else v

@trial(3406, "t, then t integers.", "The fewest triangle numbers for each.", L(5, 1, 2, 5, 21, 53), L(12, *A(10, 1, 10**6), 10**6, 999999))
def _(r):
    tri = lambda x: isqrt(8 * x + 1) ** 2 == 8 * x + 1
    def f(n): return 1 if tri(n) else 2 if any(tri(n - i * (i + 1) // 2) for i in range(1, isqrt(2 * n) + 1) if i * (i + 1) // 2 < n) else 3
    return L(*map(f, r.l(r.i())))

@trial(1725, "n, a and b.", "The probability with six decimals.", "3 8 11", "1 1 6", "1 6 6", "60 150 230")
def _(r):
    n, a, b = r.l(3); d = {0: 1}
    for _ in range(n):
        e = defaultdict(int)
        for s, c in d.items():
            for k in range(1, 7): e[s + k] += c
        d = e
    return f"{Fraction(sum(c for s, c in d.items() if a <= s <= b), 6**n):.6f}"

@trial(1726, "One integer k.", "The expected value with six decimals.", 5, 1, 2, 40)
def _(r):
    k = r.i(); C = [(y, x) for y in range(8) for x in range(8)]; e = dict.fromkeys(C, 1.0)
    nb = {(y, x): [q for q in ((y+1, x), (y-1, x), (y, x+1), (y, x-1)) if q in C] for y, x in C}
    for s in C:
        d = {s: 1.0}
        for _ in range(k):
            f = defaultdict(float)
            for c, p in d.items():
                for q in nb[c]: f[q] += p / len(nb[c])
            d = f
        for c in C: e[c] *= 1 - d.get(c, 0)
    return f"{sum(e.values()):.6f}"

@trial(1727, "n and k.", "The expected maximum with six decimals.", "3 4", "1 1", "1 2", "90 80")
def _(r): n, k = r.l(2); return f"{sum(Fraction(i * (i**n - (i-1)**n), k**n) for i in range(1, k + 1)):.6f}"

@trial(1728, "n, then the upper bound of each element.", "The expected inversions with six decimals.", L(3, (4, 2, 6)), L(1, (5,)), L(40, A(40, 1, 100)))
def _(r):
    a = r.l(r.i()); return f"{sum((Fraction(sum(min(x - 1, q) for x in range(1, p + 1)), p * q) for p, q in itertools.combinations(a, 2)), Fraction(0)):.6f}"

@trial(1729, "n and k, then k allowed moves.", "A string of W and L for sizes 1..n.", L((12, 3), (1, 3, 4)), L((1, 1), (1,)), L((300, 5), (1, 5, 8, 13, 40)))
def _(r):
    n, k = r.l(2); m = r.l(k); w = [False]
    for i in range(1, n + 1): w.append(any(i >= x and not w[i - x] for x in m))
    return "".join("LW"[x] for x in w[1:])

HE = "t, then for each test the number of heaps and their sizes."
def games(tid, given, f):
    big = [z for n in A(15, 1, 8) for z in (n, A(n, 1, 6))]
    trial(tid, given, "first or second for each test.", L(3, 3, (2, 4, 6), 2, (5, 1), 4, (4, 4, 3, 7)), L(2, 1, (1,), 2, (1, 1)), L(15, *big))(lambda r: L(*["first" if f(r.l(r.i())) else "second" for _ in range(r.i())]))
games(1730, HE, lambda a: reduce(xor, a))
games(1098, HE, lambda a: reduce(xor, [x % 4 for x in a]))
games(1099, "t, then for each test the number of stairs and the balls on each.", lambda a: reduce(xor, a[1::2], 0))
games(2208, HE, lambda a: any(x % 2 for x in a))
@lru_cache(None)
def grundy(n): s = {grundy(i) ^ grundy(n - i) for i in range(1, (n + 1) // 2)}; return next(i for i in itertools.count() if i not in s)
for n in range(301): grundy(n)
trial(2207, "t, then t heap sizes.", "first or second for each.", L(4, 3, 4, 7, 10), L(3, 1, 2, 300), L(20, *A(20, 1, 250)))(lambda r: L(*["first" if grundy(n) else "second" for n in r.l(r.i())]))

# ---------------------------------------------------------------- Bitwise
@trial(1146, "One integer n.", "The total number of one bits.", 11, 1, 1000, 10**15)
def _(r): n = r.i(); return sum((n + 1) // (2 << b) * (1 << b) + max(0, (n + 1) % (2 << b) - (1 << b)) for b in range(60))

def onearr(tid, w, f, small, lo=0, hi=10**9, n=60):
    trial(tid, ARR + ".", w, L(len(small), small), L(1, (5,)), L(n, A(n, lo, hi)))(lambda r: f(r.l(r.i())))
def allsub(a): return {x for i in range(len(a)) for x in itertools.accumulate(a[i:], xor)}
def basis(a):
    b = []
    for x in a:
        for y in b: x = min(x, x ^ y)
        if x: b = [min(y, y ^ x) if (y ^ x) < y else y for y in b] + [x]
    return sorted(b)
def spanx(a):
    s = [0]
    for x in basis(a): s += [y ^ x for y in s]
    return sorted(s)
def pyr(a):
    rows = [a]
    while len(a) > 1: a = [x ^ y for x, y in zip(a, a[1:])]; rows.append(a)
    return rows
onearr(1655, "The largest subarray xor.", lambda a: max(allsub(a)), (6, 3, 9, 4))
onearr(3191, "The largest subset xor.", lambda a: reduce(lambda x, y: max(x, x ^ y), basis(a)[::-1], 0), (6, 3, 9, 4))
onearr(3211, "The number of different values.", lambda a: 2 ** len(basis(a)), (6, 3, 5, 9))
onearr(3233, "How many values there are, then the values in order.", lambda a: L(len(allsub(a)), sorted(allsub(a))), (2, 3, 1, 3), 0, 60, 25)
onearr(2419, "The top number.", lambda a: pyr(a)[-1][0], (6, 3, 9, 4), 1)
onearr(3194, "The leftmost number of each row, bottom to top.", lambda a: J(z[0] for z in pyr(a)), (6, 3, 9, 4), 1)
onearr(1654, "For each x, how many y have x or y equal to x, x and y equal to x, and x and y nonzero.", lambda a: L(*[(sum(x | y == x for y in a), sum(x & y == x for y in a), sum(x & y != 0 for y in a)) for x in a]), (3, 1, 6, 3), 1, 200)

@trial(3195, "n and k, then n integers: the bottom row.", "The k numbers on row k from the top.", L((5, 3), (6, 3, 9, 4, 1)), L((1, 1), (7,)), L((60, 13), A(60, 1, 10**9)))
def _(r): n, k = r.l(2); return J(pyr(r.l(n))[n - k])

@trial(3192, "n and k, then n integers.", "The k smallest values in order.", L((3, 5), (6, 3, 5)), L((1, 2), (4,)), L((12, 60), A(12, 0, 10**9)))
def _(r): n, k = r.l(2); a = r.l(n); times = 2 ** (n - len(basis(a))); return J([x for x in spanx(a) for _ in range(min(k, times))][:k])

@trial(3141, "n, then n integers from 0 to n.", "The count for each k from 0 to n modulo 10^9+7.", L(4, (3, 1, 2, 3)), L(1, (1,)), L(60, A(60, 0, 60)))
def _(r):
    n = r.i(); d = Counter()
    for x in r.l(n):
        e = Counter(d); e[x] += 1
        for k, c in d.items(): e[k & x] += c
        d = e
    return J(d[k] % P for k in range(n + 1))


def main():
    bad = 0
    if len(sys.argv) > 1:
        for tid, cases in json.load(open(sys.argv[1])).items():
            if int(tid) not in TRIALS or int(tid) in MULTI: continue
            for given, wanted in cases:
                try: got = str(TRIALS[int(tid)][2](In(given)))
                except Exception as e: got = f"crashed: {e!r}"
                if got.split() != wanted.split(): bad += 1; print("MISMATCH", tid, repr(got[:150]), "wanted", repr(wanted[:150]))
    records = []
    for tid, (given, wanted, fn, inputs) in sorted(TRIALS.items()):
        fields = [str(tid), given.replace("10^9", "10⁹"), wanted.replace("10^9", "10⁹")]
        for text in inputs: fields += [text, str(fn(In(text)))]
        assert not any(set(f) & set('~^"\\$') for f in fields), tid
        records.append("^".join(fields))
    body = "~".join(records).replace("\n", "\\n")
    (ROOT / "app/rippope/trials_data.blood").write_text(
        "/// Generated by tools/build_trials.py. Records are split by ~ and fields by ^:\n"
        "/// CSES task ID, input format, output format, then alternating inputs and answers.\n"
        f'namespace rippope\n\npub const TRIALS_DATA: str = "{body}"\n')
    print(f"{len(TRIALS)} rooms, {sum(len(t[3]) for t in TRIALS.values())} trials, {len(body) // 1024} KB, {bad} mismatches")
    sys.exit(bad > 0)


if __name__ == "__main__":
    main()
