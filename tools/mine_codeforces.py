#!/usr/bin/env python3
"""Mine and stratify ~1,200 real Codeforces problems from open-r1/codeforces.

Streams only metadata, statements, tags, ratings, and sample examples from the
HuggingFace `open-r1/codeforces` (`verifiable/train`) Parquet shards via HTTP
Range requests (avoiding multi-GB `official_tests` payloads), cleans LaTeX into
readable Unicode math, deduplicates Div1/Div2 aliases, stratifies across all 12
Victorian London districts in `tools/packs/london_districts.json` and across
rating tiers, and writes 12 balanced shards:
  tools/packs/codeforces/shards/shard_01.json .. shard_12.json

Usage:
  /Users/ayushdewan/.local/bin/uv run --with pyarrow --with requests \
      python3 tools/mine_codeforces.py
"""
from __future__ import annotations

import argparse
import io
import json
import math
import pathlib
import re
import sys
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from typing import Any

import pyarrow.parquet as pq
import requests

ROOT = pathlib.Path(__file__).resolve().parent.parent
DISTRICTS_PATH = ROOT / "tools" / "packs" / "london_districts.json"
SHARDS_DIR = ROOT / "tools" / "packs" / "codeforces" / "shards"
HF_PARQUET_API = "https://huggingface.co/api/datasets/open-r1/codeforces/parquet/verifiable/train"

PARQUET_COLUMNS = [
    "id",
    "aliases",
    "contest_id",
    "index",
    "time_limit",
    "memory_limit",
    "title",
    "description",
    "input_format",
    "output_format",
    "interaction_format",
    "examples",
    "rating",
    "tags",
    "contest_start_year",
    "input_mode",
    "executable",
    "generated_checker",
]

# Overall rating buckets requested for stratification.
RATING_TIERS = [
    ("800-1100", 800, 1100),
    ("1200-1500", 1200, 1500),
    ("1600-1900", 1600, 1900),
    ("2000-2300", 2000, 2300),
    ("2400+", 2400, 2800),
]

# Curated tier labels expected by @cf-curator-1..12.
def curator_tier_label(rating: int) -> str:
    if rating <= 1100:
        return "Apprentice 800–1100"
    if rating <= 1500:
        return "Journeyman 1200–1500"
    if rating <= 1900:
        return "Artificer 1600–1900"
    return "Master 2000+"


# District rating bounds (from london_districts.json) and primary tag matching priority.
# Ordered from most specific domain to broadest domain so niche districts aren't
# starved by ubiquitous tags like `greedy`, `math`, or `implementation`.
DISTRICT_TAG_RULES: list[tuple[int, set[str]]] = [
    (11, {"geometry", "games"}),
    (9, {"string suffix structures", "expression parsing", "strings"}),
    (5, {"trees"}),
    (8, {"combinatorics", "probabilities"}),
    (4, {"shortest paths", "dsu", "graph matchings", "2-sat", "flows", "graphs", "dfs and similar"}),
    (6, {"data structures", "hashing"}),
    (3, {"dp", "divide and conquer"}),
    (2, {"binary search", "two pointers", "ternary search"}),
    (10, {"bitmasks", "constructive algorithms", "interactive", "brute force"}),
    (7, {"number theory", "matrices", "fft", "chinese remainder theorem", "math"}),
    (1, {"sortings", "greedy", "implementation"}),
]

# Tags considered distinct algorithmic domains for District 12 ("Grandmaster Synthesis").
MASTERY_CORE_TAGS = {"meet-in-the-middle", "schedules", "flows"}

SUPERSCRIPT_MAP = str.maketrans("0123456789+-nijk", "⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻ⁿⁱʲᵏ")
SUBSCRIPT_MAP = str.maketrans("0123456789+-", "₀₁₂₃₄₅₆₇₈₉₊₋")


class HttpRangeFile(io.RawIOBase):
    """Seekable HTTP Range reader for remote Parquet files."""

    def __init__(self, url: str, timeout: int = 60) -> None:
        self.sess = requests.Session()
        self.timeout = timeout
        head = self.sess.head(url, allow_redirects=True, timeout=30)
        head.raise_for_status()
        self.url = head.url
        self.size = int(head.headers["content-length"])
        self.pos = 0

    def readable(self) -> bool:
        return True

    def seekable(self) -> bool:
        return True

    def tell(self) -> int:
        return self.pos

    def seek(self, offset: int, whence: int = io.SEEK_SET) -> int:
        if whence == io.SEEK_SET:
            self.pos = offset
        elif whence == io.SEEK_CUR:
            self.pos += offset
        elif whence == io.SEEK_END:
            self.pos = self.size + offset
        else:
            raise ValueError(f"Unsupported whence: {whence}")
        self.pos = max(0, min(self.size, self.pos))
        return self.pos

    def read(self, size: int = -1) -> bytes:
        if size == 0 or self.pos >= self.size:
            return b""
        end = self.size - 1 if size < 0 else min(self.size - 1, self.pos + size - 1)
        resp = self.sess.get(
            self.url,
            headers={"Range": f"bytes={self.pos}-{end}"},
            timeout=self.timeout,
        )
        resp.raise_for_status()
        data = resp.content
        self.pos += len(data)
        return data

    def readinto(self, b: bytearray) -> int:
        data = self.read(len(b))
        n = len(data)
        b[:n] = data
        return n


def fetch_all_rows(cache_path: pathlib.Path | None = None) -> list[dict[str, Any]]:
    if cache_path and cache_path.exists():
        print(f"Loading cached raw rows from {cache_path}...", flush=True)
        return json.loads(cache_path.read_text(encoding="utf-8"))

    print(f"Listing Parquet shards from {HF_PARQUET_API}...", flush=True)
    resp = requests.get(HF_PARQUET_API, timeout=30)
    resp.raise_for_status()
    urls: list[str] = resp.json()
    print(f"Streaming lightweight columns from {len(urls)} Parquet shards...", flush=True)

    def _read_one(idx_url: tuple[int, str]) -> list[dict[str, Any]]:
        idx, url = idx_url
        pf = pq.ParquetFile(HttpRangeFile(url))
        rows = pf.read(columns=PARQUET_COLUMNS).to_pylist()
        print(f"  shard {idx}: {len(rows)} rows", flush=True)
        return rows

    all_rows: list[dict[str, Any]] = []
    with ThreadPoolExecutor(max_workers=5) as pool:
        for batch in pool.map(_read_one, enumerate(urls)):
            all_rows.extend(batch)

    print(f"Fetched {len(all_rows)} total verifiable rows.", flush=True)
    if cache_path:
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        cache_path.write_text(json.dumps(all_rows, ensure_ascii=False), encoding="utf-8")
    return all_rows


def _clean_latex_expr(expr: str) -> str:
    s = expr.strip()
    # Unwrap common formatting macros
    for _ in range(3):
        s = re.sub(r"\\(?:text|textrm|textbf|texttt|mathrm|mathbf|mathit|mathtt|mathsf|operatorname|mathcal|mathbb|overrightarrow|overline|underline)\s*\{([^{}]*)\}", r"\1", s)
        s = re.sub(r"\\(?:d|t)?frac\s*\{([^{}]+)\}\s*\{([^{}]+)\}", r"(\1)/(\2)", s)
        s = re.sub(r"\\binom\s*\{([^{}]+)\}\s*\{([^{}]+)\}", r"C(\1, \2)", s)
        s = re.sub(r"\\sqrt\s*\{([^{}]+)\}", r"√(\1)", s)
        s = re.sub(r"\\overset\s*\{([^{}]*)\}\s*\{([^{}]*)\}", r"\2", s)

    replacements = [
        (r"\\limits(?![a-zA-Z])", ""),
        (r"\\quad(?![a-zA-Z])", " "),
        (r"\\qquad(?![a-zA-Z])", " "),
        (r"\\equiv(?![a-zA-Z])", "≡"),
        (r"\\mid(?![a-zA-Z])", "|"),
        (r"\\lt(?![a-zA-Z])", "<"),
        (r"\\gt(?![a-zA-Z])", ">"),
        (r"\\le(?![a-zA-Z])", "≤"),
        (r"\\leq(?![a-zA-Z])", "≤"),
        (r"\\ge(?![a-zA-Z])", "≥"),
        (r"\\geq(?![a-zA-Z])", "≥"),
        (r"\\ne(?![a-zA-Z])", "≠"),
        (r"\\neq(?![a-zA-Z])", "≠"),
        (r"\\not\s*=", "≠"),
        (r"\\times(?![a-zA-Z])", "×"),
        (r"\\cdot(?![a-zA-Z])", "·"),
        (r"\\cdots(?![a-zA-Z])", "…"),
        (r"\\ldots(?![a-zA-Z])", "…"),
        (r"\\dots(?![a-zA-Z])", "…"),
        (r"\\pm(?![a-zA-Z])", "±"),
        (r"\\infty(?![a-zA-Z])", "∞"),
        (r"\\in(?![a-zA-Z])", "∈"),
        (r"\\notin(?![a-zA-Z])", "∉"),
        (r"\\subseteq(?![a-zA-Z])", "⊆"),
        (r"\\subset(?![a-zA-Z])", "⊂"),
        (r"\\cup(?![a-zA-Z])", "∪"),
        (r"\\cap(?![a-zA-Z])", "∩"),
        (r"\\oplus(?![a-zA-Z])", "⊕"),
        (r"\\land(?![a-zA-Z])", "∧"),
        (r"\\lor(?![a-zA-Z])", "∨"),
        (r"\\longrightarrow(?![a-zA-Z])", "→"),
        (r"\\to(?![a-zA-Z])", "→"),
        (r"\\rightarrow(?![a-zA-Z])", "→"),
        (r"\\leftarrow(?![a-zA-Z])", "←"),
        (r"\\leftrightarrow(?![a-zA-Z])", "↔"),
        (r"\\Rightarrow(?![a-zA-Z])", "⇒"),
        (r"\\lfloor(?![a-zA-Z])", "⌊"),
        (r"\\rfloor(?![a-zA-Z])", "⌋"),
        (r"\\lceil(?![a-zA-Z])", "⌈"),
        (r"\\rceil(?![a-zA-Z])", "⌉"),
        (r"\\sum(?![a-zA-Z])", "∑"),
        (r"\\prod(?![a-zA-Z])", "∏"),
        (r"\\bmod(?![a-zA-Z])", " mod "),
        (r"\\mod(?![a-zA-Z])", " mod "),
        (r"\\pmod\s*\{([^{}]+)\}", r" (mod \1)"),
        (r"\\gcd(?![a-zA-Z])", "gcd"),
        (r"\\min(?![a-zA-Z])", "min"),
        (r"\\max(?![a-zA-Z])", "max"),
        (r"\\log(?![a-zA-Z])", "log"),
        (r"\\sin(?![a-zA-Z])", "sin"),
        (r"\\cos(?![a-zA-Z])", "cos"),
        (r"\\pi(?![a-zA-Z])", "π"),
        (r"\\varphi(?![a-zA-Z])", "φ"),
        (r"\\phi(?![a-zA-Z])", "φ"),
        (r"\\alpha(?![a-zA-Z])", "α"),
        (r"\\beta(?![a-zA-Z])", "β"),
        (r"\\gamma(?![a-zA-Z])", "γ"),
        (r"\\delta(?![a-zA-Z])", "δ"),
        (r"\\epsilon(?![a-zA-Z])", "ε"),
        (r"\\varepsilon(?![a-zA-Z])", "ε"),
        (r"\\dagger(?![a-zA-Z])", "†"),
        (r"\\left\b", ""),
        (r"\\right\b", ""),
        (r"\\left(?=[(\[{|.])", ""),
        (r"\\right(?=[)\]}|.])", ""),
        (r"\\,|\\;|\\:|\\!", " "),
        (r"\\\{", "{"),
        (r"\\\}", "}"),
        (r"\\%", "%"),
        (r"\\_", "_"),
        (r"\\&", "&"),
    ]
    for pat, rep in replacements:
        s = re.sub(pat, rep, s)

    # Convert simple powers like 10^{9} or 10^6 or 2^{n} into superscripts
    def _sup(m: re.Match[str]) -> str:
        base, exp = m.group(1), m.group(2)
        if re.fullmatch(r"[0-9+\-n]+", exp):
            return base + exp.translate(SUPERSCRIPT_MAP)
        return f"{base}^{exp}"

    s = re.sub(r"(\b(?:10|2|n|m|k))\^\{([0-9+\-n]{1,3})\}", _sup, s)
    s = re.sub(r"(\b(?:10|2))\^([0-9])", _sup, s)

    # Simplify simple subscripts a_{i} -> a_i, a_{i,j} -> a[i,j]
    s = re.sub(r"([A-Za-z])_\{([A-Za-z0-9])\}", r"\1_\2", s)
    s = re.sub(r"([A-Za-z])_\{([A-Za-z0-9,+\- ]{2,8})\}", r"\1[\2]", s)

    # Strip remaining braces around single tokens
    s = re.sub(r"\{([A-Za-z0-9_≤≥≠·×+-]+)\}", r"\1", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def problem_series_key(contest_id: str, title: str) -> tuple[str, str]:
    """Normalize Easy/Medium/Hard multi-version titles within the same contest."""
    base = re.sub(r"\s*\((?:easy|hard|medium|simple|difficult|version)[^)]*\)\s*$", "", title, flags=re.I)
    return (contest_id, re.sub(r"\W+", "", base.lower()))


def clean_text(raw: str | None) -> str:
    if not raw:
        return ""
    s = raw.replace("\r\n", "\n").replace("\r", "\n")
    s = s.replace("\u00a0", " ").replace("\u200b", "")
    # Replace Codeforces $$$...$$$ and standard $...$ math spans
    s = re.sub(r"\$\$\$(.+?)\$\$\$", lambda m: _clean_latex_expr(m.group(1)), s, flags=re.S)
    s = re.sub(r"\$([^$\n]{1,120})\$", lambda m: _clean_latex_expr(m.group(1)), s)
    # Clean stray HTML entities / markdown whitespace
    s = s.replace("&lt;", "<").replace("&gt;", ">").replace("&amp;", "&").replace("&quot;", '"')
    # Collapse excess spaces per line while preserving paragraph breaks
    lines = [re.sub(r"[ \t]+", " ", ln).strip() for ln in s.split("\n")]
    out_lines: list[str] = []
    blank_run = 0
    for ln in lines:
        if not ln:
            blank_run += 1
            if blank_run == 1 and out_lines:
                out_lines.append("")
        else:
            blank_run = 0
            out_lines.append(ln)
    return "\n".join(out_lines).strip()


def truncate_clean(text: str, max_chars: int) -> str:
    if len(text) <= max_chars:
        return text
    cut = text[: max_chars - 1]
    # Prefer cutting at paragraph or sentence boundary
    for sep in ("\n\n", ". ", "! ", "? ", "\n", " "):
        idx = cut.rfind(sep)
        if idx >= int(max_chars * 0.55):
            return cut[: idx + (1 if sep in (". ", "! ", "? ") else 0)].rstrip() + "…"
    return cut.rstrip() + "…"


def clean_title(raw_title: str | None, index: str) -> str:
    if not raw_title:
        return ""
    t = clean_text(raw_title)
    # Strip redundant leading "A. " or "B1. " prefix if present
    t = re.sub(rf"^{re.escape(index)}\.\s+", "", t, flags=re.I)
    t = re.sub(r"^[A-Z][0-9]?\.\s+", "", t)
    return t.strip()


def is_readable_english(text: str) -> bool:
    if not text or len(text) < 40:
        return False
    # Reject statements referencing images / embedded html / broken media
    lowered = text.lower()
    if any(tok in lowered for tok in ("![", "<img", "http://", "https://", ".png", ".jpg", ".gif", "<table")):
        return False
    # Reject Cyrillic or CJK text
    if re.search(r"[\u0400-\u04ff\u4e00-\u9fff\u3040-\u30ff]", text):
        return False
    # Must contain reasonable ASCII letter ratio
    ascii_letters = sum(1 for c in text if "a" <= c.lower() <= "z")
    return ascii_letters / max(1, len(text)) >= 0.45


def normalize_test_io(s: str) -> str:
    lines = [ln.rstrip() for ln in s.replace("\r\n", "\n").replace("\r", "\n").split("\n")]
    while lines and not lines[0]:
        lines.pop(0)
    while lines and not lines[-1]:
        lines.pop()
    return "\n".join(lines)


def extract_clean_tests(examples: Any) -> list[list[str]]:
    if not examples or not isinstance(examples, list):
        return []
    tests: list[list[str]] = []
    total_chars = 0
    for ex in examples:
        if not isinstance(ex, dict):
            continue
        inp = ex.get("input")
        out = ex.get("output")
        if not isinstance(inp, str) or not isinstance(out, str):
            continue
        inp_c = normalize_test_io(inp)
        out_c = normalize_test_io(out)
        if not inp_c or not out_c:
            continue
        if len(inp_c) >= 400 or len(out_c) >= 400:
            continue
        if total_chars + len(inp_c) + len(out_c) > 1050 and tests:
            break
        tests.append([inp_c, out_c])
        total_chars += len(inp_c) + len(out_c)
        if len(tests) >= 3:
            break
    return tests


def parse_rating_band(band: str) -> tuple[int, int]:
    nums = [int(x) for x in re.findall(r"\d+", band)]
    if len(nums) >= 2:
        return nums[0], nums[1]
    return 800, 2800


def candidate_districts(tags: list[str], rating: int) -> list[int]:
    """Return ordered candidate district IDs (1..12) for a problem, best first."""
    tag_set = set(tags)
    cands: list[int] = []

    # District 12: Grandmaster Synthesis (2000-2800):
    # - explicit mastery tags (meet-in-the-middle, schedules, flows) at rating >= 2000
    # - OR multi-topic synthesis problems (rating >= 2200 and >= 3 distinct tags)
    if rating >= 2000 and (tag_set & MASTERY_CORE_TAGS):
        cands.append(12)
    elif rating >= 2200 and len(tag_set) >= 3:
        cands.append(12)

    for did, rule_tags in DISTRICT_TAG_RULES:
        if tag_set & rule_tags:
            if did not in cands:
                cands.append(did)

    # Also allow high-rated 2000+ problems with >= 2 tags as secondary fallback for District 12
    if rating >= 2000 and len(tag_set) >= 2 and 12 not in cands:
        cands.append(12)

    return cands


def quality_score(item: dict[str, Any]) -> float:
    """Higher score = cleaner, more playable, more iconic Codeforces problem."""
    score = 0.0
    # Prefer deterministic exact-match stdout (no custom checker required)
    if not item["has_custom_checker"]:
        score += 35.0
    # Prefer 2-3 clean sample tests (1 is still fine, e.g. multi-testcase problems)
    nt = len(item["tests"])
    score += {1: 8.0, 2: 20.0, 3: 24.0}.get(nt, 0.0)
    # Prefer modern well-edited contests (2017..2024)
    year = item["_year"]
    if 2018 <= year <= 2024:
        score += 18.0
    elif 2015 <= year <= 2017:
        score += 10.0
    elif 2012 <= year <= 2014:
        score += 4.0
    # Prefer crisp, readable statement length (not too terse, not a 4-page novel)
    dlen = item["_desc_len"]
    if 180 <= dlen <= 1100:
        score += 16.0
    elif 1100 < dlen <= 1800:
        score += 9.0
    elif dlen > 2600:
        score -= 10.0
    # Penalize residual raw LaTeX backslashes
    bs = item["statement_snippet"].count("\\") + item["input_format"].count("\\")
    score -= bs * 4.0
    # Prefer crisp titles
    if 3 <= len(item["title"]) <= 38:
        score += 6.0
    # Small deterministic tie-breaker on contest_id
    try:
        score += (int(item["contest_id"]) % 1000) * 0.0001
    except ValueError:
        pass
    return score


def load_districts() -> dict[int, dict[str, Any]]:
    data = json.loads(DISTRICTS_PATH.read_text(encoding="utf-8"))
    out: dict[int, dict[str, Any]] = {}
    for d in data["districts"]:
        ch = int(d["chapter"])
        if ch >= 1:
            out[ch] = d
    assert len(out) == 12, f"Expected 12 Codeforces districts, found {len(out)}"
    return out


def build_clean_pool(raw_rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    seen_ids: set[str] = set()
    seen_aliases: set[str] = set()
    seen_fingerprints: set[tuple[str, int]] = set()
    pool: list[dict[str, Any]] = []

    for row in raw_rows:
        if row.get("input_mode") != "stdio":
            continue
        if row.get("interaction_format"):
            continue
        if row.get("executable") is False:
            continue

        contest_id = str(row.get("contest_id") or "").strip()
        index = str(row.get("index") or "").strip()
        if not contest_id.isdigit() or not re.fullmatch(r"[A-Za-z][A-Za-z0-9]*", index):
            continue
        pid = f"{contest_id}{index}"
        if re.search(r"[/:,\s]", pid):
            continue

        # Rating filter
        rating_raw = row.get("rating")
        if rating_raw is None:
            continue
        try:
            rating = int(rating_raw)
        except (TypeError, ValueError):
            continue
        if not (800 <= rating <= 2800):
            continue

        # Tags filter
        raw_tags = row.get("tags") or []
        tags = []
        for t in raw_tags:
            if not isinstance(t, str):
                continue
            tl = t.strip().lower()
            if not tl or tl.startswith("*"):
                continue
            if tl not in tags:
                tags.append(tl)
        if not tags:
            continue

        # Title & statements
        title = clean_title(row.get("title"), index)
        if not title or len(title) < 2 or len(title) > 90:
            continue
        desc_raw = row.get("description") or ""
        in_raw = row.get("input_format") or ""
        out_raw = row.get("output_format") or ""
        if not is_readable_english(desc_raw) or not in_raw.strip() or not out_raw.strip():
            continue
        if len(desc_raw) > 4500:
            continue

        # Clean sample tests
        tests = extract_clean_tests(row.get("examples"))
        if not tests:
            continue

        # Deduplicate ID, aliases, and Div1/Div2 mirror title+rating
        norm_aliases = {pid}
        raw_id = str(row.get("id") or "")
        if raw_id:
            norm_aliases.add(re.sub(r"[/:,\s]", "", raw_id))
        for al in (row.get("aliases") or []):
            if isinstance(al, str) and al.strip():
                norm_aliases.add(re.sub(r"[/:,\s]", "", al.strip()))

        fp = (re.sub(r"\W+", "", title.lower()), rating)
        if pid in seen_ids or (norm_aliases & seen_aliases) or fp in seen_fingerprints:
            continue
        seen_ids.add(pid)
        seen_aliases.update(norm_aliases)
        seen_fingerprints.add(fp)

        # Limits
        tl_sec = row.get("time_limit")
        try:
            ms = int(round(float(tl_sec) * 1000)) if tl_sec else 2000
        except (TypeError, ValueError):
            ms = 2000
        ms = max(500, min(10000, ms))

        ml_mb = row.get("memory_limit")
        try:
            mb = int(round(float(ml_mb))) if ml_mb else 256
        except (TypeError, ValueError):
            mb = 256
        mb = max(64, min(1024, mb))

        desc_clean = clean_text(desc_raw)
        in_clean = clean_text(in_raw)
        out_clean = clean_text(out_raw)
        if len(desc_clean) < 50:
            continue

        cands = candidate_districts(tags, rating)
        if not cands:
            continue

        item: dict[str, Any] = {
            "id": pid,
            "contest_id": contest_id,
            "index": index,
            "title": title,
            "rating": rating,
            "tier": curator_tier_label(rating),
            "district_id": cands[0],
            "tags": tags[:4],
            "ms": ms,
            "mb": mb,
            "has_custom_checker": bool(row.get("generated_checker")),
            "url": f"https://codeforces.com/problemset/problem/{contest_id}/{index}",
            "statement_snippet": truncate_clean(desc_clean, 900),
            "input_format": truncate_clean(in_clean, 420),
            "output_format": truncate_clean(out_clean, 320),
            "samples": len(tests),
            "tests": tests,
            "_cands": cands,
            "_year": int(row.get("contest_start_year") or 2015),
            "_desc_len": len(desc_clean),
        }
        item["_score"] = quality_score(item)
        pool.append(item)

    return pool


def rating_tier_name(rating: int) -> str:
    for name, lo, hi in RATING_TIERS:
        if lo <= rating <= hi:
            return name
    return "2400+"


def select_stratified(
    pool: list[dict[str, Any]],
    districts: dict[int, dict[str, Any]],
    per_district: int = 100,
) -> dict[int, list[dict[str, Any]]]:
    """Select `per_district` problems per district (1..12) balanced across rating tiers."""
    # District-specific rating tier target proportions (sum to per_district=100)
    # strictly respecting each district's london_districts.json rating_band while
    # achieving a balanced global spread across 800-1100, 1200-1500, 1600-1900, 2000-2300, 2400+.
    tier_targets: dict[int, dict[str, int]] = {
        1:  {"800-1100": 42, "1200-1500": 32, "1600-1900": 20, "2000-2300": 6,  "2400+": 0},   # Sorting & Greedy (800-2000)
        2:  {"800-1100": 24, "1200-1500": 32, "1600-1900": 26, "2000-2300": 18, "2400+": 0},   # Binary Search & Two Pointers (1000-2200)
        3:  {"800-1100": 18, "1200-1500": 26, "1600-1900": 26, "2000-2300": 20, "2400+": 10},  # DP (1000-2400)
        4:  {"800-1100": 12, "1200-1500": 24, "1600-1900": 28, "2000-2300": 24, "2400+": 12},  # Graphs (1100-2400)
        5:  {"800-1100": 0,  "1200-1500": 26, "1600-1900": 32, "2000-2300": 28, "2400+": 14},  # Trees (1200-2400)
        6:  {"800-1100": 0,  "1200-1500": 24, "1600-1900": 28, "2000-2300": 28, "2400+": 20},  # Data Structures (1200-2500)
        7:  {"800-1100": 36, "1200-1500": 26, "1600-1900": 20, "2000-2300": 12, "2400+": 6},   # Math & NT (900-2400)
        8:  {"800-1100": 0,  "1200-1500": 20, "1600-1900": 30, "2000-2300": 30, "2400+": 20},  # Combinatorics & Prob (1300-2500)
        9:  {"800-1100": 0,  "1200-1500": 28, "1600-1900": 30, "2000-2300": 26, "2400+": 16},  # Strings & Parsing (1200-2400)
        10: {"800-1100": 36, "1200-1500": 28, "1600-1900": 22, "2000-2300": 14, "2400+": 0},   # Bitmasks & Constructive (900-2200)
        11: {"800-1100": 0,  "1200-1500": 24, "1600-1900": 30, "2000-2300": 28, "2400+": 18},  # Geometry & Games (1200-2500)
        12: {"800-1100": 0,  "1200-1500": 0,  "1600-1900": 0,  "2000-2300": 42, "2400+": 58},  # Grandmaster Synthesis (2000-2800)
    }

    # Scale targets if per_district != 100
    if per_district != 100:
        for did, mp in tier_targets.items():
            scaled = {k: int(round(v * per_district / 100.0)) for k, v in mp.items()}
            diff = per_district - sum(scaled.values())
            if diff != 0:
                max_k = max(scaled, key=lambda k: scaled[k])
                scaled[max_k] += diff
            tier_targets[did] = scaled

    # Order districts scarcest-first so narrow domains claim their best candidates first
    scarce_order = [12, 11, 8, 9, 5, 2, 4, 6, 3, 10, 7, 1]

    selected: dict[int, list[dict[str, Any]]] = {did: [] for did in range(1, 13)}
    used_ids: set[str] = set()
    used_series: set[tuple[str, str]] = set()

    # Pre-parse district bands (allow a small +/-100 grace on fallback)
    bands = {did: parse_rating_band(districts[did]["rating_band"]) for did in range(1, 13)}

    def _pick_for_district(did: int, allow_secondary: bool, strict_band: bool) -> None:
        lo_band, hi_band = bands[did]
        need_by_tier = Counter(tier_targets[did])
        for it in selected[did]:
            need_by_tier[rating_tier_name(it["rating"])] -= 1

        # Build candidate buckets by rating tier
        buckets: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for item in pool:
            if item["id"] in used_ids:
                continue
            if problem_series_key(item["contest_id"], item["title"]) in used_series:
                continue
            cands = item["_cands"]
            if not allow_secondary and cands[0] != did:
                continue
            if allow_secondary and did not in cands:
                continue
            r = item["rating"]
            if strict_band and not (lo_band <= r <= hi_band):
                continue
            tname = rating_tier_name(r)
            if need_by_tier[tname] > 0:
                # Prefer primary matches over secondary matches
                rank_bonus = 25.0 if cands[0] == did else (10.0 if cands.index(did) == 1 else 0.0)
                buckets[tname].append((item["_score"] + rank_bonus, item))

        # Within each tier, also spread across individual 100-point ratings (e.g. 1200, 1300, 1400, 1500)
        for tname, want in list(need_by_tier.items()):
            if want <= 0 or not buckets[tname]:
                continue
            # Group by exact rating, sorted by score desc
            by_exact: dict[int, list[dict[str, Any]]] = defaultdict(list)
            for sc, it in sorted(buckets[tname], key=lambda x: x[0], reverse=True):
                by_exact[it["rating"]].append(it)
            exact_keys = sorted(by_exact.keys())
            taken = 0
            while taken < want and exact_keys:
                next_keys = []
                for rk in exact_keys:
                    if taken >= want:
                        break
                    lst = by_exact[rk]
                    while lst and (
                        lst[0]["id"] in used_ids
                        or problem_series_key(lst[0]["contest_id"], lst[0]["title"]) in used_series
                    ):
                        lst.pop(0)
                    if lst:
                        chosen = lst.pop(0)
                        used_ids.add(chosen["id"])
                        used_series.add(problem_series_key(chosen["contest_id"], chosen["title"]))
                        chosen_copy = {k: v for k, v in chosen.items() if not k.startswith("_")}
                        chosen_copy["district_id"] = did
                        selected[did].append(chosen_copy)
                        taken += 1
                    if lst:
                        next_keys.append(rk)
                exact_keys = next_keys

    # Pass 1: primary district match within exact rating band
    for did in scarce_order:
        _pick_for_district(did, allow_secondary=False, strict_band=True)
    # Pass 2: secondary district match within exact rating band
    for did in scarce_order:
        _pick_for_district(did, allow_secondary=True, strict_band=True)
    # Pass 3: relax band slightly for any remaining tier deficits
    for did in scarce_order:
        _pick_for_district(did, allow_secondary=True, strict_band=False)

    # Pass 4: top up any district still short of per_district from any available matching tier
    for did in scarce_order:
        if len(selected[did]) >= per_district:
            continue
        lo_band, hi_band = bands[did]
        extras = []
        for item in pool:
            if item["id"] in used_ids:
                continue
            if problem_series_key(item["contest_id"], item["title"]) in used_series:
                continue
            if did not in item["_cands"]:
                continue
            in_band = 1 if lo_band <= item["rating"] <= hi_band else 0
            primary = 1 if item["_cands"][0] == did else 0
            extras.append((in_band, primary, item["_score"], item))
        extras.sort(key=lambda x: (x[0], x[1], x[2]), reverse=True)
        for _, _, _, chosen in extras:
            if len(selected[did]) >= per_district:
                break
            used_ids.add(chosen["id"])
            used_series.add(problem_series_key(chosen["contest_id"], chosen["title"]))
            chosen_copy = {k: v for k, v in chosen.items() if not k.startswith("_")}
            chosen_copy["district_id"] = did
            selected[did].append(chosen_copy)

    # Sort each district cleanly ascending by (rating, int(contest_id), index)
    for did in range(1, 13):
        selected[did].sort(key=lambda p: (p["rating"], int(p["contest_id"]), p["index"]))

    return selected


def write_shards(
    selected: dict[int, list[dict[str, Any]]],
    districts: dict[int, dict[str, Any]],
) -> None:
    SHARDS_DIR.mkdir(parents=True, exist_ok=True)
    for did in range(1, 13):
        d = districts[did]
        probs = selected[did]
        payload = {
            "shard": did,
            "district_id": did,
            "district_slug": d["id"],
            "district_title": d["title"],
            "district_topic": d["topic"],
            "rating_band": d["rating_band"],
            "count": len(probs),
            "problems": probs,
        }
        out_path = SHARDS_DIR / f"shard_{did:02d}.json"
        out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def print_summary(
    selected: dict[int, list[dict[str, Any]]],
    districts: dict[int, dict[str, Any]],
) -> None:
    total = sum(len(v) for v in selected.values())
    all_ids = [p["id"] for v in selected.values() for p in v]
    assert len(all_ids) == len(set(all_ids)), "Duplicate IDs detected!"

    global_tiers = Counter()
    checker_free = 0
    total_tests = 0

    print("\n=== Codeforces Mining Summary ===")
    print(f"Total problems mined: {total} (unique IDs: {len(set(all_ids))})")
    print(f"{'Shard':<8} {'District':<30} {'Count':>5} {'800-11':>7} {'12-15':>6} {'16-19':>6} {'20-23':>6} {'2400+':>6} {'Min-Max':>11} {'SizeKB':>7}")
    for did in range(1, 13):
        probs = selected[did]
        tc = Counter(rating_tier_name(p["rating"]) for p in probs)
        for k, v in tc.items():
            global_tiers[k] += v
        checker_free += sum(1 for p in probs if not p["has_custom_checker"])
        total_tests += sum(len(p["tests"]) for p in probs)
        rmin = min(p["rating"] for p in probs)
        rmax = max(p["rating"] for p in probs)
        sz_kb = (SHARDS_DIR / f"shard_{did:02d}.json").stat().st_size // 1024
        print(
            f"shard_{did:02d} {districts[did]['title']:<30} {len(probs):>5} "
            f"{tc['800-1100']:>7} {tc['1200-1500']:>6} {tc['1600-1900']:>6} "
            f"{tc['2000-2300']:>6} {tc['2400+']:>6} {rmin:>4}-{rmax:<4}  {sz_kb:>5}KB"
        )
    print("-" * 102)
    print(
        f"{'TOTAL':<39} {total:>5} "
        f"{global_tiers['800-1100']:>7} {global_tiers['1200-1500']:>6} {global_tiers['1600-1900']:>6} "
        f"{global_tiers['2000-2300']:>6} {global_tiers['2400+']:>6}"
    )
    print(f"Deterministic exact-match (no custom checker): {checker_free}/{total} ({100.0*checker_free/total:.1f}%)")
    print(f"Total clean sample tests: {total_tests} (avg {total_tests/total:.2f}/problem)")


def main() -> None:
    ap = argparse.ArgumentParser(description="Mine Codeforces problems from open-r1/codeforces")
    ap.add_argument("--per-district", type=int, default=100, help="Problems per district (default: 100 -> 1,200 total)")
    ap.add_argument("--cache", type=pathlib.Path, default=None, help="Optional local cache JSON for raw rows")
    args = ap.parse_args()

    districts = load_districts()
    raw_rows = fetch_all_rows(cache_path=args.cache)
    pool = build_clean_pool(raw_rows)
    print(f"Clean deduplicated candidate pool: {len(pool)} problems", flush=True)

    selected = select_stratified(pool, districts, per_district=args.per_district)
    write_shards(selected, districts)
    print_summary(selected, districts)


if __name__ == "__main__":
    main()
