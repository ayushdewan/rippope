#!/usr/bin/env -S uv run -q --no-project
# /// script
# requires-python = ">=3.10"
# dependencies = ["duckdb"]
# ///
"""Gets the full statements of the Codeforces problems in tools/packs/codeforces/curated.

usage: tools/fetch_statements.py            write tools/packs/codeforces/statements.json
       tools/fetch_statements.py --check    also list the texts that agree least with the curated ones

They come from https://huggingface.co/datasets/open-r1/codeforces (CC BY 4.0). Only the text columns are read. Formulas
are rewritten from TeX to the plain notation that app/rippope/mathtext.blood sets. Old statements have lost their raised
letters; the curated texts, which are shorter, still know some of them. Afterwards run `tools/build_pack.py --assemble-cf`.
"""
import difflib
import json
import pathlib
import re
import sys
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
CF = ROOT / "tools" / "packs" / "codeforces"
OUT = CF / "statements.json"
PARQUET = "https://huggingface.co/api/datasets/open-r1/codeforces/parquet"
FIELDS = {"story": "description", "input": "input_format", "output": "output_format"}

UP = dict(zip("0123456789+-=()abcdeghijklmnoprstuvwxyz", "⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻⁼⁽⁾ᵃᵇᶜᵈᵉᵍʰⁱʲᵏˡᵐⁿᵒᵖʳˢᵗᵘᵛʷˣʸᶻ")) | {c: c for c in "*†‡°"}
DOWN = dict(zip("0123456789+-=()aehijklmnoprstuvx", "₀₁₂₃₄₅₆₇₈₉₊₋₌₍₎ₐₑₕᵢⱼₖₗₘₙₒₚᵣₛₜᵤᵥₓ"))

SIGNS = {
    "le": " ≤ ", "leq": " ≤ ", "leqslant": " ≤ ", "ge": " ≥ ", "geq": " ≥ ", "geqslant": " ≥ ", "lt": " < ", "gt": " > ",
    "ne": " ≠ ", "neq": " ≠ ", "equiv": " ≡ ", "approx": " ≈ ", "in": " ∈ ", "notin": " ∉ ", "subset": " ⊂ ", "subseteq": " ⊆ ",
    "cdot": " · ", "times": " × ", "ast": "*", "star": "⋆", "oplus": " ⊕ ", "bigcirc": "⊕", "bigoplus": "⊕", "cup": " ∪ ", "cap": " ∩ ",
    "wedge": " ∧ ", "land": " ∧ ", "vee": " ∨ ", "lor": " ∨ ", "neg": "¬", "setminus": " \\ ", "backslash": "\\", "pm": " ± ",
    "to": " → ", "rightarrow": " → ", "longrightarrow": " → ", "Rightarrow": " ⇒ ", "leftarrow": " ← ", "leftrightarrow": " ↔ ", "gets": " ← ",
    "dots": "...", "ldots": "...", "cdots": "...", "vdots": "...", "infty": "∞", "dagger": "†", "ddagger": "‡", "circ": "∘", "colon": ":",
    "lfloor": "⌊", "rfloor": "⌋", "lceil": "⌈", "rceil": "⌉", "langle": "⟨", "rangle": "⟩", "mid": " | ", "nmid": " ∤ ", "vert": "|",
    "sum": "∑", "prod": "∏", "bmod": " mod ", "mod": " mod ", "max": "max", "min": "min", "gcd": "gcd", "lcm": "lcm", "log": "log",
    "alpha": "α", "beta": "β", "gamma": "γ", "delta": "δ", "Delta": "Δ", "epsilon": "ε", "varepsilon": "ε", "lambda": "λ", "mu": "μ",
    "pi": "π", "rho": "ρ", "sigma": "σ", "Sigma": "Σ", "tau": "τ", "phi": "φ", "varphi": "φ", "omega": "ω", "theta": "θ",
    "and": " and ", "or": " or ", "quad": " ", "qquad": " ", "limits": "", "left": "", "right": "", "big": "", "Big": "", "bigg": "",
    "bigl": "", "bigr": "", "displaystyle": "", "textstyle": "", "nolimits": "", "forall": "∀ ", "exists": "∃ ", "emptyset": "∅", "varnothing": "∅",
    "parallel": " ∥ ", "perp": " ⊥ ", "angle": "∠", "sim": " ~ ", "sin": "sin", "cos": "cos", "div": " div ", "lbrace": "{", "rbrace": "}",
}
# Commands that only say how their argument looks.
LOOKS = "text|texttt|textbf|textit|textrm|textsf|mathit|mathrm|mathsf|mathtt|mathbf|mathbb|mathcal|operatorname|overline|underline|overrightarrow|vec|hat|bar|tilde|mbox|emph|bf|it|rm|tt"
ARG = r"\{((?:[^{}]|\{(?:[^{}]|\{[^{}]*\})*\})*)\}"


def script(text, table, mark):
    """`text` raised or lowered, or in brackets after `mark` where there are no such letters."""
    text = re.sub(r"\s*mod\s*", " mod ", re.sub(r"\s+", "", text)).replace("−", "-")
    if text and all(c in table for c in text):
        return "".join(table[c] for c in text)
    if mark == "_":
        return f"_{text}" if text.isalnum() else f"[{text}]"
    return "™" if text == "TM" else f"^{text}" if text.isalnum() or re.fullmatch(r"\([^()]*\)", text) else f"^({text})"


def grouped(text):
    text = text.strip()
    return f"({text})" if re.search(r"[-+·×/ ]", text) and not re.fullmatch(r"\w*\([^()]*\)|\|[^|]*\|", text) else text


def bounds(m):
    """`∑_{i=1}^{n}` as `∑(i = 1..n)`."""
    low = re.sub(r"\s*([=≤<≥>,])\s*", lambda k: ", " if k[1] == "," else f" {k[1]} ", m[2]).strip()
    high = m[3] or m[4]
    return f"{m[1]}({low}..{high.strip()}) " if high else f"{m[1]}({low}) "


def plain_math(tex):
    """A formula in TeX as plain text."""
    s = tex.replace("~", " ")
    if cases := re.search(r"\\begin\s*\{cases\}(.*?)\\end\s*\{cases\}", s, re.S):
        rows = [plain_math(row).replace(" & ", " ") for row in cases[1].split("\\\\") if row.strip()]
        return re.sub(r"\s+", " ", f"{plain_math(s[:cases.start()])} {'; '.join(rows)} {plain_math(s[cases.end():])}").strip()
    s = re.sub(r"\\def\s*\\\w+\s*" + ARG, "", s)
    s = re.sub(r"\\(sum|prod|max|min|bigoplus)\s*\\limits", r"\\\1", s)
    s = re.sub(r"\\frac\s+(\w)\s+(\w)", r"\\frac{\1}{\2}", s)
    s = re.sub(r"\\operatorname\s*\*?", r"\\operatorname", s)
    s = re.sub(r"(?<=\d)\\[,;:!](?=\d{3})", "", s)
    s = re.sub(r"\\[,;:! ]", " ", s)
    s = re.sub(r"\\([%#_&$])", lambda m: {"_": "\x03"}.get(m[1], m[1]), s)
    s = s.replace("\\{", "\x01").replace("\\}", "\x02").replace("\\|", "|").replace("\\\\", " ")
    s = re.sub(r"\\not\s*(\\equiv|=|\\in(?![a-zA-Z]))", lambda m: {"=": " ≠ ", "\\equiv": " ≢ "}.get(m[1], " ∉ "), s)
    s = re.sub(r"\\pmod\s*" + ARG, r" (mod \1)", s)
    for _ in range(6):
        before = s
        s = re.sub(r"\\(?:" + LOOKS + r")\s*" + ARG, lambda m: "\x04" + (re.sub(r"(?<=\b\w) (?=\w\b)", "", m[1]) if "operatorname" in m[0] else m[1]), s)
        s = re.sub(r"\\[dt]?frac\s*" + ARG + r"\s*" + ARG, lambda m: f"\x04{grouped(plain_math(m[1]))}/{grouped(plain_math(m[2]))}", s)
        s = re.sub(r"\\[dt]?frac\s*(\d)\s*(\d)", r"\1/\2", s)
        s = re.sub(r"\\[dt]?binom\s*" + ARG + r"\s*" + ARG, r"C(\1, \2)", s)
        s = re.sub(r"\\sqrt\s*" + ARG, lambda m: "√" + grouped(plain_math(m[1])), s)
        s = re.sub(r"\\(?:overset|underset|stackrel)\s*" + ARG + r"\s*" + ARG, r"\2", s)
        if s == before:
            break
    s = re.sub(r"\\([a-zA-Z]+)", lambda m: SIGNS.get(m[1], m[0]), s).replace("\x04", "")
    s = re.sub(r"\^\s*\\?(?:∘|\{\s*∘\s*\})", "°", s)
    s = re.sub(r"\s*\^\s*\{?\s*(st|nd|rd|th)\b\s*\}?", r"-\1", s)
    s = re.sub(r"([∑∏⊕]|max|min)\s*_\s*" + ARG + r"(?:\s*\^\s*(?:" + ARG + r"|(\w)))?", bounds, s)
    for _ in range(3):
        s = re.sub(r"\s*\^\s*" + ARG, lambda m: script(m[1], UP, "^"), s)
        s = re.sub(r"\s*_\s*" + ARG, lambda m: script(m[1], DOWN, "_"), s)
    s = re.sub(r"\^\s*([^\s{(])", lambda m: script(m[1], UP, "^"), s)
    s = re.sub(r"_\s*([^\s{(\[])", lambda m: script(m[1], DOWN, "_"), s)
    s = re.sub(r"[{}]", "", s).replace("\x01", "{").replace("\x02", "}").replace("\x03", "_")
    s = re.sub(r"\s*([≤≥<>≠=≡])\s*", r" \1 ", s)
    s = re.sub(r"(?<=[<>:!+-]) = ", "= ", s)
    s = re.sub(r"\s*:\s*= ", " := ", s)
    s = re.sub(r"\s+", " ", s)
    s = re.sub(r"\s+([,;)\]}])", r"\1", s)
    return re.sub(r"([(\[{])\s+", r"\1", s).strip()


POWER = r"10([2-9]|1[0-8])"
# What stands before a number that is a limit.
LIMIT = r"(?:[≤<·\[]|\b(?:exceeds?|than|modulo|at most|up to|equal to|from|[12] to)\b)"


def plain_scripts(text):
    """Old statements have lost their raised and lowered letters: `109` stands for 10⁹ and `a1, a2, ..., an` for a₁, a₂, ..., aₙ."""
    raised = lambda digits: "10" + "".join(UP[c] for c in digits)
    text = re.sub(r" {2,}", " ", text)
    text = re.sub(r"(?<=[(\[≤=,]) ?- (?=\d)", lambda m: " -" if text[m.start() - 1] in "≤=," else "-", text)
    text = re.sub(rf"({LIMIT}\s*[-−]?\s*){POWER}(?=[)\s,;.:]|$)(?! 000)", lambda m: m[1] + raised(m[2]), text)
    text = re.sub(rf"(-){POWER}(?=\s*[≤,]| to )", lambda m: m[1] + raised(m[2]), text)
    text = re.sub(rf"(\]?-?10[⁰¹²³⁴⁵⁶⁷⁸⁹]+(?:,| to) ){POWER}\b", lambda m: m[1] + raised(m[2]), text)
    text = re.sub(r"\b10 - ([4-9])(?=[).,;\s]|$)", lambda m: "10⁻" + UP[m[1]] if "error" in text else m[0], text)
    text = re.sub(r"\b([01]+)2 \((\d+)10\)", r"\1₂ (\2₁₀)", text)
    text = re.sub(r"\b109 \+ (?=[79]\b)", "10⁹ + ", text)
    text = re.sub(r"\b([a-zA-Z])i, ?([jk12])\b(?! *(?:is|are)\b)", r"\1[i,\2]", text)
    text = re.sub(r"\b([a-zA-Z])ij\b", r"\1ᵢⱼ", text)
    text = re.sub(r"\b([a-z])i(\d)\b(?!')", lambda m: m[1] + "ᵢ" + (DOWN if re.search(rf"\b{m[1]}i1\b", text) else UP)[m[2]], text)
    text = re.sub(r"(([a-z])ᵢ\d?[₀-₉][^.…]{0,12}(?:\.\.\.|…),? *)\2i([a-z])\b", lambda m: m[1] + m[2] + "ᵢ" + DOWN.get(m[3], m[3]), text)
    rows = set(re.findall(r"\b([a-zA-Z])[12] ?[,+·<≤]? *(?:\1\d ?[,+·<≤]? *)*(?:\.\.\.|…)", text))
    for x in re.findall(r"\b([a-zA-Z])1\1[2]\s?(?:\.\.\.|…)", text):
        text = re.sub(rf"\b{x}1{x}2(?:{x}3)?\s?(?:\.\.\.|…)\s?{x}(\w+)", lambda m: f"{x}₁{x}₂...{x}" + "".join(DOWN.get(c, c) for c in m[1]), text)
    for x in rows:
        text = re.sub(rf"\b{x}(\d)(?=[\s,;.)+=<≤-]|$)", lambda m: x + DOWN[m[1]], text)
        text = re.sub(rf"((?:\.\.\.|…) ?[,+·<≤]? *){x}([a-z])\b", lambda m: m[1] + x + DOWN.get(m[2], m[2]), text)
    return re.sub(r"\b([a-zA-Z])([ij])\b(?!')", lambda m: m[0] if m[0] in ("hi", "Hi") else m[1] + DOWN[m[2]], text)


def paragraphs(raw):
    """The paragraphs and list items of a statement, formulas rewritten."""
    text = raw.translate({0xD: None, 0x200B: None, 0xA0: " ", 0x2009: " ", 0x2212: "-", 0x2217: "*", 0xFF0C: ", "})
    old = "$$$" not in text
    text = re.sub(r"\${6}(.+?)\${6}", r"$$$\1$$$", text, flags=re.S)
    text = re.sub(r"\$\$\$(.+?)\$\$\$", lambda m: plain_math(m[1]), text, flags=re.S)
    text = re.sub(r"\$\$(.+?)\$\$", lambda m: plain_math(m[1]), text, flags=re.S)
    if old:
        text = plain_scripts(text)
    text = re.sub(r"\*\*(.+?)\*\*", r"\1", text)
    text = re.sub(r"\n(?=\s*(?:[-•*]|\d+[.)])\s)", "\n\n", text)
    out = []
    for p in re.split(r"\n\s*\n+", text):
        p = re.sub(r"\s+", " ", p).strip()
        p = re.sub(r"^[-*]\s+", "• ", p)
        if p:
            out.append(p)
    return out


def curated():
    out = {}
    for path in sorted((CF / "curated").glob("curated_*.json")):
        for p in json.loads(path.read_text())["problems"]:
            out[str(p["id"])] = p
    return out


def fetch():
    import duckdb

    request = urllib.request.Request(PARQUET, headers={"User-Agent": "python"})
    urls = [u for split in json.load(urllib.request.urlopen(request, timeout=60))["default"].values() for u in split]
    db = duckdb.connect()
    db.execute("install httpfs; load httpfs; set enable_progress_bar=false")
    rows = db.execute(f"select id, aliases, {', '.join(FIELDS.values())} from read_parquet({urls!r})").fetchall()
    out = {}
    for pid, aliases, *texts in rows:
        for name in [pid, *(aliases or [])]:
            out.setdefault(name.replace("/", ""), dict(zip(FIELDS, (t or "" for t in texts))))
    return out


def as_text(value):
    return "\n\n".join(value) if isinstance(value, list) else value or ""


def is_cut(text):
    return text.rstrip().endswith(("…", "..."))


def letters(text):
    """What is left of `text` when spacing, marks and the ways to write raised and lowered letters do not count."""
    back = {v: k for t in (UP, DOWN) for k, v in t.items()}
    return re.sub(r"[^a-z0-9≤<≠∑⊕]", "", "".join(back.get(c, c) for c in text.lower()).replace("...", ""))


SCRIPTS = "".join(c for t in (UP, DOWN) for c in t.values() if c not in "*†‡°")


def restored(text, ours):
    """`text` with the raised and lowered letters that `ours`, the same words, still has."""
    back = {v: k for t in (UP, DOWN) for k, v in t.items() if v in SCRIPTS}
    flat = lambda t: [(back.get(c, c).lower(), i) for i, c in enumerate(t) if back.get(c, c).isalnum()]
    a, b = flat(ours), flat(text)
    match = difflib.SequenceMatcher(None, [c for c, _ in a], [c for c, _ in b], autojunk=False)
    place = {a[m.a + k][1]: b[m.b + k][1] for m in match.get_matching_blocks() if m.size >= 6 for k in range(m.size)}
    for run in reversed(list(re.finditer(f"[{SCRIPTS}]+", ours))):
        spots = [place.get(i) for i in range(*run.span()) if back[ours[i]].isalnum()]
        if spots and None not in spots and re.search(r"[\w)\]] ?[-+(]* ?$", text[: spots[0]]) and not text[: spots[0]].endswith(("∑(", "∏(", "max(", "min(")):
            if run[0][0] in "⁻⁺₋₊":
                spots[0] -= len(re.search(r"(?:\s*[-+]\s*)?$", text[: spots[0]])[0])
            old = text[spots[0] : spots[-1] + 1]
            if not re.search(f"[{SCRIPTS}]", old) and re.sub(r"[^a-z0-9]", "", old.lower()) == re.sub(r"[^a-z0-9]", "", "".join(back[c] for c in run[0]).lower()):
                text = text[: spots[0]] + run[0] + text[spots[-1] + 1 :]
    return text


def main():
    listed = {}
    for line in (CF / "official.tsv").read_text().splitlines():
        if line and not line.startswith("#"):
            pid, other, *_ = line.split("\t")
            listed[pid] = other
    full = fetch()
    out, scores = {}, []
    for pid, p in curated().items():
        texts = full.get(pid) or full.get(listed.get(pid))
        if texts is None:
            sys.exit(f"no statement for {pid}")
        out[pid] = {}
        for field in FIELDS:
            ours, new = as_text(p.get(field)), paragraphs(texts[field])
            if not new or re.search(r"\$\$\s*\$\$(?!\$)", re.sub(r"\${6}", "", texts[field])):
                print(f"the {field} of {pid} has lost a formula, so the curated text stays")
                assert ours and not is_cut(ours)
                new = paragraphs(ours)
            whole = "\n".join(new)
            if "$$$" not in "".join(texts.values()):
                whole = restored(whole, ours)
            if left := re.findall(r"\\[a-zA-Z]+|\$\$|\\\\", whole):
                print(f"left over in {pid} {field}: {sorted(set(left))}")
            out[pid][field] = whole.split("\n")
            a, b = letters(ours.rstrip(" ….,")), letters(whole)
            scores.append((round(difflib.SequenceMatcher(None, a, b[: len(a)] if is_cut(ours) else b, autojunk=False).ratio(), 2), pid, field))
    OUT.write_text(json.dumps(dict(sorted(out.items())), ensure_ascii=False, indent=1) + "\n")
    print(f"wrote {OUT.relative_to(ROOT)}: {len(scores)} texts of {len(out)} problems, {OUT.stat().st_size // 1024} KB")
    print(f"{sum(s > 0.97 for s, *_ in scores)} of them have the words of the curated text")
    if "--check" in sys.argv:
        print("the others:", sorted(s for s in scores if s[0] <= 0.97))


if __name__ == "__main__":
    main()
