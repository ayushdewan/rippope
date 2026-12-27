"""Instruments and compiles a Rust solution for rippope's desktop debugger.

Usage:
    python3 instrument_rs.py <src_rs> <out_rs> <rustc_path> <work_dir> <out_bin>
"""
from dataclasses import dataclass
import json
import os
import subprocess
import sys

KEYWORDS_NOT_SUB_BASE = frozenset({
    "as", "async", "await", "break", "const", "continue", "crate", "dyn", "else", "enum",
    "extern", "false", "fn", "for", "if", "impl", "in", "let", "loop", "match", "mod",
    "move", "mut", "pub", "ref", "return", "static", "struct", "super", "trait", "true",
    "type", "unsafe", "use", "where", "while",
})

SKIP_TRAITS = frozenset({
    "Clone", "Copy", "Debug", "Default", "Deref", "DerefMut", "Display", "Drop", "Eq",
    "From", "Hash", "Index", "IndexMut", "Into", "Ord", "PartialEq", "PartialOrd",
})

MUT_METHODS = frozenset({
    "append", "as_mut", "as_mut_slice", "clear", "clone_from_slice", "copy_from_slice",
    "dedup", "dedup_by", "dedup_by_key", "drain", "entry", "extend", "extend_from_slice",
    "fill", "fill_with", "first_mut", "get_mut", "insert", "iter_mut", "last_mut",
    "make_contiguous", "pop", "pop_back", "pop_front", "push", "push_back", "push_front",
    "push_str", "remove", "replace", "reserve", "reserve_exact", "resize", "resize_with",
    "retain", "reverse", "rotate_left", "rotate_right", "shrink_to_fit", "sort",
    "sort_by", "sort_by_key", "sort_unstable", "sort_unstable_by", "sort_unstable_by_key",
    "splice", "split_off", "swap", "swap_remove", "take", "truncate",
})

ASSIGN_OPS = frozenset({
    "=", "+=", "-=", "*=", "/=", "%=", "&=", "|=", "^=", "<<=", ">>=",
})

PRUNABLE_PROBE_CODES = frozenset({
    "E0161", "E0277", "E0282", "E0283", "E0381", "E0382", "E0384", "E0425", "E0499",
    "E0501", "E0502", "E0503", "E0505", "E0506", "E0507", "E0515", "E0594", "E0596", "E0597",
})

BORROW_SECONDARY_CODES = frozenset({
    "E0499", "E0502", "E0503", "E0505", "E0506", "E0507", "E0515", "E0596", "E0597",
})

THREE_CHAR_OPS = ("..=", "...", "<<=", ">>=")
TWO_CHAR_OPS = (
    "..", "::", "->", "=>", "+=", "-=", "*=", "/=", "%=", "&=", "|=", "^=",
    "==", "!=", "<=", ">=", "&&", "||", "<<", ">>", "#!",
)


@dataclass
class Tok:
    kind: str
    text: str
    start: int
    end: int
    line: int


def tokenize(src: str) -> list[Tok]:
    toks: list[Tok] = []
    n = len(src)
    i = 0
    line = 1

    def advance(k: int) -> None:
        nonlocal i, line
        line += src.count("\n", i, k)
        i = k

    while i < n:
        c = src[i]
        if c in " \t\r\n":
            if c == "\n":
                line += 1
            i += 1
            continue
        if c == "/" and i + 1 < n and src[i + 1] == "/":
            j = src.find("\n", i + 2)
            advance(n if j < 0 else j)
            continue
        if c == "/" and i + 1 < n and src[i + 1] == "*":
            depth = 1
            j = i + 2
            while j < n and depth > 0:
                if src[j:j + 2] == "/*":
                    depth += 1
                    j += 2
                elif src[j:j + 2] == "*/":
                    depth -= 1
                    j += 2
                else:
                    j += 1
            advance(j)
            continue

        raw_prefix = 0
        if c == "r":
            raw_prefix = 1
        elif c in ("b", "c") and i + 1 < n and src[i + 1] == "r":
            raw_prefix = 2
        if raw_prefix:
            j = i + raw_prefix
            hashes = 0
            while j < n and src[j] == "#":
                hashes += 1
                j += 1
            if j < n and src[j] == '"':
                start_line = line
                j += 1
                closer = '"' + ("#" * hashes)
                end_pos = src.find(closer, j)
                end = n if end_pos < 0 else end_pos + len(closer)
                toks.append(Tok("STRING", src[i:end], i, end, start_line))
                advance(end)
                continue

        if c in ("b", "c") and i + 1 < n and src[i + 1] == '"':
            start_line = line
            j = i + 2
            while j < n and src[j] != '"':
                j += 2 if src[j] == "\\" else 1
            end = min(n, j + 1)
            toks.append(Tok("STRING", src[i:end], i, end, start_line))
            advance(end)
            continue
        if c == "b" and i + 1 < n and src[i + 1] == "'":
            start_line = line
            j = i + 2
            while j < n and src[j] != "'":
                j += 2 if src[j] == "\\" else 1
            end = min(n, j + 1)
            toks.append(Tok("CHAR", src[i:end], i, end, start_line))
            advance(end)
            continue

        if c == "r" and i + 2 < n and src[i + 1] == "#" and (src[i + 2].isalpha() or src[i + 2] == "_"):
            j = i + 3
            while j < n and (src[j].isalnum() or src[j] == "_"):
                j += 1
            toks.append(Tok("IDENT", src[i:j], i, j, line))
            i = j
            continue

        if c == '"':
            start_line = line
            j = i + 1
            while j < n and src[j] != '"':
                j += 2 if src[j] == "\\" else 1
            end = min(n, j + 1)
            toks.append(Tok("STRING", src[i:end], i, end, start_line))
            advance(end)
            continue

        if c == "'":
            start_line = line
            if i + 1 < n and src[i + 1] == "\\":
                j = i + 2
                while j < n and src[j] != "'" and src[j] != "\n":
                    j += 2 if src[j] == "\\" else 1
                end = min(n, j + 1)
                toks.append(Tok("CHAR", src[i:end], i, end, start_line))
                advance(end)
                continue
            if i + 2 < n and src[i + 1] != "'" and src[i + 1] != "\n" and src[i + 2] == "'":
                toks.append(Tok("CHAR", src[i:i + 3], i, i + 3, start_line))
                i += 3
                continue
            if i + 1 < n and (src[i + 1].isalpha() or src[i + 1] == "_"):
                j = i + 2
                while j < n and (src[j].isalnum() or src[j] == "_"):
                    j += 1
                toks.append(Tok("LIFETIME", src[i:j], i, j, start_line))
                i = j
                continue
            toks.append(Tok("PUNCT", "'", i, i + 1, start_line))
            i += 1
            continue

        if c.isalpha() or c == "_":
            j = i + 1
            while j < n and (src[j].isalnum() or src[j] == "_"):
                j += 1
            toks.append(Tok("IDENT", src[i:j], i, j, line))
            i = j
            continue

        if c.isdigit():
            j = i + 1
            while j < n and (src[j].isalnum() or src[j] == "_"):
                j += 1
            if j < n and src[j] == "." and j + 1 < n and src[j + 1].isdigit():
                j += 1
                while j < n and (src[j].isalnum() or src[j] == "_"):
                    j += 1
            if j > i and src[j - 1] in ("e", "E") and j < n and src[j] in ("+", "-"):
                j += 1
                while j < n and (src[j].isalnum() or src[j] == "_"):
                    j += 1
            toks.append(Tok("NUM", src[i:j], i, j, line))
            i = j
            continue

        if i + 3 <= n and src[i:i + 3] in THREE_CHAR_OPS:
            toks.append(Tok("PUNCT", src[i:i + 3], i, i + 3, line))
            i += 3
            continue
        if i + 2 <= n and src[i:i + 2] in TWO_CHAR_OPS:
            toks.append(Tok("PUNCT", src[i:i + 2], i, i + 2, line))
            i += 2
            continue
        toks.append(Tok("PUNCT", c, i, i + 1, line))
        i += 1

    return toks


def build_bracket_map(toks: list[Tok]) -> dict[int, int]:
    pairs = {"(": ")", "[": "]", "{": "}"}
    closers = {")", "]", "}"}
    stack: list[tuple[int, str]] = []
    out: dict[int, int] = {}
    for idx, t in enumerate(toks):
        if t.kind == "PUNCT" and t.text in pairs:
            stack.append((idx, pairs[t.text]))
        elif t.kind == "PUNCT" and t.text in closers:
            if stack and stack[-1][1] == t.text:
                open_idx, _ = stack.pop()
                out[open_idx] = idx
                out[idx] = open_idx
    return out


@dataclass
class ProbeSite:
    pos: int
    line: int
    fn_id: int
    vars_list: list[str]
    probe_ids: list[int]


@dataclass
class SubSite:
    sub_id: int
    base_start: int
    base_end: int
    lb_pos: int
    rb_pos: int
    is_mut: bool


@dataclass
class ImplSite:
    impl_id: int
    pos: int
    code: str


class RustInstrumenter:
    def __init__(self, src: str):
        self.src = src
        self.toks = tokenize(src)
        self.match = build_bracket_map(self.toks)
        self.max_line = max(1, src.count("\n") + (0 if src.endswith("\n") else 1))

        self.next_probe_id = 1
        self.next_impl_id = 1
        self.next_sub_id = 1
        self.next_fn_id = 0
        self.cur_fn_id = 0
        self.probe_meta: dict[int, tuple[int, str]] = {}

        self.raw_inserts: list[tuple[int, int, str]] = []
        self.probes: list[ProbeSite] = []
        self.impls: list[ImplSite] = []
        self.subs: list[SubSite] = []
        self.sub_spans: set[tuple[int, int]] = set()
        self.seq = 0

    def add_raw(self, pos: int, text: str) -> None:
        self.seq += 1
        self.raw_inserts.append((pos, self.seq, text))

    def add_probe(self, pos: int, line: int, scope: list[str], uninit: set[str]) -> None:
        live: list[str] = []
        seen: set[str] = set()
        for name in scope:
            if name in uninit or name in seen or name == "_" or name.startswith("__rp"):
                continue
            seen.add(name)
            live.append(name)
        pids: list[int] = []
        for name in live:
            pid = self.next_probe_id
            self.next_probe_id += 1
            pids.append(pid)
            self.probe_meta[pid] = (self.cur_fn_id, name)
        self.probes.append(ProbeSite(pos=pos, line=line, fn_id=self.cur_fn_id, vars_list=live, probe_ids=pids))

    def skip_balanced(self, i: int, end: int) -> int:
        if i < end and i in self.match:
            return self.match[i] + 1
        return i + 1

    def skip_angles(self, i: int, end: int) -> int:
        if i >= end or self.toks[i].text != "<":
            return i
        depth = 0
        j = i
        while j < end:
            t = self.toks[j].text
            if t == "<":
                depth += 1
            elif t == ">":
                depth -= 1
                if depth == 0:
                    return j + 1
            elif t == ">>":
                depth -= 2
                if depth <= 0:
                    return j + 1
            elif t in ("(", "[", "{"):
                j = self.skip_balanced(j, end)
                continue
            elif t == ";":
                return i
            j += 1
        return i

    def skip_attrs(self, i: int, end: int) -> tuple[int, list[str]]:
        attrs: list[str] = []
        while i + 1 < end and self.toks[i].text in ("#", "#!") and self.toks[i + 1].text == "[":
            close = self.match.get(i + 1, i + 1)
            attrs.append(self.src[self.toks[i].start:self.toks[close].end])
            i = close + 1
        return i, attrs

    def skip_vis(self, i: int, end: int) -> int:
        if i < end and self.toks[i].kind == "IDENT" and self.toks[i].text == "pub":
            i += 1
            if i < end and self.toks[i].text == "(":
                i = self.skip_balanced(i, end)
        return i

    def is_item_start(self, i: int, end: int) -> bool:
        j, _ = self.skip_attrs(i, end)
        j = self.skip_vis(j, end)
        while j < end and self.toks[j].kind == "IDENT" and self.toks[j].text in ("default", "async", "unsafe"):
            if self.toks[j].text == "unsafe" and j + 1 < end and self.toks[j + 1].text == "{":
                return False
            j += 1
        if j >= end or self.toks[j].kind != "IDENT":
            return False
        kw = self.toks[j].text
        if kw in ("fn", "struct", "enum", "impl", "trait", "mod", "use", "type", "static", "extern", "union"):
            return True
        if kw == "const":
            if j + 1 < end and self.toks[j + 1].text == "{":
                return False
            return True
        if kw == "macro_rules" and j + 1 < end and self.toks[j + 1].text == "!":
            return True
        return False

    def extract_pat_names(self, lo: int, hi: int, is_match: bool = False) -> list[str]:
        names: list[str] = []
        seen: set[str] = set()

        def emit(name: str) -> None:
            if name == "_" or name.startswith("__rp") or name in seen:
                return
            seen.add(name)
            names.append(name)

        def walk(a: int, b: int, in_struct_fields: bool = False) -> None:
            k = a
            while k < b:
                tk = self.toks[k]
                if tk.text in ("(", "["):
                    cl = self.match.get(k, k)
                    walk(k + 1, min(cl, b), False)
                    k = cl + 1
                    continue
                if tk.text == "{":
                    cl = self.match.get(k, k)
                    walk(k + 1, min(cl, b), True)
                    k = cl + 1
                    continue
                if tk.kind == "IDENT":
                    name = tk.text
                    if name in ("mut", "ref", "box", "true", "false", "crate", "super", "Self"):
                        k += 1
                        continue
                    if name == "self":
                        if not is_match:
                            emit("self")
                        k += 1
                        continue
                    nxt = self.toks[k + 1].text if k + 1 < b else ""
                    prev = self.toks[k - 1].text if k > a else ""
                    if prev == "::" and nxt in ("(", "{", "::"):
                        k += 1
                        continue
                    if nxt == "::":
                        k += 2
                        continue
                    if nxt in ("(", "{"):
                        k += 1
                        continue
                    if nxt in ("..", "..="):
                        k += 1
                        continue
                    if in_struct_fields and nxt == ":":
                        k += 2
                        continue
                    if is_match:
                        if prev == "::" or name in ("None", "Some", "Ok", "Err"):
                            k += 1
                            continue
                        if name[0].isupper():
                            k += 1
                            continue
                    if name != "_":
                        emit(name)
                k += 1

        walk(lo, hi)
        return names

    def extract_fn_params(self, open_p: int, close_p: int) -> list[str]:
        out: list[str] = []
        i = open_p + 1
        while i < close_p:
            start = i
            colon = -1
            while i < close_p:
                t = self.toks[i].text
                if t in ("(", "[", "{"):
                    i = self.skip_balanced(i, close_p)
                    continue
                if t == ":" and colon < 0:
                    colon = i
                elif t == ",":
                    break
                i += 1
            pat_end = colon if colon >= 0 else i
            pstart, _ = self.skip_attrs(start, pat_end)
            for nm in self.extract_pat_names(pstart, pat_end, is_match=False):
                if nm not in out:
                    out.append(nm)
            if i < close_p and self.toks[i].text == ",":
                i += 1
        return out

    def parse_generics(self, open_ang: int, close_ang: int) -> tuple[str, str, list[str]]:
        """Returns (impl_params, type_args, type_param_names)."""
        raw_params: list[str] = []
        type_args: list[str] = []
        type_names: list[str] = []
        i = open_ang + 1
        while i < close_ang:
            start = i
            while i < close_ang:
                t = self.toks[i].text
                if t in ("(", "[", "{"):
                    i = self.skip_balanced(i, close_ang)
                    continue
                if t == "<":
                    j = self.skip_angles(i, close_ang)
                    i = j if j > i else i + 1
                    continue
                if t == ",":
                    break
                i += 1
            if i > start:
                eq_idx = -1
                k = start
                while k < i:
                    if self.toks[k].text in ("(", "[", "{"):
                        k = self.skip_balanced(k, i)
                        continue
                    if self.toks[k].text == "<":
                        j = self.skip_angles(k, i)
                        k = j if j > k else k + 1
                        continue
                    if self.toks[k].text == "=":
                        eq_idx = k
                        break
                    k += 1
                param_end = eq_idx if eq_idx >= 0 else i
                chunk = self.src[self.toks[start].start:self.toks[param_end - 1].end].strip()
                raw_params.append(chunk)
                first = self.toks[start]
                if first.kind == "LIFETIME":
                    type_args.append(first.text)
                elif first.kind == "IDENT" and first.text == "const" and start + 1 < param_end:
                    type_args.append(self.toks[start + 1].text)
                elif first.kind == "IDENT":
                    type_args.append(first.text)
                    type_names.append(first.text)
            if i < close_ang and self.toks[i].text == ",":
                i += 1
        if not raw_params:
            return "", "", []
        return "<" + ", ".join(raw_params) + ">", "<" + ", ".join(type_args) + ">", type_names

    def build_where_clause(self, orig_where: str, type_names: list[str]) -> str:
        extra = [f"{t}: crate::__rp::RpTrace" for t in type_names]
        orig = orig_where.strip()
        if orig.startswith("where"):
            orig = orig[5:].strip().rstrip(",")
        parts = ([orig] if orig else []) + extra
        return (" where " + ", ".join(parts)) if parts else ""

    def emit_struct_impl(
        self,
        name: str,
        impl_gen: str,
        ty_args: str,
        type_names: list[str],
        where_text: str,
        fields: list[tuple[str, str]],
        is_unit: bool,
        insert_pos: int,
    ) -> None:
        impl_id = self.next_impl_id
        self.next_impl_id += 1
        where_clause = self.build_where_clause(where_text, type_names)
        if is_unit:
            nlen = len(name)
            code = (
                f" impl{impl_gen} crate::__rp::RpTrace for {name}{ty_args}{where_clause} {{ "
                f"fn rp_count(&self, _d: usize, _st: &mut crate::__rp::State) -> usize {{ 1 }} "
                f"fn rp_format(&self, out: &mut String, _d: usize, _st: &mut crate::__rp::State) {{ "
                f"crate::__rp::head(out, \"str\", {nlen}); out.push_str({json.dumps(name)}); }} "
                f"fn rp_kind_name(&self) -> &'static str {{ \"str\" }} "
                f"fn rp_eq_key(&self, _d: usize, out: &mut String) {{ out.push_str({json.dumps(name)}); }} }}"
            )
            self.impls.append(ImplSite(impl_id=impl_id, pos=insert_pos, code=code))
            return

        generic = bool(type_names)
        if generic:
            cnt_stmts = " ".join(
                f"if tot < 512 {{ tot += crate::__rp::RpTrace::rp_count(&self.{acc}, d + 1, st).max(1); }}"
                for _, acc in fields
            )
            fmt_stmts = " ".join(
                f"if n > 0 {{ body.push('\\x1f'); }} n += 1; body.push_str({json.dumps(fname)}); body.push('\\x1d'); "
                f"body.push_str(&st.emit_child(&self.{acc}, d + 1).to_string());"
                for fname, acc in fields
            )
            key_stmts = " ".join(
                f"out.push_str({json.dumps(fname + ':')}); crate::__rp::RpTrace::rp_eq_key(&self.{acc}, d + 1, out); out.push(',');"
                for fname, acc in fields
            )
            use_traits = ""
        else:
            use_traits = "use crate::__rp::{RpPrimary as _, RpFallback as _}; "
            cnt_stmts = " ".join(
                f"if tot < 512 {{ if let Some(c) = (&&crate::__rp::Wrap(&self.{acc})).rp_field_count(d + 1, st) {{ tot += c; }} }}"
                for _, acc in fields
            )
            fmt_stmts = " ".join(
                f"(&&crate::__rp::Wrap(&self.{acc})).rp_field_emit({json.dumps(fname)}, d + 1, st, &mut body, &mut n);"
                for fname, acc in fields
            )
            key_stmts = " ".join(
                f"out.push_str({json.dumps(fname + ':')}); (&&crate::__rp::Wrap(&self.{acc})).rp_field_key(d + 1, out); out.push(',');"
                for fname, acc in fields
            )

        code = (
            f" impl{impl_gen} crate::__rp::RpTrace for {name}{ty_args}{where_clause} {{ "
            f"fn rp_count(&self, d: usize, st: &mut crate::__rp::State) -> usize {{ "
            f"if d > 6 {{ return 1; }} {use_traits}let mut tot = 0usize; {cnt_stmts} tot.max(1) }} "
            f"fn rp_format(&self, out: &mut String, d: usize, st: &mut crate::__rp::State) {{ "
            f"if d > 6 {{ crate::__rp::head(out, \"str\", 1); out.push('…'); return; }} "
            f"{use_traits}let mut body = String::new(); let mut n = 0usize; {fmt_stmts} "
            f"crate::__rp::head(out, \"rec\", n); if n > 0 {{ out.push('\\x01'); out.push_str(&body); }} }} "
            f"fn rp_kind_name(&self) -> &'static str {{ \"rec\" }} "
            f"fn rp_eq_key(&self, d: usize, out: &mut String) {{ "
            f"out.push_str({json.dumps(name + '{')}); if d < 6 {{ {use_traits}{key_stmts} }} out.push('}}'); }} }}"
        )
        self.impls.append(ImplSite(impl_id=impl_id, pos=insert_pos, code=code))

    def emit_enum_impl(
        self,
        name: str,
        impl_gen: str,
        ty_args: str,
        type_names: list[str],
        where_text: str,
        variants: list[tuple[str, str, list[str]]],
        insert_pos: int,
    ) -> None:
        if not variants:
            return
        impl_id = self.next_impl_id
        self.next_impl_id += 1
        where_clause = self.build_where_clause(where_text, type_names)
        generic = bool(type_names)
        use_traits = "" if generic else "use crate::__rp::{RpPrimary as _, RpFallback as _}; "

        cnt_arms: list[str] = []
        fmt_arms: list[str] = []
        kind_arms: list[str] = []
        key_arms: list[str] = []

        for vname, vkind, vfields in variants:
            if vkind == "unit":
                pat = f"Self::{vname}"
                cnt_arms.append(f"{pat} => 1,")
                fmt_arms.append(
                    f"{pat} => {{ crate::__rp::head(out, \"str\", {len(vname)}); out.push_str({json.dumps(vname)}); }}"
                )
                kind_arms.append(f"{pat} => \"str\",")
                key_arms.append(f"{pat} => out.push_str({json.dumps(vname)}),")
            elif vkind == "tuple":
                binds = [f"__f{idx}" for idx in range(len(vfields))]
                pat = f"Self::{vname}(" + ", ".join(f"ref {b}" for b in binds) + ")"
                if generic:
                    c_body = " ".join(
                        f"if tot < 512 {{ tot += crate::__rp::RpTrace::rp_count({b}, d + 1, st).max(1); }}"
                        for b in binds
                    )
                    f_body = " ".join(
                        f"body.push('\\x1f'); n += 1; body.push_str({json.dumps(str(idx))}); body.push('\\x1d'); "
                        f"body.push_str(&st.emit_child({b}, d + 1).to_string());"
                        for idx, b in enumerate(binds)
                    )
                    k_body = " ".join(
                        f"crate::__rp::RpTrace::rp_eq_key({b}, d + 1, out); out.push(',');"
                        for b in binds
                    )
                else:
                    c_body = " ".join(
                        f"if tot < 512 {{ if let Some(c) = (&&crate::__rp::Wrap({b})).rp_field_count(d + 1, st) {{ tot += c; }} }}"
                        for b in binds
                    )
                    f_body = " ".join(
                        f"(&&crate::__rp::Wrap({b})).rp_field_emit({json.dumps(str(idx))}, d + 1, st, &mut body, &mut n);"
                        for idx, b in enumerate(binds)
                    )
                    k_body = " ".join(
                        f"(&&crate::__rp::Wrap({b})).rp_field_key(d + 1, out); out.push(',');"
                        for b in binds
                    )
                cnt_arms.append(f"{pat} => {{ let mut tot = 0usize; {c_body} tot.max(1) }}")
                fmt_arms.append(
                    f"{pat} => {{ let mut body = format!(\"variant\\x1d{{}}\", st.emit_str_lit({json.dumps(vname)})); "
                    f"let mut n = 1usize; {f_body} crate::__rp::head(out, \"rec\", n); out.push('\\x01'); out.push_str(&body); }}"
                )
                kind_arms.append(f"{pat} => \"rec\",")
                key_arms.append(
                    f"{pat} => {{ out.push_str({json.dumps(vname + '(')}); if d < 6 {{ {k_body} }} out.push(')'); }}"
                )
            else:
                binds = [(fn, f"__f{idx}") for idx, fn in enumerate(vfields)]
                pat = f"Self::{vname} {{ " + ", ".join(f"{fn}: ref {b}" for fn, b in binds) + " }"
                if generic:
                    c_body = " ".join(
                        f"if tot < 512 {{ tot += crate::__rp::RpTrace::rp_count({b}, d + 1, st).max(1); }}"
                        for _, b in binds
                    )
                    f_body = " ".join(
                        f"body.push('\\x1f'); n += 1; body.push_str({json.dumps(fn)}); body.push('\\x1d'); "
                        f"body.push_str(&st.emit_child({b}, d + 1).to_string());"
                        for fn, b in binds
                    )
                    k_body = " ".join(
                        f"out.push_str({json.dumps(fn + ':')}); crate::__rp::RpTrace::rp_eq_key({b}, d + 1, out); out.push(',');"
                        for fn, b in binds
                    )
                else:
                    c_body = " ".join(
                        f"if tot < 512 {{ if let Some(c) = (&&crate::__rp::Wrap({b})).rp_field_count(d + 1, st) {{ tot += c; }} }}"
                        for _, b in binds
                    )
                    f_body = " ".join(
                        f"(&&crate::__rp::Wrap({b})).rp_field_emit({json.dumps(fn)}, d + 1, st, &mut body, &mut n);"
                        for fn, b in binds
                    )
                    k_body = " ".join(
                        f"out.push_str({json.dumps(fn + ':')}); (&&crate::__rp::Wrap({b})).rp_field_key(d + 1, out); out.push(',');"
                        for fn, b in binds
                    )
                cnt_arms.append(f"{pat} => {{ let mut tot = 0usize; {c_body} tot.max(1) }}")
                fmt_arms.append(
                    f"{pat} => {{ let mut body = format!(\"variant\\x1d{{}}\", st.emit_str_lit({json.dumps(vname)})); "
                    f"let mut n = 1usize; {f_body} crate::__rp::head(out, \"rec\", n); out.push('\\x01'); out.push_str(&body); }}"
                )
                kind_arms.append(f"{pat} => \"rec\",")
                key_arms.append(
                    f"{pat} => {{ out.push_str({json.dumps(vname + '{')}); if d < 6 {{ {k_body} }} out.push('}}'); }}"
                )

        code = (
            f" impl{impl_gen} crate::__rp::RpTrace for {name}{ty_args}{where_clause} {{ "
            f"fn rp_count(&self, d: usize, st: &mut crate::__rp::State) -> usize {{ "
            f"if d > 6 {{ return 1; }} {use_traits}match self {{ {' '.join(cnt_arms)} }} }} "
            f"fn rp_format(&self, out: &mut String, d: usize, st: &mut crate::__rp::State) {{ "
            f"if d > 6 {{ crate::__rp::head(out, \"str\", 1); out.push('…'); return; }} "
            f"{use_traits}match self {{ {' '.join(fmt_arms)} }} }} "
            f"fn rp_kind_name(&self) -> &'static str {{ match self {{ {' '.join(kind_arms)} }} }} "
            f"fn rp_eq_key(&self, d: usize, out: &mut String) {{ {use_traits}match self {{ {' '.join(key_arms)} }} }} }}"
        )
        self.impls.append(ImplSite(impl_id=impl_id, pos=insert_pos, code=code))

    def parse_struct_fields(self, open_b: int, close_b: int) -> list[tuple[str, str]]:
        fields: list[tuple[str, str]] = []
        i = open_b + 1
        while i < close_b:
            i, _ = self.skip_attrs(i, close_b)
            i = self.skip_vis(i, close_b)
            if i < close_b and self.toks[i].kind == "IDENT":
                fname = self.toks[i].text
                fields.append((fname, fname))
            while i < close_b:
                t = self.toks[i].text
                if t in ("(", "[", "{"):
                    i = self.skip_balanced(i, close_b)
                    continue
                if t == ",":
                    i += 1
                    break
                i += 1
        return fields

    def count_tuple_fields(self, open_p: int, close_p: int) -> int:
        count = 0
        i = open_p + 1
        while i < close_p:
            start = i
            while i < close_p:
                t = self.toks[i].text
                if t in ("(", "[", "{"):
                    i = self.skip_balanced(i, close_p)
                    continue
                if t == "<":
                    j = self.skip_angles(i, close_p)
                    i = j if j > i else i + 1
                    continue
                if t == ",":
                    break
                i += 1
            if i > start:
                count += 1
            if i < close_p and self.toks[i].text == ",":
                i += 1
        return count

    def parse_enum_variants(self, open_b: int, close_b: int) -> list[tuple[str, str, list[str]]]:
        variants: list[tuple[str, str, list[str]]] = []
        i = open_b + 1
        while i < close_b:
            i, _ = self.skip_attrs(i, close_b)
            if i >= close_b or self.toks[i].kind != "IDENT":
                break
            vname = self.toks[i].text
            i += 1
            if i < close_b and self.toks[i].text == "(":
                cl = self.match.get(i, i)
                cnt = self.count_tuple_fields(i, cl)
                variants.append((vname, "tuple", [str(k) for k in range(cnt)]))
                i = cl + 1
            elif i < close_b and self.toks[i].text == "{":
                cl = self.match.get(i, i)
                flds = [f[0] for f in self.parse_struct_fields(i, cl)]
                variants.append((vname, "struct", flds))
                i = cl + 1
            else:
                variants.append((vname, "unit", []))
            while i < close_b:
                t = self.toks[i].text
                if t in ("(", "[", "{"):
                    i = self.skip_balanced(i, close_b)
                    continue
                if t == ",":
                    i += 1
                    break
                i += 1
        return variants

    def walk_items(self, start: int, end: int, in_impl_or_mod: bool = False, skip_fns: bool = False) -> None:
        i = start
        while i < end:
            i, attrs = self.skip_attrs(i, end)
            if i >= end:
                break
            i = self.skip_vis(i, end)
            is_const = False
            is_extern = False
            while i < end and self.toks[i].kind == "IDENT" and self.toks[i].text in ("default", "const", "async", "unsafe", "extern"):
                kw = self.toks[i].text
                if kw == "const":
                    is_const = True
                elif kw == "extern":
                    is_extern = True
                    i += 1
                    if i < end and self.toks[i].kind == "STRING":
                        i += 1
                    continue
                i += 1
            if i >= end:
                break
            tk = self.toks[i]
            if tk.kind == "IDENT" and tk.text == "fn":
                i = self.parse_fn(i, end, is_const=is_const, is_extern=is_extern, in_impl_or_mod=in_impl_or_mod, skip_fn=skip_fns)
            elif tk.kind == "IDENT" and tk.text == "struct":
                i = self.parse_struct(i, end, attrs)
            elif tk.kind == "IDENT" and tk.text == "enum":
                i = self.parse_enum(i, end)
            elif tk.kind == "IDENT" and tk.text == "impl":
                i = self.parse_impl(i, end)
            elif tk.kind == "IDENT" and tk.text == "mod":
                i = self.parse_mod(i, end)
            elif tk.kind == "IDENT" and tk.text == "macro_rules":
                i = self.skip_item(i, end)
            else:
                i = self.skip_item(i, end)

    def skip_item(self, i: int, end: int) -> int:
        while i < end:
            t = self.toks[i].text
            if t == "{":
                return self.skip_balanced(i, end)
            if t in ("(", "["):
                i = self.skip_balanced(i, end)
                continue
            if t == ";":
                return i + 1
            i += 1
        return end

    def parse_mod(self, i: int, end: int) -> int:
        i += 1
        if i < end and self.toks[i].kind == "IDENT":
            i += 1
        if i < end and self.toks[i].text == "{":
            cl = self.match.get(i, i)
            self.walk_items(i + 1, cl, in_impl_or_mod=True, skip_fns=False)
            return cl + 1
        return self.skip_item(i, end)

    def parse_impl(self, i: int, end: int) -> int:
        i += 1
        if i < end and self.toks[i].text == "<":
            i = self.skip_angles(i, end)
        hdr_start = i
        while i < end and self.toks[i].text != "{":
            t = self.toks[i].text
            if t in ("(", "["):
                i = self.skip_balanced(i, end)
            elif t == "<":
                j = self.skip_angles(i, end)
                i = j if j > i else i + 1
            else:
                i += 1
        if i >= end:
            return end
        skip_fns = False
        for k in range(hdr_start, i):
            if self.toks[k].kind == "IDENT" and self.toks[k].text == "for":
                p = k - 1
                if p >= hdr_start and self.toks[p].text == ">":
                    depth = 1
                    p -= 1
                    while p >= hdr_start and depth > 0:
                        if self.toks[p].text == ">":
                            depth += 1
                        elif self.toks[p].text == "<":
                            depth -= 1
                        p -= 1
                if p >= hdr_start and self.toks[p].kind == "IDENT" and self.toks[p].text in SKIP_TRAITS:
                    skip_fns = True
                break
        cl = self.match.get(i, i)
        self.walk_items(i + 1, cl, in_impl_or_mod=True, skip_fns=skip_fns)
        return cl + 1

    def parse_struct(self, i: int, end: int, attrs: list[str]) -> int:
        is_packed = any("packed" in a for a in attrs)
        i += 1
        if i >= end or self.toks[i].kind != "IDENT":
            return self.skip_item(i, end)
        name = self.toks[i].text
        i += 1
        impl_gen, ty_args, type_names = "", "", []
        if i < end and self.toks[i].text == "<":
            ang_end = self.skip_angles(i, end)
            if ang_end > i:
                impl_gen, ty_args, type_names = self.parse_generics(i, ang_end - 1)
                i = ang_end

        if i < end and self.toks[i].text == "(":
            cl = self.match.get(i, i)
            cnt = self.count_tuple_fields(i, cl)
            i = cl + 1
            where_start = i
            while i < end and self.toks[i].text != ";":
                i = self.skip_balanced(i, end) if self.toks[i].text in ("(", "[", "{") else i + 1
            where_text = self.src[self.toks[where_start].start:self.toks[i - 1].end] if i > where_start else ""
            semi_end = self.toks[i].end if i < end else self.toks[end - 1].end
            if not is_packed:
                fields = [(str(k), str(k)) for k in range(cnt)]
                self.emit_struct_impl(name, impl_gen, ty_args, type_names, where_text, fields, cnt == 0, semi_end)
            return i + 1 if i < end else end

        where_start = i
        while i < end and self.toks[i].text not in ("{", ";"):
            if self.toks[i].text in ("(", "["):
                i = self.skip_balanced(i, end)
            elif self.toks[i].text == "<":
                j = self.skip_angles(i, end)
                i = j if j > i else i + 1
            else:
                i += 1
        where_text = self.src[self.toks[where_start].start:self.toks[i - 1].end] if i > where_start else ""
        if i >= end:
            return end
        if self.toks[i].text == ";":
            if not is_packed:
                self.emit_struct_impl(name, impl_gen, ty_args, type_names, where_text, [], True, self.toks[i].end)
            return i + 1
        cl = self.match.get(i, i)
        fields = self.parse_struct_fields(i, cl)
        if not is_packed:
            self.emit_struct_impl(name, impl_gen, ty_args, type_names, where_text, fields, False, self.toks[cl].end)
        return cl + 1

    def parse_enum(self, i: int, end: int) -> int:
        i += 1
        if i >= end or self.toks[i].kind != "IDENT":
            return self.skip_item(i, end)
        name = self.toks[i].text
        i += 1
        impl_gen, ty_args, type_names = "", "", []
        if i < end and self.toks[i].text == "<":
            ang_end = self.skip_angles(i, end)
            if ang_end > i:
                impl_gen, ty_args, type_names = self.parse_generics(i, ang_end - 1)
                i = ang_end
        where_start = i
        while i < end and self.toks[i].text not in ("{", ";"):
            if self.toks[i].text in ("(", "["):
                i = self.skip_balanced(i, end)
            elif self.toks[i].text == "<":
                j = self.skip_angles(i, end)
                i = j if j > i else i + 1
            else:
                i += 1
        where_text = self.src[self.toks[where_start].start:self.toks[i - 1].end] if i > where_start else ""
        if i >= end or self.toks[i].text != "{":
            return i + 1 if i < end else end
        cl = self.match.get(i, i)
        variants = self.parse_enum_variants(i, cl)
        if variants:
            self.emit_enum_impl(name, impl_gen, ty_args, type_names, where_text, variants, self.toks[cl].end)
        return cl + 1

    def parse_fn(
        self,
        i: int,
        end: int,
        is_const: bool,
        is_extern: bool,
        in_impl_or_mod: bool,
        skip_fn: bool,
    ) -> int:
        i += 1
        if i >= end or self.toks[i].kind != "IDENT":
            return self.skip_item(i, end)
        fn_name = self.toks[i].text
        i += 1
        if i < end and self.toks[i].text == "<":
            i = self.skip_angles(i, end)
        if i >= end or self.toks[i].text != "(":
            return self.skip_item(i, end)
        open_p = i
        close_p = self.match.get(open_p, open_p)
        i = close_p + 1
        has_non_unit_ret = False
        if i < end and self.toks[i].text == "->":
            ret_start = i + 1
            i += 1
            while i < end and self.toks[i].text not in ("{", ";") and not (self.toks[i].kind == "IDENT" and self.toks[i].text == "where"):
                if self.toks[i].text in ("(", "["):
                    i = self.skip_balanced(i, end)
                elif self.toks[i].text == "<":
                    j = self.skip_angles(i, end)
                    i = j if j > i else i + 1
                else:
                    i += 1
            ret_str = self.src[self.toks[ret_start].start:self.toks[i - 1].end].strip() if i > ret_start else ""
            if ret_str not in ("", "()"):
                has_non_unit_ret = True
        while i < end and self.toks[i].text not in ("{", ";"):
            if self.toks[i].text in ("(", "["):
                i = self.skip_balanced(i, end)
            elif self.toks[i].text == "<":
                j = self.skip_angles(i, end)
                i = j if j > i else i + 1
            else:
                i += 1
        if i >= end or self.toks[i].text != "{":
            return i + 1 if i < end else end
        open_b = i
        close_b = self.match.get(open_b, open_b)
        if is_const or is_extern or skip_fn:
            return close_b + 1

        is_main = fn_name == "main" and not in_impl_or_mod
        params = [] if is_main else self.extract_fn_params(open_p, close_p)
        if is_main:
            lead = f" let __rp_mg = crate::__rp::init_main({self.max_line}); let __rp_f = crate::__rp::enter(\"main\"); "
        else:
            lead = f" let __rp_f = crate::__rp::enter({json.dumps(fn_name)}); "
        self.add_raw(self.toks[open_b].end, lead)
        prev_fn = self.cur_fn_id
        self.next_fn_id += 1
        self.cur_fn_id = self.next_fn_id
        ended_with_tail, ended_with_ret = self.instrument_block(
            open_b, close_b, list(params), set(), is_loop_body=False, loop_line=0
        )
        if not has_non_unit_ret and not ended_with_tail and not ended_with_ret:
            self.add_probe(self.toks[close_b].start, self.toks[close_b].line, self._last_block_scope, self._last_block_uninit)
        self.cur_fn_id = prev_fn
        return close_b + 1

    def instrument_block(
        self,
        open_b: int,
        close_b: int,
        scope: list[str],
        uninit: set[str],
        is_loop_body: bool = False,
        loop_line: int = 0,
    ) -> tuple[bool, bool]:
        cur_scope = list(scope)
        cur_uninit = set(uninit)
        if is_loop_body:
            self.add_probe(self.toks[open_b].end, loop_line, cur_scope, cur_uninit)

        i = open_b + 1
        ended_with_tail = False
        ended_with_ret = False

        while i < close_b:
            if self.toks[i].text == ";":
                i += 1
                continue
            stmt_start = i
            j, attrs = self.skip_attrs(i, close_b)
            if j >= close_b:
                break

            if self.is_item_start(i, close_b):
                ended_with_tail = False
                ended_with_ret = False
                item_end = self.walk_single_item(i, close_b)
                i = item_end
                continue

            tk = self.toks[j]
            line = self.toks[stmt_start].line

            if tk.kind == "IDENT" and tk.text == "let":
                ended_with_tail = False
                ended_with_ret = False
                self.add_probe(self.toks[stmt_start].start, line, cur_scope, cur_uninit)
                pat_start = j + 1
                k = pat_start
                while k < close_b and self.toks[k].text not in (":", "=", ";"):
                    if self.toks[k].text in ("(", "[", "{"):
                        k = self.skip_balanced(k, close_b)
                    else:
                        k += 1
                pat_end = k
                if k < close_b and self.toks[k].text == ":":
                    k += 1
                    while k < close_b and self.toks[k].text not in ("=", ";"):
                        if self.toks[k].text in ("(", "[", "{"):
                            k = self.skip_balanced(k, close_b)
                        elif self.toks[k].text == "<":
                            nxt = self.skip_angles(k, close_b)
                            k = nxt if nxt > k else k + 1
                        else:
                            k += 1
                has_init = k < close_b and self.toks[k].text == "="
                if has_init:
                    init_start = k + 1
                    k += 1
                    while k < close_b and self.toks[k].text != ";":
                        if self.toks[k].text in ("(", "[", "{"):
                            k = self.skip_balanced(k, close_b)
                        else:
                            k += 1
                    self.instrument_expr_region(init_start, k, cur_scope, cur_uninit)
                new_names = self.extract_pat_names(pat_start, pat_end, is_match=False)
                for nm in new_names:
                    if nm in cur_scope:
                        cur_scope.remove(nm)
                    cur_scope.append(nm)
                    if has_init:
                        cur_uninit.discard(nm)
                    else:
                        cur_uninit.add(nm)
                i = k + 1 if k < close_b and self.toks[k].text == ";" else k
                continue

            eff_j = j
            if tk.kind == "LIFETIME" and j + 2 < close_b and self.toks[j + 1].text == ":":
                eff_j = j + 2
                tk = self.toks[eff_j]

            if tk.kind == "IDENT" and tk.text == "if":
                self.add_probe(self.toks[stmt_start].start, line, cur_scope, cur_uninit)
                after = self.instrument_if(eff_j, close_b, cur_scope, cur_uninit)
                after, is_tail = self.finish_block_expr_stmt(after, close_b, cur_scope, cur_uninit)
                ended_with_tail = is_tail
                ended_with_ret = False
                i = after
                continue

            if tk.kind == "IDENT" and tk.text == "match":
                self.add_probe(self.toks[stmt_start].start, line, cur_scope, cur_uninit)
                after = self.instrument_match(eff_j, close_b, cur_scope, cur_uninit)
                after, is_tail = self.finish_block_expr_stmt(after, close_b, cur_scope, cur_uninit)
                ended_with_tail = is_tail
                ended_with_ret = False
                i = after
                continue

            if tk.kind == "IDENT" and tk.text == "while":
                self.add_probe(self.toks[stmt_start].start, line, cur_scope, cur_uninit)
                after = self.instrument_while(eff_j, close_b, cur_scope, cur_uninit, line)
                after, is_tail = self.finish_block_expr_stmt(after, close_b, cur_scope, cur_uninit)
                ended_with_tail = is_tail
                ended_with_ret = False
                i = after
                continue

            if tk.kind == "IDENT" and tk.text == "loop":
                self.add_probe(self.toks[stmt_start].start, line, cur_scope, cur_uninit)
                after = self.instrument_loop(eff_j, close_b, cur_scope, cur_uninit, line)
                after, is_tail = self.finish_block_expr_stmt(after, close_b, cur_scope, cur_uninit)
                ended_with_tail = is_tail
                ended_with_ret = False
                i = after
                continue

            if tk.kind == "IDENT" and tk.text == "for":
                self.add_probe(self.toks[stmt_start].start, line, cur_scope, cur_uninit)
                after = self.instrument_for(eff_j, close_b, cur_scope, cur_uninit, line)
                after, is_tail = self.finish_block_expr_stmt(after, close_b, cur_scope, cur_uninit)
                ended_with_tail = is_tail
                ended_with_ret = False
                i = after
                continue

            if tk.text == "{" or (tk.kind == "IDENT" and tk.text == "unsafe" and eff_j + 1 < close_b and self.toks[eff_j + 1].text == "{"):
                b_open = eff_j if tk.text == "{" else eff_j + 1
                b_close = self.match.get(b_open, b_open)
                self.add_probe(self.toks[stmt_start].start, line, cur_scope, cur_uninit)
                self.instrument_block(b_open, b_close, cur_scope, cur_uninit)
                after, is_tail = self.finish_block_expr_stmt(b_close + 1, close_b, cur_scope, cur_uninit)
                ended_with_tail = is_tail
                ended_with_ret = False
                i = after
                continue

            k = j
            while k < close_b and self.toks[k].text != ";":
                if self.toks[k].text in ("(", "[", "{"):
                    k = self.skip_balanced(k, close_b)
                else:
                    k += 1
            self.add_probe(self.toks[stmt_start].start, line, cur_scope, cur_uninit)
            self.instrument_expr_region(j, k, cur_scope, cur_uninit)

            if j + 1 < k and self.toks[j].kind == "IDENT" and self.toks[j + 1].text == "=":
                cur_uninit.discard(self.toks[j].text)

            is_ret = tk.kind == "IDENT" and tk.text in ("return", "break", "continue")
            if k < close_b and self.toks[k].text == ";":
                ended_with_tail = False
                ended_with_ret = is_ret
                i = k + 1
            else:
                ended_with_tail = not is_ret
                ended_with_ret = is_ret
                i = k

        self._last_block_scope = cur_scope
        self._last_block_uninit = cur_uninit
        return ended_with_tail, ended_with_ret

    def walk_single_item(self, i: int, end: int) -> int:
        j, attrs = self.skip_attrs(i, end)
        j = self.skip_vis(j, end)
        is_const = False
        is_extern = False
        while j < end and self.toks[j].kind == "IDENT" and self.toks[j].text in ("default", "const", "async", "unsafe", "extern"):
            if self.toks[j].text == "const":
                is_const = True
            elif self.toks[j].text == "extern":
                is_extern = True
                j += 1
                if j < end and self.toks[j].kind == "STRING":
                    j += 1
                continue
            j += 1
        if j >= end:
            return end
        tk = self.toks[j]
        if tk.kind == "IDENT" and tk.text == "fn":
            return self.parse_fn(j, end, is_const=is_const, is_extern=is_extern, in_impl_or_mod=True, skip_fn=False)
        if tk.kind == "IDENT" and tk.text == "struct":
            return self.parse_struct(j, end, attrs)
        if tk.kind == "IDENT" and tk.text == "enum":
            return self.parse_enum(j, end)
        if tk.kind == "IDENT" and tk.text == "impl":
            return self.parse_impl(j, end)
        if tk.kind == "IDENT" and tk.text == "mod":
            return self.parse_mod(j, end)
        return self.skip_item(j, end)

    def finish_block_expr_stmt(self, after: int, close_b: int, scope: list[str], uninit: set[str]) -> tuple[int, bool]:
        if after < close_b and self.toks[after].text == ";":
            return after + 1, False
        if after >= close_b:
            return after, True
        nxt = self.toks[after]
        if nxt.text in (".", "?", "+", "-", "*", "/", "%", "&", "|", "^", "&&", "||", "==", "!=", "<", ">", "<=", ">=", "<<", ">>") or (
            nxt.kind == "IDENT" and nxt.text == "as"
        ):
            k = after
            while k < close_b and self.toks[k].text != ";":
                if self.toks[k].text in ("(", "[", "{"):
                    k = self.skip_balanced(k, close_b)
                else:
                    k += 1
            self.instrument_expr_region(after, k, scope, uninit)
            if k < close_b and self.toks[k].text == ";":
                return k + 1, False
            return k, True
        return after, False

    def find_header_brace(self, start: int, end: int) -> int:
        i = start
        while i < end:
            t = self.toks[i].text
            if t == "{":
                return i
            if t in ("(", "["):
                i = self.skip_balanced(i, end)
            else:
                i += 1
        return end

    def instrument_if(self, i: int, end: int, scope: list[str], uninit: set[str]) -> int:
        k = i + 1
        extra: list[str] = []
        if k < end and self.toks[k].kind == "IDENT" and self.toks[k].text == "let":
            pat_start = k + 1
            eq = pat_start
            while eq < end and self.toks[eq].text != "=" and self.toks[eq].text != "{":
                eq = self.skip_balanced(eq, end) if self.toks[eq].text in ("(", "[", "{") else eq + 1
            extra = self.extract_pat_names(pat_start, eq, is_match=True)
            cond_start = eq + 1
        else:
            cond_start = k
        open_b = self.find_header_brace(cond_start, end)
        if open_b >= end:
            return end
        self.instrument_expr_region(cond_start, open_b, scope, uninit)
        close_b = self.match.get(open_b, open_b)
        branch_scope = list(scope)
        branch_uninit = set(uninit)
        for nm in extra:
            if nm in branch_scope:
                branch_scope.remove(nm)
            branch_scope.append(nm)
            branch_uninit.discard(nm)
        self.instrument_block(open_b, close_b, branch_scope, branch_uninit)
        after = close_b + 1
        if after < end and self.toks[after].kind == "IDENT" and self.toks[after].text == "else":
            after += 1
            if after < end and self.toks[after].kind == "IDENT" and self.toks[after].text == "if":
                return self.instrument_if(after, end, scope, uninit)
            if after < end and self.toks[after].text == "{":
                e_close = self.match.get(after, after)
                self.instrument_block(after, e_close, scope, uninit)
                return e_close + 1
        return after

    def instrument_while(self, i: int, end: int, scope: list[str], uninit: set[str], loop_line: int) -> int:
        k = i + 1
        extra: list[str] = []
        if k < end and self.toks[k].kind == "IDENT" and self.toks[k].text == "let":
            pat_start = k + 1
            eq = pat_start
            while eq < end and self.toks[eq].text != "=" and self.toks[eq].text != "{":
                eq = self.skip_balanced(eq, end) if self.toks[eq].text in ("(", "[", "{") else eq + 1
            extra = self.extract_pat_names(pat_start, eq, is_match=True)
            cond_start = eq + 1
        else:
            cond_start = k
        open_b = self.find_header_brace(cond_start, end)
        if open_b >= end:
            return end
        self.instrument_expr_region(cond_start, open_b, scope, uninit)
        close_b = self.match.get(open_b, open_b)
        body_scope = list(scope)
        body_uninit = set(uninit)
        for nm in extra:
            if nm in body_scope:
                body_scope.remove(nm)
            body_scope.append(nm)
            body_uninit.discard(nm)
        self.instrument_block(open_b, close_b, body_scope, body_uninit, is_loop_body=True, loop_line=loop_line)
        return close_b + 1

    def instrument_loop(self, i: int, end: int, scope: list[str], uninit: set[str], loop_line: int) -> int:
        open_b = self.find_header_brace(i + 1, end)
        if open_b >= end:
            return end
        close_b = self.match.get(open_b, open_b)
        self.instrument_block(open_b, close_b, scope, uninit, is_loop_body=True, loop_line=loop_line)
        return close_b + 1

    def instrument_for(self, i: int, end: int, scope: list[str], uninit: set[str], loop_line: int) -> int:
        pat_start = i + 1
        k = pat_start
        while k < end and not (self.toks[k].kind == "IDENT" and self.toks[k].text == "in"):
            k = self.skip_balanced(k, end) if self.toks[k].text in ("(", "[", "{") else k + 1
        if k >= end:
            return end
        pat_names = self.extract_pat_names(pat_start, k, is_match=False)
        iter_start = k + 1
        open_b = self.find_header_brace(iter_start, end)
        if open_b >= end:
            return end
        self.instrument_expr_region(iter_start, open_b, scope, uninit)
        close_b = self.match.get(open_b, open_b)
        body_scope = list(scope)
        body_uninit = set(uninit)
        for nm in pat_names:
            if nm in body_scope:
                body_scope.remove(nm)
            body_scope.append(nm)
            body_uninit.discard(nm)
        self.instrument_block(open_b, close_b, body_scope, body_uninit, is_loop_body=True, loop_line=loop_line)
        return close_b + 1

    def instrument_match(self, i: int, end: int, scope: list[str], uninit: set[str]) -> int:
        open_b = self.find_header_brace(i + 1, end)
        if open_b >= end:
            return end
        self.instrument_expr_region(i + 1, open_b, scope, uninit)
        close_b = self.match.get(open_b, open_b)
        k = open_b + 1
        while k < close_b:
            k, _ = self.skip_attrs(k, close_b)
            if k >= close_b:
                break
            pat_start = k
            guard_start = -1
            arrow = -1
            while k < close_b:
                t = self.toks[k].text
                if t in ("(", "[", "{"):
                    k = self.skip_balanced(k, close_b)
                    continue
                if t == "if" and self.toks[k].kind == "IDENT" and guard_start < 0:
                    guard_start = k
                elif t == "=>":
                    arrow = k
                    break
                k += 1
            if arrow < 0:
                break
            pat_end = guard_start if guard_start >= 0 else arrow
            arm_names = self.extract_pat_names(pat_start, pat_end, is_match=True)
            arm_scope = list(scope)
            arm_uninit = set(uninit)
            for nm in arm_names:
                if nm in arm_scope:
                    arm_scope.remove(nm)
                arm_scope.append(nm)
                arm_uninit.discard(nm)
            if guard_start >= 0:
                self.instrument_expr_region(guard_start + 1, arrow, arm_scope, arm_uninit)
            body_start = arrow + 1
            if body_start >= close_b:
                break
            if self.toks[body_start].text == "{":
                b_close = self.match.get(body_start, body_start)
                self.instrument_block(body_start, b_close, arm_scope, arm_uninit)
                k = b_close + 1
                if k < close_b and self.toks[k].text == ",":
                    k += 1
            else:
                k = body_start
                while k < close_b and self.toks[k].text != ",":
                    if self.toks[k].text in ("(", "[", "{"):
                        k = self.skip_balanced(k, close_b)
                    else:
                        k += 1
                self.instrument_expr_region(body_start, k, arm_scope, arm_uninit)
                if k < close_b and self.toks[k].text == ",":
                    k += 1
        return close_b + 1

    def instrument_expr_region(self, start: int, end: int, scope: list[str], uninit: set[str]) -> None:
        """Rewrites subscripts and instruments nested control-flow blocks inside an expression span."""
        if start >= end:
            return
        self.rewrite_subscripts_in_range(start, end)
        i = start
        while i < end:
            tk = self.toks[i]
            if tk.kind == "IDENT" and i + 2 < end and self.toks[i + 1].text == "!" and self.toks[i + 2].text in ("(", "[", "{"):
                i = self.skip_balanced(i + 2, end)
                continue
            if tk.text == "|" or (tk.kind == "IDENT" and tk.text == "move" and i + 1 < end and self.toks[i + 1].text == "|"):
                p = i + 1 if tk.text == "|" else i + 2
                while p < end and self.toks[p].text != "|":
                    p = self.skip_balanced(p, end) if self.toks[p].text in ("(", "[", "{") else p + 1
                if p < end and self.toks[p].text == "|":
                    p += 1
                    if p < end and self.toks[p].text == "->":
                        p += 1
                        while p < end and self.toks[p].text != "{":
                            p = self.skip_balanced(p, end) if self.toks[p].text in ("(", "[", "{") else p + 1
                    if p < end and self.toks[p].text == "{":
                        i = self.skip_balanced(p, end)
                        continue
            if tk.kind == "IDENT" and tk.text == "if":
                i = self.instrument_if(i, end, scope, uninit)
                continue
            if tk.kind == "IDENT" and tk.text == "match":
                i = self.instrument_match(i, end, scope, uninit)
                continue
            if tk.kind == "IDENT" and tk.text == "while":
                i = self.instrument_while(i, end, scope, uninit, tk.line)
                continue
            if tk.kind == "IDENT" and tk.text == "loop":
                i = self.instrument_loop(i, end, scope, uninit, tk.line)
                continue
            if tk.kind == "IDENT" and tk.text == "for":
                i = self.instrument_for(i, end, scope, uninit, tk.line)
                continue
            if tk.text == "{":
                prev_t = self.toks[i - 1] if i > start else None
                is_struct_lit = prev_t is not None and (prev_t.kind == "IDENT" and prev_t.text not in ("else", "unsafe", "move", "async", "return", "break", "in", "match"))
                cl = self.match.get(i, i)
                if not is_struct_lit:
                    self.instrument_block(i, cl, scope, uninit)
                i = cl + 1
                continue
            i += 1

    def rewrite_subscripts_in_range(self, start: int, end: int) -> None:
        i = start
        while i < end:
            tk = self.toks[i]
            if tk.kind == "IDENT" and i + 2 < end and self.toks[i + 1].text == "!" and self.toks[i + 2].text in ("(", "[", "{"):
                i = self.skip_balanced(i + 2, end)
                continue
            if tk.text in ("#", "#!") and i + 1 < end and self.toks[i + 1].text == "[":
                i = self.skip_balanced(i + 1, end)
                continue
            if tk.text == "::" and i + 1 < end and self.toks[i + 1].text == "<":
                nxt = self.skip_angles(i + 1, end)
                i = nxt if nxt > i + 1 else i + 2
                continue
            if tk.text == "{":
                prev_t = self.toks[i - 1] if i > start else None
                is_struct_lit = prev_t is not None and prev_t.kind == "IDENT" and prev_t.text not in ("else", "unsafe", "move", "async", "return", "break", "in", "match")
                if not is_struct_lit:
                    i = self.skip_balanced(i, end)
                    continue
            if tk.text == "[":
                rb = self.match.get(i, -1)
                if rb > i and rb < end and self.is_subscript_bracket(i, start):
                    base_start = self.find_subscript_base(i, start)
                    if base_start >= start and base_start < i:
                        span = (self.toks[base_start].start, self.toks[rb].end)
                        if span not in self.sub_spans:
                            self.sub_spans.add(span)
                            is_mut = self.is_mut_subscript(base_start, rb, start, end)
                            sub_id = self.next_sub_id
                            self.next_sub_id += 1
                            self.subs.append(SubSite(
                                sub_id=sub_id,
                                base_start=self.toks[base_start].start,
                                base_end=self.toks[i - 1].end,
                                lb_pos=self.toks[i].start,
                                rb_pos=self.toks[rb].start,
                                is_mut=is_mut,
                            ))
            i += 1

    def is_subscript_bracket(self, lb: int, start: int) -> bool:
        if lb <= start:
            return False
        prev = self.toks[lb - 1]
        if prev.kind == "IDENT":
            if prev.text in KEYWORDS_NOT_SUB_BASE:
                return False
            return True
        if prev.kind == "NUM":
            return lb - 2 >= start and self.toks[lb - 2].text == "."
        if prev.text in (")", "]"):
            return True
        return False

    def find_subscript_base(self, lb: int, start: int) -> int:
        k = lb - 1
        while k >= start:
            t = self.toks[k]
            if t.text in (")", "]"):
                op = self.match.get(k, -1)
                if op < start:
                    return -1
                k = op - 1
                if k >= start and self.toks[k].text == ">" and k - 1 >= start:
                    p = self.skip_angles_back(k, start)
                    if p >= start and self.toks[p].text == "::":
                        k = p - 1
                if k >= start and (self.toks[k].kind in ("IDENT", "NUM") or self.toks[k].text in (")", "]")):
                    if self.toks[k].kind == "IDENT" and self.toks[k].text in KEYWORDS_NOT_SUB_BASE:
                        return op
                    continue
                return op
            if t.kind in ("IDENT", "NUM"):
                if t.kind == "IDENT" and t.text in KEYWORDS_NOT_SUB_BASE:
                    return k + 1
                if k - 1 >= start and self.toks[k - 1].text in (".", "::"):
                    k -= 2
                    continue
                return k
            if t.text == "?":
                k -= 1
                continue
            return k + 1
        return start

    def skip_angles_back(self, gt: int, start: int) -> int:
        depth = 0
        k = gt
        while k >= start:
            t = self.toks[k].text
            if t == ">":
                depth += 1
            elif t == ">>":
                depth += 2
            elif t == "<":
                depth -= 1
                if depth <= 0:
                    return k - 1
            elif t in (")", "]", "}"):
                k = self.match.get(k, k) - 1
                continue
            elif t in (";", "{"):
                return -1
            k -= 1
        return -1

    def is_mut_subscript(self, base_start: int, rb: int, start: int, end: int) -> bool:
        if base_start >= start + 2 and self.toks[base_start - 1].text == "mut" and self.toks[base_start - 2].text == "&":
            return True

        k = rb + 1
        while k < end:
            t = self.toks[k].text
            if t == "[":
                cl = self.match.get(k, -1)
                if cl < 0 or cl >= end:
                    break
                k = cl + 1
                continue
            if t == "." and k + 1 < end:
                member = self.toks[k + 1]
                after_m = k + 2
                if after_m < end and self.toks[after_m].text == "::" and after_m + 1 < end and self.toks[after_m + 1].text == "<":
                    after_m = self.skip_angles(after_m + 1, end)
                if after_m < end and self.toks[after_m].text == "(":
                    if member.kind == "IDENT" and member.text in MUT_METHODS:
                        return True
                    return False
                k += 2
                continue
            if t in ASSIGN_OPS:
                return True
            break
        return False

    def analyze(self) -> None:
        self.walk_items(0, len(self.toks), in_impl_or_mod=False, skip_fns=False)

    def render(
        self,
        runtime_src: str,
        disabled_probes: set[int],
        disabled_impls: set[int],
        disabled_subs: set[int],
    ) -> tuple[str, dict[str, list[tuple[int, int, int]]]]:
        """Renders instrumented Rust source and returns UTF-8 byte intervals for tagged regions."""
        edits: list[tuple[int, int, int, str]] = []
        order_seq = 0

        for pos, seq, text in self.raw_inserts:
            order_seq += 1
            edits.append((pos, 2, 0, text))

        for imp in self.impls:
            if imp.impl_id in disabled_impls:
                continue
            text = f"/*__rp_impl:{imp.impl_id}*/{imp.code}/*__rp_impl_end:{imp.impl_id}*/"
            edits.append((imp.pos, 1, 0, text))

        for p in self.probes:
            parts: list[str] = [
                f"{{ use crate::__rp::{{RpPrimary as _, RpFallback as _}}; let mut __rp_s = crate::__rp::begin_step({p.line}); "
            ]
            for vname, pid in zip(p.vars_list, p.probe_ids):
                if pid in disabled_probes:
                    continue
                parts.append(
                    f"/*__rp_p:{pid}*/(&&crate::__rp::Wrap(&{vname})).rp_visit({json.dumps(vname)}, &mut __rp_s);/*__rp_pe:{pid}*/ "
                )
            parts.append("crate::__rp::end_step(__rp_s); } ")
            edits.append((p.pos, 3, 0, "".join(parts)))

        active_subs = [s for s in self.subs if s.sub_id not in disabled_subs]
        active_subs.sort(key=lambda s: (s.base_start, -(s.rb_pos - s.base_start)))
        for idx, s in enumerate(active_subs):
            mac = "crate::__rp_sub_m!" if s.is_mut else "crate::__rp_sub_r!"
            edits.append((s.base_start, 10 + idx, 0, f"/*__rp_s:{s.sub_id}*/(*{mac}("))
            edits.append((s.lb_pos, 5, 1, ", "))
            edits.append((s.rb_pos, 0, 1, f"))/*__rp_se:{s.sub_id}*/"))

        edits.sort(key=lambda e: (e[0], e[1]))
        chunks: list[str] = []
        at = 0
        for off, _prio, drop, text in edits:
            if off > at:
                chunks.append(self.src[at:off])
            chunks.append(text)
            at = max(at, off + drop)
        if at < len(self.src):
            chunks.append(self.src[at:])

        body = "".join(chunks)
        if not body.endswith("\n"):
            body += "\n"
        full = (
            body
            + "#[allow(dead_code, unused_imports, unused_variables, unused_mut, non_camel_case_types, non_snake_case, unreachable_code, unused_assignments)]\n"
            + "mod __rp {\n"
            + runtime_src
            + "\n}\n"
        )
        intervals = collect_tagged_intervals(full)
        return full, intervals


def collect_tagged_intervals(text: str) -> dict[str, list[tuple[int, int, int]]]:
    raw = text.encode("utf-8")
    out: dict[str, list[tuple[int, int, int]]] = {"probe": [], "impl": [], "sub": []}
    specs = [
        ("probe", b"/*__rp_p:", b"/*__rp_pe:"),
        ("impl", b"/*__rp_impl:", b"/*__rp_impl_end:"),
        ("sub", b"/*__rp_s:", b"/*__rp_se:"),
    ]
    for kind, open_pfx, close_pfx in specs:
        pos = 0
        while True:
            s = raw.find(open_pfx, pos)
            if s < 0:
                break
            end_hdr = raw.find(b"*/", s + len(open_pfx))
            if end_hdr < 0:
                break
            id_bytes = raw[s + len(open_pfx):end_hdr]
            try:
                tid = int(id_bytes)
            except ValueError:
                pos = end_hdr + 2
                continue
            close_tag = close_pfx + id_bytes + b"*/"
            e = raw.find(close_tag, end_hdr + 2)
            if e >= 0:
                out[kind].append((s, e + len(close_tag), tid))
            pos = end_hdr + 2
    return out


def span_to_root(span: dict, out_rs_name: str) -> dict:
    cur = span
    while cur.get("expansion") and isinstance(cur["expansion"], dict):
        parent = cur["expansion"].get("span")
        if not parent:
            break
        cur = parent
    return cur


def classify_error(
    msg: dict,
    out_rs_base: str,
    intervals: dict[str, list[tuple[int, int, int]]],
) -> tuple[bool, set[int], set[int], set[int], set[int]]:
    code = (msg.get("code") or {}).get("code", "")
    spans = msg.get("spans") or []
    primaries = [s for s in spans if s.get("is_primary")] or spans

    hit_probes: set[int] = set()
    cascade_probes: set[int] = set()
    hit_impls: set[int] = set()
    hit_subs: set[int] = set()

    def check_spans(span_list: list[dict], allow_probe: bool, allow_impl: bool, allow_sub: bool) -> bool:
        matched_pi = False
        for sp in span_list:
            root = span_to_root(sp, out_rs_base)
            fname = root.get("file_name", "")
            if os.path.basename(fname) != out_rs_base:
                continue
            bs = root.get("byte_start", -1)
            be = root.get("byte_end", -1)
            if bs < 0:
                continue
            if allow_probe:
                for a, b, tid in intervals["probe"]:
                    if a <= bs and be <= b:
                        hit_probes.add(tid)
                        matched_pi = True
            if allow_impl:
                for a, b, tid in intervals["impl"]:
                    if a <= bs and be <= b:
                        hit_impls.add(tid)
                        matched_pi = True
        if matched_pi:
            return True
        if allow_sub:
            matched_s = False
            for sp in span_list:
                root = span_to_root(sp, out_rs_base)
                fname = root.get("file_name", "")
                if os.path.basename(fname) != out_rs_base:
                    continue
                bs = root.get("byte_start", -1)
                be = root.get("byte_end", -1)
                if bs < 0:
                    continue
                best: tuple[int, int] | None = None
                for a, b, tid in intervals["sub"]:
                    if a <= bs and be <= b:
                        if best is None or (b - a) < best[0]:
                            best = (b - a, tid)
                if best is not None:
                    hit_subs.add(best[1])
                    matched_s = True
            return matched_s
        return False

    allow_p = code in PRUNABLE_PROBE_CODES or code == ""
    if check_spans(primaries, allow_probe=allow_p, allow_impl=True, allow_sub=True):
        if code == "E0382":
            cascade_probes |= hit_probes
        return True, hit_probes, cascade_probes, hit_impls, hit_subs

    if code in BORROW_SECONDARY_CODES:
        if check_spans(spans, allow_probe=True, allow_impl=True, allow_sub=True):
            if code == "E0382":
                cascade_probes |= hit_probes
            return True, hit_probes, cascade_probes, hit_impls, hit_subs

    return False, hit_probes, cascade_probes, hit_impls, hit_subs


def compile_with_pruning(
    instr: RustInstrumenter,
    runtime_src: str,
    out_rs: str,
    rustc_path: str,
    work_dir: str,
    out_bin: str,
) -> int:
    out_rs_abs = os.path.abspath(out_rs)
    out_rs_base = os.path.basename(out_rs_abs)
    out_bin_path = out_bin if os.path.isabs(out_bin) else os.path.join(os.path.abspath(work_dir), out_bin)

    disabled_probes: set[int] = set()
    disabled_impls: set[int] = set()
    disabled_subs: set[int] = set()

    cmd = [
        rustc_path,
        "--edition=2021",
        "--error-format=json",
        "-C", "opt-level=0",
        "-C", "debug-assertions=on",
        "-C", "overflow-checks=on",
        "-A", "warnings",
        out_rs_abs,
        "-o", out_bin_path,
    ]

    for attempt in range(5):
        code, intervals = instr.render(runtime_src, disabled_probes, disabled_impls, disabled_subs)
        with open(out_rs_abs, "w", encoding="utf-8") as f:
            f.write(code)

        res = subprocess.run(cmd, cwd=work_dir, capture_output=True, text=True)
        if res.returncode == 0:
            return 0

        errors: list[dict] = []
        for line in res.stderr.splitlines():
            line = line.strip()
            if not line.startswith("{"):
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError:
                continue
            if obj.get("level") == "error":
                # Skip rustc's trailing summary diagnostic ("aborting due to N previous errors").
                if not obj.get("spans") and obj.get("code") is None:
                    continue
                errors.append(obj)

        if not errors or attempt == 4:
            sys.stderr.write(res.stderr)
            return res.returncode

        new_p: set[int] = set()
        cascade_p: set[int] = set()
        new_i: set[int] = set()
        new_s: set[int] = set()
        all_prunable = True

        for err in errors:
            ok, hp, cp, hi, hs = classify_error(err, out_rs_base, intervals)
            if not ok:
                all_prunable = False
                break
            new_p |= hp
            cascade_p |= cp
            new_i |= hi
            new_s |= hs

        if not all_prunable:
            sys.stderr.write(res.stderr)
            return res.returncode

        # For moved/borrow-extending variables, prune all subsequent probes of that variable in the same fn.
        for pid in cascade_p:
            meta = instr.probe_meta.get(pid)
            if meta is None:
                continue
            fn_id, var_name = meta
            for other_pid, (ofn, ovar) in instr.probe_meta.items():
                if ofn == fn_id and ovar == var_name and other_pid >= pid:
                    new_p.add(other_pid)

        added = (new_p - disabled_probes) | (new_i - disabled_impls) | (new_s - disabled_subs)
        if not added:
            sys.stderr.write(res.stderr)
            return res.returncode

        disabled_probes |= new_p
        disabled_impls |= new_i
        disabled_subs |= new_s

    return 1


def main() -> int:
    if len(sys.argv) != 6:
        sys.stderr.write("Usage: instrument_rs.py <src_rs> <out_rs> <rustc_path> <work_dir> <out_bin>\n")
        return 2

    src_rs, out_rs, rustc_path, work_dir, out_bin = sys.argv[1:6]
    with open(src_rs, "r", encoding="utf-8") as f:
        src = f.read()

    rt_path = os.path.join(work_dir, "trace_rs.rs")
    if not os.path.exists(rt_path):
        rt_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "trace_rs.rs")
    with open(rt_path, "r", encoding="utf-8") as f:
        runtime_src = f.read()

    instr = RustInstrumenter(src)
    instr.analyze()
    return compile_with_pruning(instr, runtime_src, out_rs, rustc_path, work_dir, out_bin)


if __name__ == "__main__":
    sys.exit(main())
