#!/usr/bin/env python3
"""Gets small hidden tests for the Code Jam problems from the official test data of the archive.

usage: tools/fetch_codejam_tests.py PAGES WORK --fetch    download what is missing into WORK/cache, a second between requests
       tools/fetch_codejam_tests.py PAGES WORK            write tools/packs/codejam/tests.json and WORK/coverage.tsv

PAGES holds the problem pages of the rounds as <round>.html. Most of them link a test_data.zip for each problem. Small
archives are downloaded whole. Of a big one only the directory at its end and the members of modest size are read.

A file holds many cases after a line with their number, and most files are too long for the game. So smaller tests are made
of some of their cases. That needs a rule that says where a case ends. A rule counts only if it uses up every file of the
problem, the sample included, with exactly the promised number of cases. Without such a rule only short whole files are used.
"""
import concurrent.futures
import html
import io
import json
import pathlib
import re
import sys
import time
import urllib.request
import zipfile
import zlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from codejam_answers import SOLVERS, answer  # noqa: E402

BASE = "https://zibada.guru/gcj/"
AGENT = "Mozilla/5.0 (problem-pack builder)"
UNITS = {"B": 1, "KB": 1000, "MB": 1000 ** 2, "GB": 1000 ** 3}
WHOLE = 2_000_000        # archives up to this size are downloaded in one piece
BLOCK = 1 << 16          # bigger ones are read in blocks of this size
MEMBER = 600_000         # of a bigger archive, members up to this packed size are read
LAST_RESORT = 8_000_000  # or one member up to this size, if all are bigger
UNPACKED = 40_000_000    # nothing that unpacks to more than this is ever opened
LONGEST = 5000           # characters on each side of a test
MOST = 10                # tests of a problem
FEWEST = 3               # the same, even if they are long
TOTAL = 3_000_000        # characters of all tests
PACK = pathlib.Path(__file__).resolve().parent / "packs" / "codejam"

# Problems whose cases a guessed rule cannot divide.
RULES = {
    "2008r3-A": "a;~2*a",
    "2010wf-B": "a;*a-3",
    "2013qr-A": "*5",
    "2017r1b-C": "a b;*2*a+b",
    "2018wf-B": "*4",
    "2021iow-C": "a b c;*a+b+c",
    "ks2013a-E": "a;*a;b;*b;c;*c",
    "ks2013b-A": "a;*a*a",
    "ks2014c-B": "a;*a(_ _;.);b;*b;c;*c",
    "ks2014d-B": "a;.;b;*b+1",
    "ks2015b-A": "a b c;*2*b+c",
    "ks2015b-B": "_ _ _;.;.;.;a;*a",
    "ks2020e-D": "a b _ c;*b+a+c",
    "ks2021a-D": "a;*2*a+2",
    "ks2021b-D": "a b;*a+b-1",
    "ks2022f-B": "a b;*a+b-1",
}
# Problems without tests, and why.
SKIP = {
    "2011wf-C": "the official answers are placeholders",
    "2013r1a-C": "only a share of many guesses has to be right",
    "2013r1b-C": "it needs a dictionary that is not in the input",
    "2013wf-C": "the official answers are placeholders",
    "2014r1a-C": "only a share of many guesses has to be right",
    "2021qr-E": "only a share of many guesses has to be right",
}
# Cases whose official answer is wrong, by input file: these fences cross themselves or hold less than half of what they could.
WRONG = {
    "2013r3-B": {"test_set_1/ts1_input.txt": {77, 92}, "test_set_2/ts2_input.txt": {1, 10, 14}},
}
# Files that take a right Python program almost the whole time limit, and which of their cases, a line each, are enough: the hardest.
FEWER = {
    "2012qr-C": {"cases": 50, "longest": 6, "keep": [14, 49, 18, 44, 22]},
}


def links(pages):
    """The address and the size of every test data archive, by problem id."""
    found = {}
    for page in sorted(pages.glob("*.html")):
        for letter, size, unit in re.findall(r'href="([A-Z]\w*)/test_data\.zip" title="Download \(([\d.]+) (\w+)\)"', page.read_text()):
            found[f"{page.stem}-{letter}"] = (f"{BASE}{page.stem}/problems/{letter}/test_data.zip", int(float(size) * UNITS[unit]))
    return found


last = 0.0


def get(url, span=None):
    """The bytes at `url`, or the part `span` of them, with the whole size. Requests start at least a second after the last one ended."""
    global last
    head = {"User-Agent": AGENT} | ({"Range": f"bytes={span}"} if span else {})
    for attempt in range(4):
        time.sleep(max(0.0, last + 1.0 - time.time()))
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=head), timeout=120) as r:
                if span and r.status != 206:
                    raise OSError("the server sent no range")
                data = r.read()
                last = time.time()
                return data, int(r.headers["Content-Range"].rsplit("/", 1)[1]) if span else len(data)
        except OSError as e:
            last = time.time()
            print("retry", url, span, e, flush=True)
            time.sleep(10 * (attempt + 1))
    raise SystemExit(f"cannot get {url}")


class Remote(io.RawIOBase):
    """A file on the server that is read in blocks, each of them kept in `folder`. Without `online` only kept blocks can be read."""

    def __init__(self, url, folder, online):
        self.url, self.folder, self.online, self.at = url, folder, online, 0
        size = folder / "size"
        if not size.exists():
            if not online:
                raise FileNotFoundError(size)
            folder.mkdir(parents=True, exist_ok=True)
            size.write_text(str(get(url, "0-0")[1]))
        self.size = int(size.read_text())
        self.span(max(0, self.size - BLOCK), self.size)  # the directory of the zip is at its end

    def readable(self): return True
    def seekable(self): return True
    def tell(self): return self.at

    def seek(self, to, whence=0):
        self.at = to + (0, self.at, self.size)[whence]
        return self.at

    def readinto(self, into):
        data = self.span(self.at, min(self.size, self.at + len(into)))
        into[:len(data)] = data
        self.at += len(data)
        return len(data)

    def span(self, a, b):
        if a >= b:
            return b""
        need = range(a // BLOCK, (b - 1) // BLOCK + 1)
        missing = [n for n in need if not (self.folder / str(n)).exists()]
        if missing:
            if not self.online:
                raise FileNotFoundError(self.folder)
            first, end = missing[0], missing[-1] + 1
            data = get(self.url, f"{first * BLOCK}-{min(self.size, end * BLOCK) - 1}")[0]
            for n in range(first, end):
                (self.folder / str(n)).write_bytes(data[(n - first) * BLOCK:(n - first + 1) * BLOCK])
        data = b"".join((self.folder / str(n)).read_bytes() for n in need)
        return data[a - need[0] * BLOCK:b - need[0] * BLOCK]


def archive(pid, url, size, cache, online=False):
    """The zip of a problem, or None while it is not in the cache."""
    whole = cache / "zips" / f"{pid}.zip"
    try:
        if size > WHOLE:
            far = Remote(url, cache / "zips" / pid, online)
            z = zipfile.ZipFile(far)
            z.far = far
            return z
        if not whole.exists() and online:
            whole.parent.mkdir(parents=True, exist_ok=True)
            whole.write_bytes(get(url)[0])
        return zipfile.ZipFile(whole)
    except FileNotFoundError:
        return None


def members(z, big):
    """The members that are read: text of modest size. If all inputs of an archive are big, the smallest of them and its answers."""
    text = [m for m in z.infolist() if m.filename.endswith(("_input.txt", "_output.txt")) and m.file_size <= UNPACKED and not m.flag_bits & 1]
    if not big:
        return text
    chosen = [m for m in text if m.compress_size <= MEMBER]
    if not any(m.filename.endswith("_input.txt") and "sample" not in m.filename for m in chosen):
        rest = [m for m in text if m.filename.endswith("_input.txt") and "sample" not in m.filename and m.compress_size <= LAST_RESORT]
        for least in sorted(rest, key=lambda m: m.compress_size)[:1]:
            stem = least.filename.removesuffix("_input.txt")
            chosen = [m for m in chosen if not m.filename.startswith(stem)] + [m for m in text if m.filename.startswith(stem)]
    return chosen


def fetch(pages, cache):
    todo = links(pages)
    for i, (pid, (url, size)) in enumerate(sorted(todo.items(), key=lambda t: t[1][1])):
        z = archive(pid, url, size, cache, online=True)
        if size > WHOLE:
            for m in sorted(members(z, True), key=lambda m: m.header_offset):
                z.far.span(m.header_offset, min(z.far.size, m.header_offset + m.compress_size + 500))
        print(f"{i + 1}/{len(todo)} {pid} {size}", flush=True)


def text(data):
    """The text of a member with plain line ends, without white space at its end other than a blank line."""
    try:
        t = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        t = data.decode("latin-1")
    t = t.replace("\r\n", "\n").replace("\r", "\n")
    return closed(t.rstrip("\n \t") + "\n" * (len(re.search(r"\s*$", t)[0].split("\n")) > 2))


def closed(t):
    """A last line that is empty has to end with a newline of its own, or a program that reads line by line misses it."""
    return t.rstrip("\n") + "\n\n" * t.endswith("\n")


def pairs(pid, url, size, cache):
    """[name, input, answer] of every readable file of a problem, small ones first, or None if it was not downloaded."""
    z = archive(pid, url, size, cache)
    if z is None:
        return None
    here = {m.filename: m for m in members(z, size > WHOLE)}
    found = []
    for name, m in sorted(here.items(), key=lambda t: t[1].file_size):
        answer = here.get(name.removesuffix("_input.txt") + "_output.txt")
        if name.endswith("_input.txt") and answer:
            found.append((name, text(z.read(m)), text(z.read(answer)).rstrip("\n")))
    return found


def answers(t):
    """What follows each `Case #i:`, or None if the file does not count its cases from 1."""
    parts = re.split(r"(?m)^Case #(\d+):", t)
    if parts[0].strip() or [int(n) for n in parts[1::2]] != list(range(1, len(parts) // 2 + 1)):
        return None
    return [p.rstrip("\n") for p in parts[2::2]]


# How the lines of an input are divided into cases. A rule is a list of steps between semicolons:
#   a b _   one line of three words, the first two are numbers with these names
#   a ..    one line that begins with a number
#   .       any one line
#   *2*a+1  that many lines
#   ~2*a    as many lines as it takes to hold that many words
#   *a(..)  the steps in the brackets, that many times
def parse(rule):
    parts, depth = [""], 0
    for ch in rule:
        depth += (ch == "(") - (ch == ")")
        if ch == ";" and not depth:
            parts.append("")
        else:
            parts[-1] += ch
    steps = []
    for p in parts:
        if p == ".":
            steps.append(("skip", lambda v: 1, None))
        elif p[0] in "*~":
            count, _, sub = p[1:].partition("(")
            code = compile(count, rule, "eval")
            steps.append(("again" if sub else "skip" if p[0] == "*" else "words", lambda v, code=code: eval(code, {"__builtins__": {}}, v), sub and parse(sub[:-1])))
        else:
            names = p.split()
            steps.append(("head", [n for n in names if n != ".."], names[-1] == ".."))
    return steps


NUMBER = re.compile(r"-?\d+$")


def follow(steps, lines, at, v):
    """The line after the case that begins at line `at`, or None if the lines do not look like that."""
    for kind, what, more in steps:
        if kind == "head":
            words = lines[at].split() if at < len(lines) else []
            if len(words) < len(what) or len(words) > len(what) and not more:
                return None
            for name, word in zip(what, words):
                if name != "_":
                    if not NUMBER.match(word):
                        return None
                    v[name] = int(word)
            at += 1
            continue
        n = what(v)
        if n < 0 or n > len(lines) and kind != "words":
            return None
        if kind == "skip":
            at += n
        elif kind == "words":
            while n > 0 and at < len(lines):
                n -= len(lines[at].split())
                at += 1
            if n:
                return None
        else:
            for _ in range(n):
                if (at := follow(more, lines, at, v)) is None:
                    return None
        if at > len(lines):
            return None
    return at


def cut(steps, lines, count):
    """Where the cases begin, and the end, if the rule makes exactly `count` cases of the whole file."""
    marks = [1]
    for _ in range(count):
        at = follow(steps, lines, marks[-1], {})
        if at is None or at == marks[-1]:
            return None
        marks.append(at)
    return marks if marks[-1] == len(lines) else None


def counts(names, more=True):
    """Numbers of lines that a header with these names may announce."""
    for a in names:
        yield from (a, f"{a}+1", f"{a}-1")
        if more:
            yield from (f"{a}+2", f"{a}+3", f"{a}+4", f"2*{a}", f"2*{a}-1", f"2*{a}+1", f"3*{a}", f"3*{a}+1")
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            yield from (f"{a}+{b}", f"{a}*{b}") + ((f"{a}+{b}+1",) if more else ())


def guesses(lines):
    """Rules that suit the first case of a file: a header that counts the lines after it, or two of them, or one for each group."""
    for p in range(min(4, len(lines) - 1)):
        words = [bool(NUMBER.match(w)) for w in lines[1 + p].split()]
        names = ["abcdef"[i] if ok else "_" for i, ok in enumerate(words[:6])]
        heads = [(" ".join(names) + (" .." if len(words) > 6 else ""), [n for n in names if n != "_"])]
        if len(words) > 1 and words[0]:
            heads.append(("a ..", ["a"]))
        for head, known in heads:
            first = ".;" * p + head + ";"
            for n in counts(known):
                yield f"{first}*{n}"
            for n in counts(known, False):
                for k in (1, 2, 3):
                    second = " ".join("uvw"[:k])
                    for m in counts("uvw"[:k], False):
                        yield from (f"{first}*{n};{'.;' * q}{second};*{m}" for q in range(3))
                        yield f"{first}*{n}({second};*{m})"


def find_rule(files):
    """The marks for each file and the rule behind them. Only if every rule that uses up all files cuts them in the same places."""
    ratio = {(len(lines) - 1) / len(said) for lines, said in files}
    if len(ratio) == 1 and (k := ratio.pop()) >= 1 and k == int(k):
        return [cut(parse(f"*{int(k)}"), lines, len(said)) for lines, said in files], f"*{int(k)}"
    files = sorted(enumerate(files), key=lambda t: len(t[1][0]))
    found = {}
    for rule in dict.fromkeys(guesses(files[0][1][0])):
        steps, marks = parse(rule), {}
        for i, (lines, said) in files:
            if (at := cut(steps, lines, len(said))) is None:
                break
            marks[i] = tuple(at)
        else:
            found.setdefault(tuple(marks[i] for i in range(len(files))), []).append(rule)
    if len(found) == 1:
        marks, rules = found.popitem()
        return marks, min(rules, key=len)
    return None, "several rules fit: " + " | ".join(min(r, key=len) for r in found.values()) if found else "no rule fits"


def join(cases):
    """A test made of some cases, numbered anew."""
    return (closed(f"{len(cases)}\n" + "\n".join(c for c, a in cases)), "\n".join(f"Case #{i + 1}:{a}" for i, (c, a) in enumerate(cases)))


def weight(cases):
    return sum(len(c) + len(a) + 10 for c, a in cases)


def group(cases, most, room):
    """Up to `most` of the cases that fit into `room` together, those with rare answers first, in their old order."""
    seen = {}
    for c, a in cases:
        seen[a] = seen.get(a, 0) + 1
    turn = {}
    order = []
    for i, (c, a) in enumerate(cases):
        turn[a] = turn.get(a, 0) + 1
        order.append((turn[a], seen[a], zlib.crc32(c.encode()), i))
    taken = []
    for *_, i in sorted(order):
        if len(taken) < most and weight([cases[j] for j in taken + [i]]) <= room:
            taken.append(i)
    return [cases[i] for i in sorted(taken)]


def fits(test):
    return max(map(len, test)) <= LONGEST


def tests_of(files, lines, marks, samples, wrong):
    """(test, how it was made), the most useful ones first, without the cases in `wrong`."""
    whole = [(i, said) for name, i, said in files if "sample" not in name and name not in wrong and fits((i, said))]
    cases = {}
    if marks:
        for (name, i, said), rows, at in zip(files, lines, marks):
            if "sample" not in name:
                for n, a in enumerate(answers(said)):
                    c = "\n".join(rows[at[n]:at[n + 1]])
                    if fits((c, a)) and n + 1 not in wrong.get(name, ()):
                        cases.setdefault(c, a)
    left = sorted(cases.items(), key=lambda c: len(c[0]) + len(c[1]))
    cuts = []
    # Two small tests, two of middling cases and two of the largest that fit, then the same again. No case is used twice.
    for most, room, begin, end in ((5, 300, 0, .4), (10, 1200, .4, .8), (1, 4500, .97, 1), (8, 500, 0, .6), (10, 2000, .5, 1), (2, 9000, .9, 1), (10, 900, .2, .8), (10, 2500, .5, 1)):
        part = left[int(begin * len(left)):max(int(begin * len(left)) + 1, int(end * len(left) + .5))]
        if most <= 2:
            part = part[::-1][:most]
        chosen = group(part, most, room) or part[:1]
        if chosen and fits(join(chosen)):
            cuts.append((join(chosen), "cut"))
            left = [c for c in left if c not in chosen]
    whole = [(t, "whole") for t in whole]
    seen, out = set(samples), []
    for t, how in cuts[:1] + whole[:1] + cuts[1:3] + whole[1:2] + cuts[3:5] + whole[2:] + cuts[5:]:
        key = " ".join(t[0].split())
        if key not in seen:
            seen.add(key)
            out.append((t, how))
    return out


def one(pid, page, link, cache):
    """The tests of a problem, the rule that cut them, and what stood in the way."""
    if pid in SKIP:
        return [], "", SKIP[pid]
    if not link:
        return [], "", "the archive has no test data"
    files = pairs(pid, *link, cache)
    if not files:
        return [], "", "not downloaded" if files is None else "no file is small enough to read"
    if pid in SOLVERS:
        # The official answers are placeholders.
        files = [(name, i, answer(pid, i)) for name, i, a in files]
    said = [answers(a) for name, i, a in files]
    lines = [i.rstrip("\n").split("\n") for name, i, a in files]
    marks, rule = None, ""
    if None in said:
        why = "answers without case numbers"
    elif any(first[0].strip() != str(len(a)) for first, a in zip(lines, said)):
        why = "the first line is not the number of cases"
    elif pid in RULES:
        steps, rule, why = parse(RULES[pid]), RULES[pid], ""
        # Where a blank line ends each case, the last one was stripped with the end of the file. Other blank lines carry nothing.
        for lines in (lines, [l + [""] for l in lines], [[x for x in l if x.strip()] for l in lines]):
            marks = [cut(steps, l, len(a)) for l, a in zip(lines, said)]
            if None not in marks:
                break
        assert None not in marks, f"the rule of {pid} does not fit"
    else:
        marks, why = find_rule(list(zip(lines, said)))
        if not marks and any("" in l for l in lines):
            # Some files have blank lines between their cases and others have none.
            lines = [[x for x in l if x.strip()] for l in lines]
            marks, why = find_rule(list(zip(lines, said)))
        if marks:
            rule, why = why, ""
    samples = {" ".join(i.split()) for name, i, a in files if "sample" in name}
    samples |= {" ".join(html.unescape(s).split()) for s in re.findall(r'id="sample_input_\d+">(.*?)</pre>', page, re.S)}
    tests = tests_of(files, lines, marks, samples, WRONG.get(pid, {}))
    if all("sample" in name for name, i, a in files):
        why, rule = "its files are too big to read", ""
    elif not tests:
        why = why or "every case is too long"
    return tests, rule, why


def within(tests, room):
    """The first tests that fit into `room` characters together, or the shortest ones where only one or two would fit."""
    def size(test):
        return len(test[0][0]) + len(test[0][1])

    taken, left = [], room
    for t in tests:
        if len(taken) < MOST and size(t) <= left:
            taken.append(t)
            left -= size(t)
    if len(taken) < FEWEST:
        taken = sorted(tests, key=size)[:FEWEST]
    return sorted(taken, key=lambda t: len(t[0][0]))


def fewer(pid, tests):
    """The tests of a problem in FEWER, with only the cases to keep of the file that is too slow."""
    rule, out = FEWER[pid], []
    for (i, a), how in tests:
        rows, said = i.rstrip("\n").split("\n"), answers(a)
        if how == "whole" and len(said) == rule["cases"] and max(len(n) for row in rows[1:] for n in row.split()) > rule["longest"]:
            i, a = join([(rows[n], said[n - 1]) for n in rule["keep"]])
        out.append(((i, a), how))
    assert out != tests, f"the slow file of {pid} is not there"
    return sorted(out, key=lambda t: len(t[0][0]))


def build(pages, work):
    link, jobs = links(pages), []
    for page in sorted(pages.glob("*.html")):
        source = page.read_text()
        for letter in re.findall(r'<div class="problem" id="(\w+)">', source):
            pid = f"{page.stem}-{letter}"
            jobs.append((pid, source, link.get(pid), work / "cache"))
    with concurrent.futures.ProcessPoolExecutor(4) as pool:
        found = dict(zip([j[0] for j in jobs], pool.map(one, *zip(*jobs))))
    low, high = 0, 2 * LONGEST
    while high - low > 20:
        room = (low + high) // 2
        size = sum(len(json.dumps(t, ensure_ascii=False)) + 1 for tests, *_ in found.values() for t, how in within(tests, room))
        low, high = (room, high) if size <= TOTAL else (low, room)
    kept = {pid: within(tests, low) for pid, (tests, *_) in found.items()}
    kept |= {pid: fewer(pid, kept[pid]) for pid in FEWER}
    rows = [json.dumps(pid) + ":" + json.dumps([t for t, how in tests], ensure_ascii=False, separators=(",", ":")) for pid, tests in kept.items() if tests]
    PACK.mkdir(parents=True, exist_ok=True)
    (PACK / "tests.json").write_text("{\n" + ",\n".join(rows) + "\n}\n")
    with open(work / "coverage.tsv", "w") as out:
        print("id", "tests", "how", "rule", "note", sep="\t", file=out)
        for pid, tests in kept.items():
            how = "+".join(sorted({h for t, h in tests}, reverse=True)) or "none"
            print(pid, len(tests), how, found[pid][1], found[pid][2], sep="\t", file=out)
    print(f"{len(rows)} of {len(kept)} problems, {sum(map(len, kept.values()))} tests, at most {low} characters each")


if __name__ == "__main__":
    pages, work = map(pathlib.Path, sys.argv[1:3])
    if "--fetch" in sys.argv:
        fetch(pages, work / "cache")
    else:
        build(pages, work)
