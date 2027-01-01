#!/usr/bin/env python3
"""Gets every Meta Hacker Cup problem from the years and rounds of the official archive.

usage: tools/fetch_hackercup.py                         fetch 2011..2025 into tools/packs/hacker_cup/problems.json
       tools/fetch_hackercup.py --years 2011 2012       only these years
       tools/fetch_hackercup.py --out other.json        write somewhere else

Statements come from the archive pages at https://www.facebook.com/codingcompetitions/hacker-cup. The pages ask their
server, https://www.facebook.com/api/graphql/, for their data, so this asks it the same questions, one contest at a
time. HTML statements are flattened to the game's plain text; Markdown statements are read from their draft blocks.
Formulas are rewritten with tools/fetch_statements.py to the notation that app/rippope/mathtext.blood sets. Pictures
are left out, as in the Code Jam pack.

problems.json holds {id: problem}. An id is <year><round>-<index>, such as 2024r1-A1 or 2011qr-C. A problem has:
  year, round, round_name, contest, index, title, points
  judger       the site's checker name, such as VERBATIM or FLOATING_POINT_1E6
  story        paragraphs: the statement and the explanation of the samples
  input, output  paragraphs in one text, with an empty line between them
  limits       [[rule, "All test sets"]]
  samples      [[input, output]], exactly as on the archive page
"""
import argparse
import concurrent.futures
import html
import json
import pathlib
import re
import sys
import time
import urllib.parse
import urllib.request
from html.parser import HTMLParser

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from fetch_statements import DOWN, UP, plain_math, script  # noqa: E402

OUT = ROOT / "tools" / "packs" / "hacker_cup" / "problems.json"
SERIES = "hacker-cup"
HOST = "https://www.facebook.com/api/graphql/"
DOC_SEASON = "29712499425057713"
DOC_CONTEST = "29646298071699779"
DOC_PROBLEM = "41895408260050279"
AGENT = "python"
YEARS = list(range(2011, 2026))

ROUND_CODE = {
    "qualification-round": "qr",
    "practice-round": "pr",
    "round-1a": "r1a",
    "round-1b": "r1b",
    "round-1c": "r1c",
    "round-1": "r1",
    "round-2": "r2",
    "round-3": "r3",
    "final-round": "fin",
}
CONTEST_ORDER = ["qualification-round", "practice-round", "round-1", "round-1a", "round-1b", "round-1c", "round-2", "round-3", "final-round"]

HEADING = re.compile(
    r"^(constraints?|limits|input( format| description)?|output( format| description)?|sample explanation|"
    r"explanation( of (the )?samples?( cases?)?)?|examples?|problem|notes?|the story|introduction):?$",
    re.I,
)


def graphql(doc_id, variables):
    """The answer to one archive question, retried a few times if the network blinks."""
    data = urllib.parse.urlencode({"doc_id": doc_id, "variables": json.dumps(variables, separators=(",", ":"))}).encode()
    request = urllib.request.Request(HOST, data=data, headers={"User-Agent": AGENT})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                return json.load(response)
        except Exception as error:  # noqa: BLE001
            if attempt == 3:
                raise
            print(f"retrying {variables}: {error}", file=sys.stderr)
            time.sleep(1 + attempt)


def tex(text):
    """A formula in TeX, in the plain notation of the game."""
    def array(match):
        rows = []
        for row in match.group(1).split("\\\\"):
            if row.strip():
                cells = [tex(cell.strip()) for cell in row.split("&")]
                rows.append(" | ".join(cell for cell in cells if cell))
        return " ; ".join(rows)

    text = re.sub(
        r"\\begin\{(?:array|matrix|bmatrix|pmatrix)\}(?:\{[^}]*\})?(.*?)\\end\{(?:array|matrix|bmatrix|pmatrix)\}",
        array, text, flags=re.S,
    )
    for _ in range(3):
        text = re.sub(r"\\bm\s*\{((?:[^{}]|\{[^{}]*\})*)\}", r"\1", text)
    for old, new in ((r"\\Vert\b", "||"), (r"\\degree\b", "°"), (r"\\bigcap\b", "∩"), (r"\\hline\b", ""), (r"\\arraystretch\b", "")):
        text = re.sub(old, new, text)
    try:
        return plain_math(text)
    except Exception:  # noqa: BLE001
        return text


def inline(text):
    """Markdown text without its marks, formulas set in plain notation."""
    text = text.replace("\xa0", " ").replace("\u200b", "")
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"\{\{PHOTO_ID:[^}]*\}\}", "", text)

    def formula(match):
        return tex(match.group(1))

    text = re.sub(r"\\\((.*?)\\\)", formula, text, flags=re.S)
    text = re.sub(r"\\\[(.*?)\\\]", formula, text, flags=re.S)
    text = re.sub(r"\$\$(.*?)\$\$", formula, text, flags=re.S)

    def dollars(match):
        body = match.group(1)
        if body and (re.search(r"[\\^_=<>≤≥]", body) or re.fullmatch(r"[A-Za-z0-9()+\-*/,.\s]+", body)):
            return tex(body)
        return match.group(0)

    text = re.sub(r"(?<!\\)\$(.+?)\$", dollars, text, flags=re.S)
    text = re.sub(r"\*\*(.+?)\*\*", r"\1", text, flags=re.S)
    text = re.sub(r"`([^`]+)`", r"\1", text)
    text = re.sub(r"</?[a-zA-Z][^>]*>", "", text)
    return text.replace("\r", "")


def flat_heading(text):
    text = re.sub(r"^\s*#+\s*", "", text.strip())
    text = re.sub(r"^\*\*(.*)\*\*$", r"\1", text).strip(" :")
    return re.sub(r"\s+", " ", text)


class HtmlBlocks(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.blocks, self.buf, self.kind, self.pre = [], [], "para", False
        self.skip = 0

    def flush(self, kind=None):
        kind = kind or self.kind
        text = "".join(self.buf).replace("\xa0", " ").replace("\r", "")
        self.buf = []
        if kind == "code":
            if text.strip():
                self.blocks.append(("code", text.strip("\n")))
        else:
            lines = [re.sub(r"[ \t]+", " ", line).strip() for line in text.split("\n")]
            lines = [line for line in lines if line]
            if lines:
                self.blocks.append((kind, "\n".join(lines)))
        self.kind = "para"

    def handle_starttag(self, tag, attrs):
        tag = tag.lower()
        if tag in ("script", "style"):
            self.skip += 1
        elif self.skip or tag == "img":
            return
        elif tag in ("h1", "h2", "h3", "h4", "h5", "h6"):
            self.flush()
            self.kind = "heading"
        elif tag == "pre":
            self.flush()
            self.kind = "code"
            self.pre = True
        elif tag in ("p", "div", "tr", "table", "ul", "ol", "blockquote", "center"):
            self.flush()
        elif tag == "li":
            self.flush()
            self.buf.append("• ")
        elif tag == "br":
            self.buf.append("\n")
        elif tag in ("td", "th") and self.buf and not self.buf[-1].endswith("\n"):
            self.buf.append(" ")

    def handle_endtag(self, tag):
        tag = tag.lower()
        if tag in ("script", "style"):
            self.skip = max(0, self.skip - 1)
        elif self.skip:
            return
        elif tag == "pre":
            self.flush("code")
            self.pre = False
        elif tag in ("h1", "h2", "h3", "h4", "h5", "h6"):
            self.flush("heading")
        elif tag in ("p", "div", "tr", "table", "ul", "ol", "blockquote", "center", "li"):
            self.flush()

    def handle_data(self, data):
        if not self.skip:
            self.buf.append(data if self.pre else re.sub(r"\s*\n\s*", " ", data))


def old_blocks(raw):
    """The blocks of an HTML statement, with its raised and lowered letters kept."""
    def small(match):
        tag, inner = match.group(1), re.sub(r"<[^>]+>", "", match.group(2))
        if not inner.strip():
            return ""
        return script(html.unescape(inner), UP if tag.lower() == "sup" else DOWN, "^" if tag.lower() == "sup" else "_")

    raw = re.sub(r"<(sup|sub)>(.*?)(?:</\1>|(?=<[A-Za-z/]|$))", small, raw, flags=re.S | re.I)
    parser = HtmlBlocks()
    parser.feed(raw)
    parser.close()
    parser.flush()
    blocks = []
    for kind, text in parser.blocks:
        if kind == "heading":
            text = flat_heading(text)
            if text:
                blocks.append(("heading", text))
        elif kind == "code":
            blocks.append(("code", text))
        else:
            text = re.sub(r"\[\]", "", text)
            if text.strip():
                blocks.append(("para", text.strip()))
    return blocks


def new_blocks(state):
    """The blocks of a Markdown statement's draft state."""
    blocks = []
    for block in state.get("blocks") or []:
        kind, text = block.get("type") or "unstyled", block.get("text") or ""
        heading = flat_heading(text)
        if kind.startswith("header") or (kind in ("unstyled", "blockquote") and HEADING.match(heading)):
            if heading:
                blocks.append(("heading", heading))
        elif kind == "code-block":
            if text.strip():
                blocks.append(("code", text.strip("\n")))
        else:
            text = inline(text)
            if text.strip():
                blocks.append(("para", text.strip()))
    return blocks


def split_sections(blocks):
    """Story, input, output and constraint rules of the blocks of a statement."""
    story, given, wanted, limits = [], [], [], []
    section = "story"

    def add(target, text, code=False):
        if code:
            target.append(text.strip())
            return
        lines = [re.sub(r"\s+", " ", line).strip() for line in text.split("\n") if line.strip()]
        if lines:
            target.append(" ".join(lines))

    for kind, text in blocks:
        if kind == "heading":
            low = text.lower()
            if "constraint" in low or low.startswith("limit"):
                section = "limits"
            elif low.startswith("input"):
                section = "input"
            elif low.startswith("output"):
                section = "output"
            elif any(word in low for word in ("explanation", "example", "note")):
                section = "explain"
            elif low in ("problem", "the story", "introduction"):
                section = "story"
            else:
                section = "story"
                story.append(text)
            continue
        if section == "input":
            add(given, text, kind == "code")
        elif section == "output":
            add(wanted, text, kind == "code")
        elif section == "limits":
            lines = (text.split("\n") if kind == "code" else text.split("\n"))
            for line in lines:
                line = re.sub(r"\s+", " ", line).strip()
                # A hyphen is a bullet only before a space. Else it is the minus of a limit such as -80 ≤ A.
                line = re.sub(r"^(?:[•*]\s*|-\s+)", "", line)
                if line:
                    limits.append([line, "All test sets"])
        else:
            add(story, text, kind == "code")
    return story, "\n\n".join(given), "\n\n".join(wanted), limits


def parse_problem(problem):
    if problem.get("problem_statement_text_format") == "MARKDOWN":
        blocks = new_blocks(json.loads(problem["problem_statement_json_encoded_draftjs_state"]))
    else:
        blocks = old_blocks(problem.get("problem_statement") or "")
    story, given, wanted, limits = split_sections(blocks)
    sample_set = problem.get("problem_sample_test_case_set") or {}
    sample_in = sample_set.get("test_case_set_full_input")
    sample_out = sample_set.get("test_case_set_full_output")
    if sample_in is None or sample_out is None:
        edges = (sample_set.get("test_cases") or {}).get("edges") or []
        if len(edges) == 1:
            node = edges[0]["node"]
            sample_in = (node.get("test_case_input_length_capped_text_data") or {}).get("capped_text")
            sample_out = (node.get("test_case_output_length_capped_text_data") or {}).get("capped_text")
    samples = [[sample_in, sample_out]] if sample_in and sample_out else []
    return {
        "title": problem.get("problem_title") or "",
        "judger": problem.get("problem_judger_class") or "VERBATIM",
        "points": problem.get("point_value") or 0,
        "story": story,
        "input": given,
        "output": wanted,
        "limits": limits,
        "samples": samples,
    }


def seasons(years):
    """The years, and the contests of each, in the order they ran."""
    for year in years:
        answer = graphql(DOC_SEASON, {"series_vanity": SERIES, "season_vanity": str(year)})
        season = (answer.get("data") or {}).get("contestSeries", {}).get("contestSeason")
        if not season:
            continue
        contests = (season.get("season_contests") or {}).get("nodes") or []
        contests.sort(key=lambda c: (CONTEST_ORDER.index(c["contest_vanity"]) if c["contest_vanity"] in CONTEST_ORDER else 99))
        yield year, contests
        time.sleep(0.15)


def contest_problems(year, contest):
    """The problems of one contest, in index order."""
    answer = graphql(DOC_CONTEST, {"series_vanity": SERIES, "season_vanity": str(year), "contest_vanity": contest["contest_vanity"]})
    root = (answer.get("data") or {}).get("contestSeries", {}).get("contestSeason", {}).get("contest") or {}
    rows = {}
    for problem_set in root.get("ordered_problem_sets") or []:
        for item in problem_set.get("ordered_problems_with_display_indices") or []:
            p = item["problem"]
            rows[item["display_index"]] = {"id": root.get("id") or contest["id"], "index": item["display_index"], "title": p.get("problem_title") or ""}
    return root, [rows[k] for k in sorted(rows)]


def fetch_problem(year, round_vanity, contest, entry):
    """One problem's full statement and samples."""
    answer = graphql(DOC_PROBLEM, {
        "contest_id": contest["id"], "series_vanity": SERIES, "display_index": entry["index"],
        "participation_type": "UNTIMED_PRACTICE", "can_submit": True,
    })
    raw = ((answer.get("data") or {}).get("contest") or {}).get("problem")
    if not raw:
        raise RuntimeError(f"no problem {year}/{round_vanity}/{entry['index']}")
    parsed = parse_problem(raw)
    code = ROUND_CODE.get(round_vanity, round_vanity.replace("-", ""))
    problem_id = f"{year}{code}-{entry['index']}"
    return problem_id, {
        "year": year,
        "round": round_vanity,
        "round_name": contest["name"],
        "contest": contest["id"],
        "index": entry["index"],
        "title": parsed["title"] or entry["title"],
        "points": parsed["points"],
        "judger": parsed["judger"],
        "story": parsed["story"],
        "input": parsed["input"],
        "output": parsed["output"],
        "limits": parsed["limits"],
        "samples": parsed["samples"],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--years", nargs="+", type=int, default=YEARS)
    parser.add_argument("--out", type=pathlib.Path, default=OUT)
    args = parser.parse_args()

    jobs = []
    for year, contests in seasons(args.years):
        for contest in contests:
            if contest["contest_vanity"] not in ROUND_CODE:
                continue
            _, entries = contest_problems(year, contest)
            for entry in entries:
                jobs.append((year, contest["contest_vanity"], contest, entry))
            time.sleep(0.15)
        print(f"{year}: {len(jobs)} problems so far", flush=True)

    out = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        tasks = [pool.submit(fetch_problem, *job) for job in jobs]
        for i, task in enumerate(tasks):
            problem_id, problem = task.result()
            out[problem_id] = problem
            if (i + 1) % 40 == 0:
                print(f"  read {i + 1}/{len(jobs)}", flush=True)
    # Keep each contest's own problem order, as the archive lists it.
    order = {f"{year}/{round_vanity}/{entry['index']}": i for i, (year, round_vanity, _, entry) in enumerate(jobs)}
    ordered = dict(sorted(out.items(), key=lambda item: order[f"{item[1]['year']}/{item[1]['round']}/{item[1]['index']}"]))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(ordered, ensure_ascii=False, indent=1) + "\n")
    print(f"wrote {args.out.relative_to(ROOT) if args.out.is_relative_to(ROOT) else args.out}: {len(ordered)} problems")


if __name__ == "__main__":
    main()
