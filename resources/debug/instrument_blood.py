"""Instruments and builds a Blood (0.0.19) solution for rippope's debugger.

CLI:
    python3 instrument_blood.py <src_blood> <blood_path> <work_dir> <out_bin>
"""
from dataclasses import dataclass, field
import json
import os
import re
import shutil
import subprocess
import sys

PRIMS = frozenset({"i8", "i16", "i32", "i64", "u8", "u16", "u32", "u64", "f32", "f64", "bool"})
BUILTIN_ARRAY_LENS = frozenset({0, 1, 2, 3, 4, 5, 6, 7, 8, 16})
KEYWORDS = frozenset({
    "namespace", "pub", "priv", "linear", "struct", "enum", "trait", "impl", "for", "fn",
    "let", "mut", "move", "if", "else", "is", "match", "while", "loop", "in", "return",
    "break", "continue", "defer", "errdefer", "try", "catch", "fail", "fails", "needs",
    "provide", "requires", "ensures", "const", "type", "service", "extern", "layer",
    "bundle", "test", "true", "false", "where", "from", "view",
})
CONTINUATION_OPS = frozenset({
    "+", "-", "*", "/", "%", "&", "|", "^", "&&", "||", "<<", ">>",
    "==", "!=", "<", "<=", ">", ">=", "=", "+=", "-=", "*=", "/=", "%=",
    "&=", "|=", "^=", "<<=", ">>=", "??", "?", ".", "..", "..=", "=>", "->",
    "else", "catch", "is",
})
EXPR_END_KINDS = frozenset({"IDENT", "NUM", "STR", "CHAR"})
EXPR_END_TEXTS = frozenset({")", "]", "true", "false"})
MULTI_OPS = (
    "..=", "<<=", ">>=",
    "..", "=>", "->", "??", "==", "!=", "<=", ">=", "&&", "||",
    "<<", ">>", "+=", "-=", "*=", "/=", "%=", "&=", "|=", "^=",
)


@dataclass
class Token:
    kind: str
    text: str
    start: int
    end: int
    line: int
    col: int


def tokenize(src: str) -> list[Token]:
    tokens: list[Token] = []
    n = len(src)
    i = 0
    line = 1
    line_start = 0

    def adv_lines(s: str):
        nonlocal line, line_start
        pos = s.find("\n")
        while pos != -1:
            line += 1
            pos = s.find("\n", pos + 1)

    def scan_string(start_idx: int, triple: bool) -> int:
        nonlocal line, line_start
        j = start_idx + (3 if triple else 1)
        while j < n:
            ch = src[j]
            if ch == "\n":
                line += 1
                line_start = j + 1
                j += 1
                continue
            if ch == "\\" and not triple:
                j += 2
                continue
            if ch == "$" and j + 1 < n and src[j + 1] == "{":
                j += 2
                depth = 1
                while j < n and depth > 0:
                    c2 = src[j]
                    if c2 == "\n":
                        line += 1
                        line_start = j + 1
                        j += 1
                    elif c2 == '"':
                        j = scan_string(j, src[j:j + 3] == '"""')
                    elif c2 == "{":
                        depth += 1
                        j += 1
                    elif c2 == "}":
                        depth -= 1
                        j += 1
                    else:
                        j += 1
                continue
            if triple and src[j:j + 3] == '"""':
                return j + 3
            if not triple and ch == '"':
                return j + 1
            j += 1
        return j

    while i < n:
        ch = src[i]
        if ch in " \t\r":
            i += 1
            continue
        if ch == "\n":
            line += 1
            line_start = i + 1
            i += 1
            continue
        if ch == "/" and i + 1 < n and src[i + 1] == "/":
            j = src.find("\n", i)
            i = n if j == -1 else j
            continue
        if ch == "/" and i + 1 < n and src[i + 1] == "*":
            depth = 1
            j = i + 2
            while j < n and depth > 0:
                if src[j] == "\n":
                    line += 1
                    line_start = j + 1
                    j += 1
                elif src[j:j + 2] == "/*":
                    depth += 1
                    j += 2
                elif src[j:j + 2] == "*/":
                    depth -= 1
                    j += 2
                else:
                    j += 1
            i = j
            continue

        tok_line = line
        tok_col = i - line_start + 1
        start = i

        if ch == "r" and i + 1 < n and src[i + 1] in '#"':
            hashes = 0
            j = i + 1
            while j < n and src[j] == "#":
                hashes += 1
                j += 1
            if j < n and src[j] == '"':
                j += 1
                end_seq = '"' + ("#" * hashes)
                k = src.find(end_seq, j)
                end_pos = n if k == -1 else k + len(end_seq)
                chunk = src[start:end_pos]
                if "\n" in chunk:
                    adv_lines(chunk)
                    line_start = src.rfind("\n", start, end_pos) + 1
                tokens.append(Token("STR", chunk, start, end_pos, tok_line, tok_col))
                i = end_pos
                continue
            if hashes == 1 and j < n and (src[j].isalpha() or src[j] == "_"):
                while j < n and (src[j].isalnum() or src[j] == "_"):
                    j += 1
                tokens.append(Token("IDENT", src[start:j], start, j, tok_line, tok_col))
                i = j
                continue

        if ch == "c" and i + 1 < n and src[i + 1] == '"':
            j = i + 2
            while j < n:
                if src[j] == "\\":
                    j += 2
                    continue
                if src[j] == "\n":
                    line += 1
                    line_start = j + 1
                if src[j] == '"':
                    j += 1
                    break
                j += 1
            tokens.append(Token("STR", src[start:j], start, j, tok_line, tok_col))
            i = j
            continue

        if ch == '"':
            triple = src[i:i + 3] == '"""'
            j = scan_string(i, triple)
            tokens.append(Token("STR", src[start:j], start, j, tok_line, tok_col))
            i = j
            continue

        if ch == "'":
            j = i + 1
            while j < n and src[j] != "\n":
                if src[j] == "\\":
                    j += 2
                    continue
                if src[j] == "'":
                    j += 1
                    break
                j += 1
            tokens.append(Token("CHAR", src[start:j], start, j, tok_line, tok_col))
            i = j
            continue

        if ch == "@" and i + 1 < n and (src[i + 1].isalpha() or src[i + 1] == "_"):
            j = i + 2
            while j < n and (src[j].isalnum() or src[j] == "_"):
                j += 1
            tokens.append(Token("ATTR", src[start:j], start, j, tok_line, tok_col))
            i = j
            continue

        if ch.isalpha() or ch == "_":
            j = i + 1
            while j < n and (src[j].isalnum() or src[j] == "_"):
                j += 1
            text = src[start:j]
            kind = "KW" if text in KEYWORDS else "IDENT"
            tokens.append(Token(kind, text, start, j, tok_line, tok_col))
            i = j
            continue

        if ch.isdigit():
            j = i + 1
            if ch == "0" and j < n and src[j] in "xXbBoO":
                j += 1
                while j < n and (src[j].isalnum() or src[j] == "_"):
                    j += 1
            else:
                while j < n and (src[j].isdigit() or src[j] == "_"):
                    j += 1
                if j < n and src[j] == "." and j + 1 < n and src[j + 1].isdigit():
                    j += 1
                    while j < n and (src[j].isdigit() or src[j] == "_"):
                        j += 1
                if j < n and src[j] in "eE":
                    j += 1
                    if j < n and src[j] in "+-":
                        j += 1
                    while j < n and (src[j].isdigit() or src[j] == "_"):
                        j += 1
                if j < n and src[j] in "iuf":
                    k = j + 1
                    while k < n and src[k].isdigit():
                        k += 1
                    if k > j + 1:
                        j = k
            tokens.append(Token("NUM", src[start:j], start, j, tok_line, tok_col))
            i = j
            continue

        matched = False
        for op in MULTI_OPS:
            if src.startswith(op, i):
                tokens.append(Token("OP", op, i, i + len(op), tok_line, tok_col))
                i += len(op)
                matched = True
                break
        if matched:
            continue

        tokens.append(Token("PUNCT", ch, i, i + 1, tok_line, tok_col))
        i += 1

    return tokens


def find_matching(toks: list[Token], idx: int, open_ch: str, close_ch: str) -> int:
    depth = 0
    i = idx
    n = len(toks)
    while i < n:
        t = toks[i].text
        if t == open_ch:
            depth += 1
        elif t == close_ch:
            depth -= 1
            if depth == 0:
                return i
        i += 1
    return n - 1


def skip_generics(toks: list[Token], idx: int) -> int:
    if idx >= len(toks) or toks[idx].text != "<":
        return idx
    depth = 0
    i = idx
    while i < len(toks):
        t = toks[i].text
        if t == "<":
            depth += 1
        elif t == ">":
            depth -= 1
            if depth == 0:
                return i + 1
        elif t == ">>":
            depth -= 2
            if depth <= 0:
                return i + 1
        elif t in ("(", "[", "{"):
            close = { "(": ")", "[": "]", "{": "}" }[t]
            i = find_matching(toks, i, t, close)
        i += 1
    return idx


def parse_type_params(toks: list[Token], idx: int) -> tuple[list[str], int]:
    if idx >= len(toks) or toks[idx].text != "<":
        return [], idx
    end = skip_generics(toks, idx)
    names: list[str] = []
    i = idx + 1
    depth = 0
    expect_name = True
    while i < end - 1:
        t = toks[i]
        if t.text in ("<", "(", "[", "{"):
            depth += 1
        elif t.text in (">", ")", "]", "}"):
            depth -= 1
        elif depth == 0 and t.text == ",":
            expect_name = True
        elif depth == 0 and expect_name and t.kind == "IDENT":
            names.append(t.text)
            expect_name = False
        i += 1
    return names, end


def extract_prim_elem_from_type(toks: list[Token]) -> str | None:
    if not toks:
        return None
    if toks[0].text == "[" and toks[-1].text == "]":
        inner = toks[1:-1]
        if len(inner) == 1 and inner[0].text in PRIMS:
            return inner[0].text
        if len(inner) >= 3 and inner[0].text in PRIMS and inner[1].text == ";":
            return inner[0].text
        return None
    texts = [t.text for t in toks]
    for prefix in (["Vec", "<"], ["std", ".", "Vec", "<"], ["buf", "<"]):
        plen = len(prefix)
        if len(texts) == plen + 2 and texts[:plen] == prefix and texts[-1] == ">":
            if texts[plen] in PRIMS:
                return texts[plen]
    return None


def extract_array_len_from_type(toks: list[Token]) -> list[int]:
    out: list[int] = []
    i = 0
    while i < len(toks):
        if toks[i].text == "[":
            end = find_matching(toks, i, "[", "]")
            # Find top-level ';' inside [...]
            depth = 0
            semi = -1
            for j in range(i + 1, end):
                t = toks[j].text
                if t in ("(", "[", "{", "<"):
                    depth += 1
                elif t in (")", "]", "}", ">"):
                    depth -= 1
                elif depth == 0 and t == ";":
                    semi = j
                    break
            if semi != -1 and semi + 1 < end:
                num_s = toks[semi + 1].text.replace("_", "")
                m = re.match(r"^(\d+)", num_s)
                if m:
                    out.append(int(m.group(1)))
        i += 1
    return out


def infer_prim_from_init(expr_toks: list[Token]) -> str | None:
    if not expr_toks:
        return None
    texts = [t.text for t in expr_toks]
    # std.Vec.filled(n, 0i64) / Vec.filled(n, false) / std.buf.filled(n, 0i64)
    if "filled" in texts and "(" in texts:
        p = texts.index("(")
        end = find_matching(expr_toks, p, "(", ")")
        # Find top-level comma inside filled(n, val)
        depth = 0
        comma = -1
        for j in range(p + 1, end):
            t = expr_toks[j].text
            if t in ("(", "[", "{"):
                depth += 1
            elif t in (")", "]", "}"):
                depth -= 1
            elif depth == 0 and t == ",":
                comma = j
                break
        if comma != -1 and comma + 1 < end:
            val = expr_toks[comma + 1:end]
            p_type = infer_scalar_lit_type(val)
            if p_type:
                return p_type
    # Vec.zeroed_u8 / Vec.with_capacity_u8
    for fn_name in ("zeroed_u8", "with_capacity_u8"):
        if fn_name in texts:
            return "u8"
    # Vec.new<i64>() / Vec.with_capacity<i64>(n)
    for idx, t in enumerate(expr_toks):
        if t.text in ("new", "with_capacity", "filled") and idx + 3 < len(expr_toks):
            if expr_toks[idx + 1].text == "<" and expr_toks[idx + 2].text in PRIMS and expr_toks[idx + 3].text == ">":
                if idx >= 2 and expr_toks[idx - 1].text == "." and expr_toks[idx - 2].text in ("Vec", "buf"):
                    return expr_toks[idx + 2].text
    # Array literal [0i64; 100] or [1i64, 2, 3]
    if expr_toks[0].text == "[" and expr_toks[-1].text == "]" and len(expr_toks) >= 3:
        # First element up to ',' or ';'
        depth = 0
        first_end = len(expr_toks) - 1
        for j in range(1, len(expr_toks) - 1):
            t = expr_toks[j].text
            if t in ("(", "[", "{"):
                depth += 1
            elif t in (")", "]", "}"):
                depth -= 1
            elif depth == 0 and t in (",", ";"):
                first_end = j
                break
        return infer_scalar_lit_type(expr_toks[1:first_end])
    return None


def infer_scalar_lit_type(toks: list[Token]) -> str | None:
    if not toks:
        return None
    i = 0
    if toks[0].text in ("-", "+") and len(toks) >= 2:
        i = 1
    if i == len(toks) - 1:
        t = toks[i]
        if t.text in ("true", "false"):
            return "bool"
        if t.kind == "NUM":
            m = re.search(r"([iuf](?:8|16|32|64))$", t.text)
            if m and m.group(1) in PRIMS:
                return m.group(1)
    return None


@dataclass
class StructDef:
    name: str
    type_params: list[str]
    fields: list[str]
    is_linear: bool
    impl_id: int


@dataclass
class EnumVariant:
    name: str
    kind: str  # "unit", "tuple", "struct"
    fields: list[str]  # field names for struct, or count placeholders for tuple


@dataclass
class EnumDef:
    name: str
    type_params: list[str]
    variants: list[EnumVariant]
    is_linear: bool
    impl_id: int


@dataclass
class ParamInfo:
    name: str
    prim_elem: str | None
    is_linear: bool


@dataclass
class FnDef:
    full_name: str
    short_name: str
    is_main: bool
    is_export: bool
    params: list[ParamInfo]
    has_ret: bool
    needs_lbrace: int | None  # tok index of '{' in existing needs { ... }
    needs_rbrace: int | None
    insert_needs_offset: int
    body_lbrace: int
    body_rbrace: int


def parse_struct_fields(toks: list[Token], lbrace: int, rbrace: int) -> list[str]:
    fields: list[str] = []
    i = lbrace + 1
    while i < rbrace:
        # Skip attributes, pub/priv
        while i < rbrace and (toks[i].kind == "ATTR" or toks[i].text in ("pub", "priv", ",")):
            if toks[i].kind == "ATTR" and i + 1 < rbrace and toks[i + 1].text == "(":
                i = find_matching(toks, i + 1, "(", ")") + 1
            else:
                i += 1
        if i >= rbrace:
            break
        if toks[i].kind == "IDENT" and i + 1 < rbrace and toks[i + 1].text == ":":
            fields.append(toks[i].text)
            i += 2
            # Skip field type and optional default until ',' or newline at depth 0
            depth = 0
            start_line = toks[i].line if i < rbrace else 0
            while i < rbrace:
                t = toks[i]
                if depth == 0 and t.text == ",":
                    i += 1
                    break
                if depth == 0 and t.line > start_line:
                    # Check if this token starts the next field (pub/priv/attr or ident:)
                    if t.text in ("pub", "priv") or t.kind == "ATTR":
                        break
                    if t.kind == "IDENT" and i + 1 < rbrace and toks[i + 1].text == ":":
                        break
                if t.text in ("(", "[", "{", "<"):
                    depth += 1
                elif t.text in (")", "]", "}", ">"):
                    depth = max(0, depth - 1)
                start_line = t.line
                i += 1
        else:
            i += 1
    return fields


def parse_enum_variants(toks: list[Token], lbrace: int, rbrace: int) -> list[EnumVariant]:
    variants: list[EnumVariant] = []
    i = lbrace + 1
    while i < rbrace:
        while i < rbrace and (toks[i].kind == "ATTR" or toks[i].text == ","):
            if toks[i].kind == "ATTR" and i + 1 < rbrace and toks[i + 1].text == "(":
                i = find_matching(toks, i + 1, "(", ")") + 1
            else:
                i += 1
        if i >= rbrace:
            break
        if toks[i].kind == "IDENT":
            vname = toks[i].text
            i += 1
            if i < rbrace and toks[i].text == "(":
                end = find_matching(toks, i, "(", ")")
                # Count comma-separated positional fields
                depth = 0
                count = 0
                has_any = False
                for j in range(i + 1, end):
                    t = toks[j].text
                    if t in ("(", "[", "{", "<"):
                        depth += 1
                    elif t in (")", "]", "}", ">"):
                        depth = max(0, depth - 1)
                    elif depth == 0 and t == ",":
                        count += 1
                    elif depth == 0:
                        has_any = True
                if has_any:
                    count += 1
                variants.append(EnumVariant(vname, "tuple", [f"v{k}" for k in range(count)]))
                i = end + 1
            elif i < rbrace and toks[i].text == "{":
                end = find_matching(toks, i, "{", "}")
                fnames = parse_struct_fields(toks, i, end)
                variants.append(EnumVariant(vname, "struct", fnames))
                i = end + 1
            else:
                variants.append(EnumVariant(vname, "unit", []))
        else:
            i += 1
    return variants


def parse_fn_params(toks: list[Token], lparen: int, rparen: int) -> list[ParamInfo]:
    params: list[ParamInfo] = []
    i = lparen + 1
    while i < rparen:
        while i < rparen and toks[i].text in ("mut", "move", ","):
            i += 1
        if i >= rparen:
            break
        if toks[i].kind == "IDENT" and i + 1 < rparen and toks[i + 1].text == ":":
            pname = toks[i].text
            i += 2
            t_start = i
            depth = 0
            while i < rparen:
                t = toks[i].text
                if depth == 0 and t in (",", "="):
                    break
                if t in ("(", "[", "{", "<"):
                    depth += 1
                elif t in (")", "]", "}", ">"):
                    depth = max(0, depth - 1)
                i += 1
            type_toks = toks[t_start:i]
            prim = extract_prim_elem_from_type(type_toks)
            # Skip default value if '='
            if i < rparen and toks[i].text == "=":
                depth = 0
                while i < rparen:
                    t = toks[i].text
                    if depth == 0 and t == ",":
                        break
                    if t in ("(", "[", "{", "<"):
                        depth += 1
                    elif t in (")", "]", "}", ">"):
                        depth = max(0, depth - 1)
                    i += 1
            params.append(ParamInfo(pname, prim, False))
        else:
            i += 1
    return params


def parse_top_level(toks: list[Token]) -> tuple[list[StructDef], list[EnumDef], list[FnDef], list[tuple[int, int]], set[int]]:
    structs: list[StructDef] = []
    enums: list[EnumDef] = []
    fns: list[FnDef] = []
    pure_blocks: list[tuple[int, int]] = []
    array_lens: set[int] = set()
    impl_counter = 1

    # Also collect any `[T; N]` array sizes across the whole file
    for a in extract_array_len_from_type(toks):
        if a not in BUILTIN_ARRAY_LENS:
            array_lens.add(a)

    i = 0
    n = len(toks)
    while i < n:
        attrs: list[str] = []
        is_linear = False
        while i < n and (toks[i].kind == "ATTR" or toks[i].text in ("pub", "priv", "linear", ";")):
            if toks[i].kind == "ATTR":
                attrs.append(toks[i].text)
                if i + 1 < n and toks[i + 1].text == "(":
                    i = find_matching(toks, i + 1, "(", ")") + 1
                else:
                    i += 1
            elif toks[i].text == "linear":
                is_linear = True
                i += 1
            else:
                i += 1
        if i >= n:
            break

        kw = toks[i].text
        if kw == "namespace":
            lno = toks[i].line
            i += 1
            while i < n and toks[i].line == lno and toks[i].text != ";":
                i += 1
            continue

        if kw == "struct" and i + 1 < n and toks[i + 1].kind == "IDENT":
            sname = toks[i + 1].text
            i += 2
            tparams, i = parse_type_params(toks, i)
            if i < n and toks[i].text == "{":
                end = find_matching(toks, i, "{", "}")
                fields = parse_struct_fields(toks, i, end)
                structs.append(StructDef(sname, tparams, fields, is_linear, impl_counter))
                impl_counter += 1
                i = end + 1
            else:
                structs.append(StructDef(sname, tparams, [], is_linear, impl_counter))
                impl_counter += 1
            continue

        if kw == "enum" and i + 1 < n and toks[i + 1].kind == "IDENT":
            ename = toks[i + 1].text
            i += 2
            tparams, i = parse_type_params(toks, i)
            if i < n and toks[i].text == "{":
                end = find_matching(toks, i, "{", "}")
                variants = parse_enum_variants(toks, i, end)
                enums.append(EnumDef(ename, tparams, variants, is_linear, impl_counter))
                impl_counter += 1
                i = end + 1
            continue

        if kw in ("impl", "trait", "test"):
            j = i + 1
            while j < n and toks[j].text != "{":
                if toks[j].text == "(":
                    j = find_matching(toks, j, "(", ")") + 1
                elif toks[j].text == "<":
                    j = skip_generics(toks, j)
                else:
                    j += 1
            if j < n and toks[j].text == "{":
                end = find_matching(toks, j, "{", "}")
                pure_blocks.append((j, end))
                i = end + 1
            else:
                i = j + 1
            continue

        if kw == "extern" or kw in ("service", "layer", "bundle"):
            j = i + 1
            while j < n and toks[j].text != "{" and toks[j].line == toks[i].line:
                j += 1
            if j < n and toks[j].text == "{":
                i = find_matching(toks, j, "{", "}") + 1
            else:
                i = j
            continue

        if kw in ("const", "type"):
            lno = toks[i].line
            j = i + 1
            depth = 0
            while j < n:
                t = toks[j]
                if depth == 0 and t.text == ";":
                    j += 1
                    break
                if depth == 0 and t.line > lno and t.text not in CONTINUATION_OPS:
                    break
                if t.text in ("(", "[", "{"):
                    depth += 1
                elif t.text in (")", "]", "}"):
                    depth = max(0, depth - 1)
                lno = t.line
                j += 1
            i = j
            continue

        if kw == "fn" and i + 1 < n and toks[i + 1].kind == "IDENT":
            # Parse fn name (possibly Type.method)
            name_parts = [toks[i + 1].text]
            j = i + 2
            while j + 1 < n and toks[j].text == "." and toks[j + 1].kind == "IDENT":
                name_parts.append(toks[j + 1].text)
                j += 2
            full_name = ".".join(name_parts)
            short_name = name_parts[-1]
            # Optional generics <...>
            if j < n and toks[j].text == "<":
                j = skip_generics(toks, j)
            if j >= n or toks[j].text != "(":
                i = j
                continue
            rparen = find_matching(toks, j, "(", ")")
            params = parse_fn_params(toks, j, rparen)
            k = rparen + 1
            has_ret = False
            insert_needs_offset = toks[rparen].end
            needs_lbrace: int | None = None
            needs_rbrace: int | None = None
            is_bodyless = False

            # Optional return type `-> Type`
            if k < n and toks[k].text == "->":
                has_ret = True
                k += 1
                depth = 0
                while k < n:
                    t = toks[k].text
                    if depth == 0 and t in ("{", "needs", "fails", "requires", "ensures", "="):
                        break
                    if t in ("(", "[", "<"):
                        depth += 1
                    elif t in (")", "]", ">"):
                        depth = max(0, depth - 1)
                    insert_needs_offset = toks[k].end
                    k += 1

            # Optional clauses: needs { ... }, fails { ... }, requires ..., ensures ...
            while k < n and toks[k].text != "{":
                t = toks[k].text
                if t == "=":
                    is_bodyless = True
                    break
                if t == "needs" and k + 1 < n and toks[k + 1].text == "{":
                    needs_lbrace = k + 1
                    needs_rbrace = find_matching(toks, k + 1, "{", "}")
                    k = needs_rbrace + 1
                    continue
                if t == "fails" and k + 1 < n and toks[k + 1].text == "{":
                    k = find_matching(toks, k + 1, "{", "}") + 1
                    continue
                if t == "ensures" and k + 1 < n and toks[k + 1].text == "{":
                    k = find_matching(toks, k + 1, "{", "}") + 1
                    continue
                if t in ("(", "["):
                    close = ")" if t == "(" else "]"
                    k = find_matching(toks, k, t, close) + 1
                    continue
                k += 1

            if is_bodyless or k >= n or toks[k].text != "{":
                lno = toks[k].line if k < n else 0
                while k < n and toks[k].line == lno:
                    k += 1
                i = k
                continue

            body_rbrace = find_matching(toks, k, "{", "}")
            fns.append(FnDef(
                full_name=full_name,
                short_name=short_name,
                is_main=(full_name == "main"),
                is_export=("@export" in attrs),
                params=params,
                has_ret=has_ret,
                needs_lbrace=needs_lbrace,
                needs_rbrace=needs_rbrace,
                insert_needs_offset=insert_needs_offset,
                body_lbrace=k,
                body_rbrace=body_rbrace,
            ))
            i = body_rbrace + 1
            continue

        if toks[i].text == "{":
            i = find_matching(toks, i, "{", "}") + 1
        else:
            i += 1

    return structs, enums, fns, pure_blocks, array_lens


def is_closure_brace(toks: list[Token], lbrace: int, rbrace: int) -> bool:
    """Detect inline closures `{ a, b => ... }` or `{ => ... }`.
    Caller must exclude `match { ... }` and `catch { ... }` blocks first."""
    depth = 0
    for i in range(lbrace + 1, rbrace):
        t = toks[i].text
        if t in ("(", "[", "{"):
            depth += 1
        elif t in (")", "]", "}"):
            depth = max(0, depth - 1)
        elif depth == 0:
            if t == "=>":
                return True
            if t in (";", "let", "for", "while", "loop", "if", "return", "break", "continue", "match"):
                return False
            # If we hit a newline after something that isn't closure param syntax, stop early
            if toks[i].line > toks[lbrace].line and i > lbrace + 1 and toks[i - 1].text != ",":
                return False
    return False


def collect_called_names(toks: list[Token], lo: int, hi: int) -> set[str]:
    called: set[str] = set()
    for i in range(lo, hi):
        if toks[i].kind == "IDENT":
            # Direct call foo(...) or method call x.foo(...)
            if i + 1 < hi and toks[i + 1].text == "(":
                called.add(toks[i].text)
            elif i + 1 < hi and toks[i + 1].text == "<":
                after = skip_generics(toks, i + 1)
                if after < hi and toks[after].text == "(":
                    called.add(toks[i].text)
    return called


def find_closure_spans(toks: list[Token], lo: int, hi: int) -> list[tuple[int, int]]:
    spans: list[tuple[int, int]] = []
    i = lo
    while i < hi:
        t = toks[i].text
        if t in ("match", "catch"):
            # Skip up to block '{', then recurse inside arm bodies (not treating match/catch itself as closure)
            j = i + 1
            while j < hi and toks[j].text != "{":
                if toks[j].text in ("(", "["):
                    close = ")" if toks[j].text == "(" else "]"
                    j = find_matching(toks, j, toks[j].text, close) + 1
                else:
                    j += 1
            if j < hi and toks[j].text == "{":
                end = find_matching(toks, j, "{", "}")
                # Scan inside match/catch for nested closures (arms after '=>')
                k = j + 1
                while k < end:
                    if toks[k].text == "=>":
                        k += 1
                        if k < end and toks[k].text == "{":
                            arm_end = find_matching(toks, k, "{", "}")
                            spans.extend(find_closure_spans(toks, k + 1, arm_end))
                            k = arm_end + 1
                            continue
                    k += 1
                i = end + 1
                continue
        if t == "{":
            end = find_matching(toks, i, "{", "}")
            if is_closure_brace(toks, i, end):
                spans.append((i, end))
                i = end + 1
                continue
        i += 1
    return spans


def find_pure_fns(toks: list[Token], fns: list[FnDef], pure_blocks: list[tuple[int, int]]) -> set[str]:
    by_short: dict[str, list[FnDef]] = {}
    for f in fns:
        if not f.is_main:
            by_short.setdefault(f.short_name, []).append(f)

    pure_full: set[str] = set()
    for f in fns:
        if f.is_export:
            pure_full.add(f.full_name)

    def mark_called_in(lo: int, hi: int):
        for cname in collect_called_names(toks, lo, hi):
            for f in by_short.get(cname, []):
                pure_full.add(f.full_name)

    for lo, hi in pure_blocks:
        mark_called_in(lo, hi)

    for f in fns:
        for clo, chi in find_closure_spans(toks, f.body_lbrace + 1, f.body_rbrace):
            mark_called_in(clo, chi)

    # Transitive closure: any function called by a pure function must stay pure.
    changed = True
    while changed:
        changed = False
        for f in fns:
            if f.full_name in pure_full:
                for cname in collect_called_names(toks, f.body_lbrace + 1, f.body_rbrace):
                    for callee in by_short.get(cname, []):
                        if callee.full_name not in pure_full:
                            pure_full.add(callee.full_name)
                            changed = True
    return pure_full


def extract_pattern_vars(toks: list[Token]) -> list[str]:
    """Extract variable names bound by a Blood pattern (x, (a, b), .Some(v), Pt { x, y })."""
    out: list[str] = []
    i = 0
    n = len(toks)
    while i < n:
        t = toks[i]
        if t.text in ("mut", "move", "(", ")", "{", "}", ",", "..", "|"):
            i += 1
            continue
        if t.text == ".":
            # Enum variant `.Some` -> skip variant name
            i += 2
            continue
        if t.kind == "IDENT":
            # Check if this is Type.Variant or Struct { ... } or field: pat
            if i + 1 < n and toks[i + 1].text == ".":
                i += 2
                continue
            if i + 1 < n and toks[i + 1].text in ("{", "("):
                # Variant or struct constructor name (typically capitalized)
                if t.text[0].isupper():
                    i += 1
                    continue
            if i + 1 < n and toks[i + 1].text == ":":
                # Could be `x: Type` in `let x: i64` or `field: pat` in struct pattern.
                # If inside `{ ... }` pattern, skip field name; handled by caller splitting at ':' for let.
                i += 2
                continue
            if t.text != "_" and not t.text.startswith("__"):
                out.append(t.text)
        i += 1
    return out


def split_block_statements(toks: list[Token], lbrace: int, rbrace: int) -> list[tuple[int, int]]:
    """Split `{ ... }` into top-level statement token spans `[start, end)`."""
    stmts: list[tuple[int, int]] = []
    i = lbrace + 1
    while i < rbrace:
        while i < rbrace and toks[i].text == ";":
            i += 1
        if i >= rbrace:
            break
        start = i
        depth = 0
        while i < rbrace:
            t = toks[i]
            if depth == 0 and t.text == ";":
                break
            if depth == 0 and i > start and t.line > toks[i - 1].line:
                prev = toks[i - 1].text
                # Check if line break terminates the statement
                if prev not in CONTINUATION_OPS and prev not in (",", ":", "(", "[", "{"):
                    if t.text not in CONTINUATION_OPS and t.text not in (")", "]", "}"):
                        break
            if t.text in ("(", "[", "{"):
                depth += 1
            elif t.text in (")", "]", "}"):
                depth = max(0, depth - 1)
            i += 1
        if i > start:
            stmts.append((start, i))
        if i < rbrace and toks[i].text == ";":
            i += 1
    return stmts


def is_value_tail_stmt(toks: list[Token], lo: int, hi: int) -> bool:
    """True if statement `[lo, hi)` can be the value-producing tail expression of a block."""
    if lo >= hi:
        return False
    first = toks[lo].text
    if first in ("let", "defer", "errdefer", "while", "for", "return", "break", "continue", "fail", "const"):
        return False
    # Check for top-level assignment `lhs = rhs` / `lhs += rhs`
    depth = 0
    for i in range(lo, hi):
        t = toks[i].text
        if t in ("(", "[", "{"):
            depth += 1
        elif t in (")", "]", "}"):
            depth = max(0, depth - 1)
        elif depth == 0 and t in ("=", "+=", "-=", "*=", "/=", "%=", "&=", "|=", "^=", "<<=", ">>="):
            return False
    return True


@dataclass
class VarBinding:
    name: str
    reg_id: int
    prim_elem: str | None


@dataclass
class Edit:
    start: int
    end: int
    text: str
    kind: str  # "code", "probe", "touch", "impl"
    eid: int = 0
    reg_id: int = 0


class BloodInstrumenter:
    def __init__(
        self,
        src: str,
        toks: list[Token],
        structs: list[StructDef],
        enums: list[EnumDef],
        fns: list[FnDef],
        pure_fns: set[str],
        extra_array_lens: set[int],
        dropped_probes: set[int],
        dropped_regs: set[int],
        generic_probes: set[int],
        dropped_touches: set[int],
        generic_touches: set[int],
        dropped_impls: set[int],
    ):
        self.src = src
        self.toks = toks
        self.structs = structs
        self.enums = enums
        self.fns = fns
        self.pure_fns = pure_fns
        self.extra_array_lens = extra_array_lens
        self.dropped_probes = dropped_probes
        self.dropped_regs = dropped_regs
        self.generic_probes = generic_probes
        self.dropped_touches = dropped_touches
        self.generic_touches = generic_touches
        self.dropped_impls = dropped_impls

        self.edits: list[Edit] = []
        self.next_probe_id = 1
        self.next_touch_id = 1
        self.next_reg_id = 1
        self.fn_param_prims: dict[str, list[str | None]] = {}
        for f in fns:
            self.fn_param_prims[f.short_name] = [p.prim_elem for p in f.params]
            self.fn_param_prims[f.full_name] = [p.prim_elem for p in f.params]

    def alloc_reg(self) -> int:
        r = self.next_reg_id
        self.next_reg_id += 1
        return r

    def visible_vars(self, scopes: list[list[VarBinding]]) -> list[VarBinding]:
        seen: dict[str, VarBinding] = {}
        order: list[str] = []
        for sc in scopes:
            for vb in sc:
                if vb.name not in seen:
                    order.append(vb.name)
                seen[vb.name] = vb
        return [seen[name] for name in order]

    def lookup_var(self, scopes: list[list[VarBinding]], name: str) -> VarBinding | None:
        for sc in reversed(scopes):
            for vb in reversed(sc):
                if vb.name == name:
                    return vb
        return None

    def infer_call_prim_hints(self, lo: int, hi: int) -> dict[str, str]:
        """Infer `var -> prim` from calls like `update(mut seg, ...)` inside a function."""
        hints: dict[str, str] = {}
        i = lo
        while i < hi:
            if self.toks[i].kind == "IDENT" and i + 1 < hi and self.toks[i + 1].text == "(":
                cname = self.toks[i].text
                param_prims = self.fn_param_prims.get(cname)
                if param_prims:
                    rp = find_matching(self.toks, i + 1, "(", ")")
                    # Split top-level args
                    arg_idx = 0
                    j = i + 2
                    while j < rp and arg_idx < len(param_prims):
                        astart = j
                        depth = 0
                        while j < rp:
                            t = self.toks[j].text
                            if depth == 0 and t == ",":
                                break
                            if t in ("(", "[", "{"):
                                depth += 1
                            elif t in (")", "]", "}"):
                                depth = max(0, depth - 1)
                            j += 1
                        arg_toks = [t for t in self.toks[astart:j] if t.text not in ("mut", "move")]
                        if len(arg_toks) == 1 and arg_toks[0].kind == "IDENT" and param_prims[arg_idx]:
                            hints.setdefault(arg_toks[0].text, param_prims[arg_idx])
                        arg_idx += 1
                        j += 1
            i += 1
        return hints

    def emit_probe(self, offset: int, line_1based: int, scopes: list[list[VarBinding]]):
        vis = self.visible_vars(scopes)
        self.edits.append(Edit(offset, offset, f"__rp_Rp.step_begin({line_1based}); ", "code"))
        for vb in vis:
            pid = self.next_probe_id
            self.next_probe_id += 1
            if pid in self.dropped_probes or vb.reg_id in self.dropped_regs:
                continue
            if vb.prim_elem and pid not in self.generic_probes:
                call = f'__rp_record_{vb.prim_elem}("{vb.name}", {vb.name}); '
            else:
                call = f'__rp_record("{vb.name}", {vb.reg_id}, {vb.name}); '
            self.edits.append(Edit(offset, offset, call, "probe", pid, vb.reg_id))
        self.edits.append(Edit(offset, offset, "__rp_Rp.step_end(); ", "code"))

    def rewrite_subscripts(self, lo: int, hi: int, scopes: list[list[VarBinding]]):
        """Rewrite scalar subscripts `a[idx]` to `a[__rp_touch_*(...)]` inside `[lo, hi)`,
        skipping pure closures, range slices, and defer blocks."""
        i = lo
        while i < hi:
            t = self.toks[i]
            if t.text in ("defer", "errdefer"):
                # Skip defer statement/block
                if i + 1 < hi and self.toks[i + 1].text == "{":
                    i = find_matching(self.toks, i + 1, "{", "}") + 1
                    continue
                lno = t.line
                while i < hi and self.toks[i].line == lno and self.toks[i].text != ";":
                    i += 1
                continue
            if t.text == "{":
                end = find_matching(self.toks, i, "{", "}")
                # Check if closure (not match/catch)
                prev_kw = self.toks[i - 1].text if i > lo else ""
                if prev_kw != "catch" and is_closure_brace(self.toks, i, end):
                    i = end + 1
                    continue
            if t.text == "[" and i > lo:
                prev = self.toks[i - 1]
                is_sub = (
                    (prev.kind == "IDENT" and prev.text not in KEYWORDS)
                    or prev.text in (")", "]")
                )
                if is_sub:
                    end = find_matching(self.toks, i, "[", "]")
                    if end < hi and end > i + 1:
                        # Check for top-level range `..` / `..=` or `,` or `;`
                        depth = 0
                        is_range = False
                        for j in range(i + 1, end):
                            jt = self.toks[j].text
                            if jt in ("(", "[", "{"):
                                depth += 1
                            elif jt in (")", "]", "}"):
                                depth = max(0, depth - 1)
                            elif depth == 0 and jt in ("..", "..=", ";", ","):
                                is_range = True
                                break
                        if not is_range:
                            # Simple identifier base (not preceded by '.' unless field, handle bare ident)
                            is_bare_var = (
                                prev.kind == "IDENT"
                                and (i - 2 < lo or self.toks[i - 2].text != ".")
                            )
                            if is_bare_var:
                                vb = self.lookup_var(scopes, prev.text)
                                if vb is not None:
                                    tid = self.next_touch_id
                                    self.next_touch_id += 1
                                    if tid not in self.dropped_touches:
                                        if vb.prim_elem and tid not in self.generic_touches:
                                            prefix = f"__rp_touch_{vb.prim_elem}({vb.name}, "
                                        else:
                                            prefix = f"__rp_touch({vb.reg_id}, "
                                        idx_start = self.toks[i + 1].start
                                        idx_end = self.toks[end - 1].end
                                        self.edits.append(Edit(idx_start, idx_start, prefix, "touch", tid))
                                        self.edits.append(Edit(idx_end, idx_end, ")", "touch", tid))
            i += 1

    def instrument_block(
        self,
        lbrace: int,
        rbrace: int,
        scopes: list[list[VarBinding]],
        call_hints: dict[str, str],
        is_void_tail: bool = False,
        probe_empty_line: int | None = None,
    ):
        stmts = split_block_statements(self.toks, lbrace, rbrace)
        if not stmts:
            if probe_empty_line is not None:
                self.emit_probe(self.toks[rbrace].start, probe_empty_line, scopes)
            return

        local_scope: list[VarBinding] = []
        scopes.append(local_scope)

        for s_idx, (slo, shi) in enumerate(stmts):
            first = self.toks[slo]
            is_last = (s_idx == len(stmts) - 1)
            # Never insert a probe before `defer` or `errdefer` or `const`
            if first.text in ("defer", "errdefer"):
                continue

            self.emit_probe(first.start, first.line, scopes)

            if first.text == "let":
                self._handle_let(slo, shi, scopes, local_scope, call_hints)
            elif first.text == "if":
                self._handle_if(slo, shi, scopes, call_hints)
            elif first.text == "while":
                self._handle_while(slo, shi, scopes, call_hints)
            elif first.text == "for":
                self._handle_for(slo, shi, scopes, call_hints)
            elif first.text == "loop":
                self._handle_loop(slo, shi, scopes, call_hints)
            elif first.text == "match":
                self._handle_match(slo, shi, scopes, call_hints)
            elif first.text == "try":
                self._handle_try(slo, shi, scopes, call_hints)
            elif first.text == "provide":
                self._handle_provide(slo, shi, scopes, call_hints)
            else:
                self._rewrite_expr_blocks_and_subscripts(slo, shi, scopes, call_hints)

            # In void functions, capture mutations of the final non-jump statement before returning
            if is_last and is_void_tail and not is_value_tail_stmt(self.toks, slo, shi):
                if first.text not in ("return", "break", "continue", "fail", "defer", "errdefer"):
                    end_off = self.toks[shi - 1].end
                    if shi < rbrace and self.toks[shi].text == ";":
                        end_off = self.toks[shi].end
                    self.edits.append(Edit(end_off, end_off, "; ", "code"))
                    self.emit_probe(end_off, self.toks[shi - 1].line, scopes)

        scopes.pop()

    def _handle_let(
        self,
        slo: int,
        shi: int,
        scopes: list[list[VarBinding]],
        local_scope: list[VarBinding],
        call_hints: dict[str, str],
    ):
        # Find top-level '='
        depth = 0
        eq_idx = -1
        colon_idx = -1
        for i in range(slo + 1, shi):
            t = self.toks[i].text
            if t in ("(", "[", "{"):
                depth += 1
            elif t in (")", "]", "}"):
                depth = max(0, depth - 1)
            elif depth == 0:
                if t == ":" and colon_idx == -1 and eq_idx == -1:
                    colon_idx = i
                elif t == "=" and eq_idx == -1:
                    eq_idx = i
                    break

        if eq_idx == -1:
            return

        pat_end = colon_idx if colon_idx != -1 else eq_idx
        pat_toks = self.toks[slo + 1:pat_end]
        type_toks = self.toks[colon_idx + 1:eq_idx] if colon_idx != -1 else []

        # Check for `let .Some(v) = expr else { ... }`
        depth = 0
        else_idx = -1
        for i in range(eq_idx + 1, shi):
            t = self.toks[i].text
            if t in ("(", "[", "{"):
                depth += 1
            elif t in (")", "]", "}"):
                depth = max(0, depth - 1)
            elif depth == 0 and t == "else":
                else_idx = i
                break

        rhs_end = else_idx if else_idx != -1 else shi
        rhs_toks = self.toks[eq_idx + 1:rhs_end]

        # Rewrite subscripts & nested blocks in RHS (before new var is in scope)
        self._rewrite_expr_blocks_and_subscripts(eq_idx + 1, rhs_end, scopes, call_hints)

        # Instrument `else { ... }` block (before new var is in scope)
        if else_idx != -1 and else_idx + 1 < shi and self.toks[else_idx + 1].text == "{":
            eb_end = find_matching(self.toks, else_idx + 1, "{", "}")
            self.instrument_block(else_idx + 1, eb_end, scopes, call_hints)

        # Bind pattern variables into local_scope
        var_names = extract_pattern_vars(pat_toks)
        prim_elem = extract_prim_elem_from_type(type_toks) if type_toks else None
        if prim_elem is None and len(var_names) == 1:
            prim_elem = infer_prim_from_init(rhs_toks)
        if prim_elem is None and len(var_names) == 1 and var_names[0] in call_hints:
            prim_elem = call_hints[var_names[0]]

        for vname in var_names:
            pe = prim_elem if len(var_names) == 1 else None
            local_scope.append(VarBinding(vname, self.alloc_reg(), pe))

    def _extract_is_bindings(self, lo: int, hi: int) -> list[str]:
        """Extract bindings from `if x is .Some(v)` condition tokens."""
        out: list[str] = []
        i = lo
        depth = 0
        while i < hi:
            t = self.toks[i].text
            if t in ("(", "[", "{"):
                depth += 1
            elif t in (")", "]", "}"):
                depth = max(0, depth - 1)
            elif depth == 0 and t == "is":
                pstart = i + 1
                j = pstart
                pdepth = 0
                while j < hi:
                    jt = self.toks[j].text
                    if jt in ("(", "[", "{"):
                        pdepth += 1
                    elif jt in (")", "]", "}"):
                        pdepth = max(0, pdepth - 1)
                    elif pdepth == 0 and jt in ("&&", "||"):
                        break
                    j += 1
                out.extend(extract_pattern_vars(self.toks[pstart:j]))
                i = j
                continue
            i += 1
        return out

    def _handle_if(self, slo: int, shi: int, scopes: list[list[VarBinding]], call_hints: dict[str, str]):
        i = slo
        while i < shi:
            if self.toks[i].text == "if":
                cond_start = i + 1
                j = cond_start
                depth = 0
                while j < shi:
                    t = self.toks[j].text
                    if depth == 0 and t == "{":
                        break
                    if t in ("(", "["):
                        depth += 1
                    elif t in (")", "]"):
                        depth = max(0, depth - 1)
                    j += 1
                self.rewrite_subscripts(cond_start, j, scopes)
                if j < shi and self.toks[j].text == "{":
                    bend = find_matching(self.toks, j, "{", "}")
                    is_vars = self._extract_is_bindings(cond_start, j)
                    if is_vars:
                        scopes.append([VarBinding(v, self.alloc_reg(), None) for v in is_vars])
                    self.instrument_block(j, bend, scopes, call_hints)
                    if is_vars:
                        scopes.pop()
                    i = bend + 1
                    continue
            elif self.toks[i].text == "else":
                if i + 1 < shi and self.toks[i + 1].text == "if":
                    i += 1
                    continue
                if i + 1 < shi and self.toks[i + 1].text == "{":
                    bend = find_matching(self.toks, i + 1, "{", "}")
                    self.instrument_block(i + 1, bend, scopes, call_hints)
                    i = bend + 1
                    continue
            i += 1

    def _handle_while(self, slo: int, shi: int, scopes: list[list[VarBinding]], call_hints: dict[str, str]):
        cond_start = slo + 1
        j = cond_start
        depth = 0
        while j < shi:
            t = self.toks[j].text
            if depth == 0 and t == "{":
                break
            if t in ("(", "["):
                depth += 1
            elif t in (")", "]"):
                depth = max(0, depth - 1)
            j += 1
        self.rewrite_subscripts(cond_start, j, scopes)
        if j < shi and self.toks[j].text == "{":
            bend = find_matching(self.toks, j, "{", "}")
            is_vars = self._extract_is_bindings(cond_start, j)
            if is_vars:
                scopes.append([VarBinding(v, self.alloc_reg(), None) for v in is_vars])
            self.instrument_block(j, bend, scopes, call_hints, probe_empty_line=self.toks[slo].line)
            if is_vars:
                scopes.pop()

    def _handle_for(self, slo: int, shi: int, scopes: list[list[VarBinding]], call_hints: dict[str, str]):
        # `for pat in iter { body } [else { ... }]`
        in_idx = -1
        depth = 0
        for i in range(slo + 1, shi):
            t = self.toks[i].text
            if t in ("(", "[", "{"):
                depth += 1
            elif t in (")", "]", "}"):
                depth = max(0, depth - 1)
            elif depth == 0 and t == "in":
                in_idx = i
                break
        if in_idx == -1:
            return
        # Handle optional type annotation in `for i: u64 in 0..n`
        pat_toks = self.toks[slo + 1:in_idx]
        for pi, pt in enumerate(pat_toks):
            if pt.text == ":":
                pat_toks = pat_toks[:pi]
                break
        loop_vars = extract_pattern_vars(pat_toks)

        j = in_idx + 1
        depth = 0
        while j < shi:
            t = self.toks[j].text
            if depth == 0 and t == "{":
                break
            if t in ("(", "["):
                depth += 1
            elif t in (")", "]"):
                depth = max(0, depth - 1)
            j += 1
        self.rewrite_subscripts(in_idx + 1, j, scopes)
        if j < shi and self.toks[j].text == "{":
            bend = find_matching(self.toks, j, "{", "}")
            scopes.append([VarBinding(v, self.alloc_reg(), None) for v in loop_vars])
            self.instrument_block(j, bend, scopes, call_hints, probe_empty_line=self.toks[slo].line)
            scopes.pop()
            # Optional `else { ... }`
            k = bend + 1
            if k < shi and self.toks[k].text == "else" and k + 1 < shi and self.toks[k + 1].text == "{":
                eend = find_matching(self.toks, k + 1, "{", "}")
                self.instrument_block(k + 1, eend, scopes, call_hints)

    def _handle_loop(self, slo: int, shi: int, scopes: list[list[VarBinding]], call_hints: dict[str, str]):
        # `loop (i: u64 = 0, acc: u64 = 0) { ... }` or `loop { ... }`
        j = slo + 1
        loop_bindings: list[VarBinding] = []
        if j < shi and self.toks[j].text == "(":
            rp = find_matching(self.toks, j, "(", ")")
            # Parse state vars inside `(...)`
            k = j + 1
            while k < rp:
                if self.toks[k].kind == "IDENT":
                    vname = self.toks[k].text
                    k += 1
                    type_toks: list[Token] = []
                    if k < rp and self.toks[k].text == ":":
                        k += 1
                        ts = k
                        d = 0
                        while k < rp:
                            if d == 0 and self.toks[k].text in ("=", ","):
                                break
                            if self.toks[k].text in ("(", "[", "{", "<"):
                                d += 1
                            elif self.toks[k].text in (")", "]", "}", ">"):
                                d = max(0, d - 1)
                            k += 1
                        type_toks = self.toks[ts:k]
                    if k < rp and self.toks[k].text == "=":
                        k += 1
                        vs = k
                        d = 0
                        while k < rp:
                            if d == 0 and self.toks[k].text == ",":
                                break
                            if self.toks[k].text in ("(", "[", "{"):
                                d += 1
                            elif self.toks[k].text in (")", "]", "}"):
                                d = max(0, d - 1)
                            k += 1
                        self.rewrite_subscripts(vs, k, scopes)
                    if vname != "_" and not vname.startswith("__"):
                        loop_bindings.append(VarBinding(vname, self.alloc_reg(), extract_prim_elem_from_type(type_toks)))
                k += 1
            j = rp + 1
        if j < shi and self.toks[j].text == "{":
            bend = find_matching(self.toks, j, "{", "}")
            if loop_bindings:
                scopes.append(loop_bindings)
            self.instrument_block(j, bend, scopes, call_hints, probe_empty_line=self.toks[slo].line)
            if loop_bindings:
                scopes.pop()

    def _handle_match_arms(self, lbrace: int, rbrace: int, scopes: list[list[VarBinding]], call_hints: dict[str, str]):
        i = lbrace + 1
        while i < rbrace:
            pat_start = i
            depth = 0
            arrow = -1
            guard_if = -1
            while i < rbrace:
                t = self.toks[i].text
                if t in ("(", "[", "{"):
                    depth += 1
                elif t in (")", "]", "}"):
                    depth = max(0, depth - 1)
                elif depth == 0:
                    if t == "if" and guard_if == -1:
                        guard_if = i
                    elif t == "=>":
                        arrow = i
                        break
                i += 1
            if arrow == -1:
                break
            pat_end = guard_if if guard_if != -1 else arrow
            pvars = extract_pattern_vars(self.toks[pat_start:pat_end])
            body_start = arrow + 1
            if body_start < rbrace and self.toks[body_start].text == "{":
                bend = find_matching(self.toks, body_start, "{", "}")
                if pvars:
                    scopes.append([VarBinding(v, self.alloc_reg(), None) for v in pvars])
                self.instrument_block(body_start, bend, scopes, call_hints)
                if pvars:
                    scopes.pop()
                i = bend + 1
                if i < rbrace and self.toks[i].text == ",":
                    i += 1
            else:
                # Bare expression arm until top-level ','
                j = body_start
                d = 0
                while j < rbrace:
                    jt = self.toks[j].text
                    if jt in ("(", "[", "{"):
                        d += 1
                    elif jt in (")", "]", "}"):
                        d = max(0, d - 1)
                    elif d == 0 and jt == ",":
                        break
                    j += 1
                if pvars:
                    scopes.append([VarBinding(v, self.alloc_reg(), None) for v in pvars])
                self.rewrite_subscripts(body_start, j, scopes)
                if pvars:
                    scopes.pop()
                i = j + 1

    def _handle_match(self, slo: int, shi: int, scopes: list[list[VarBinding]], call_hints: dict[str, str]):
        j = slo + 1
        depth = 0
        while j < shi:
            t = self.toks[j].text
            if depth == 0 and t == "{":
                break
            if t in ("(", "["):
                depth += 1
            elif t in (")", "]"):
                depth = max(0, depth - 1)
            j += 1
        self.rewrite_subscripts(slo + 1, j, scopes)
        if j < shi and self.toks[j].text == "{":
            bend = find_matching(self.toks, j, "{", "}")
            self._handle_match_arms(j, bend, scopes, call_hints)

    def _handle_try(self, slo: int, shi: int, scopes: list[list[VarBinding]], call_hints: dict[str, str]):
        j = slo + 1
        if j < shi and self.toks[j].text == "{":
            tb_end = find_matching(self.toks, j, "{", "}")
            self.instrument_block(j, tb_end, scopes, call_hints)
            k = tb_end + 1
            if k < shi and self.toks[k].text == "catch" and k + 1 < shi and self.toks[k + 1].text == "{":
                cb_end = find_matching(self.toks, k + 1, "{", "}")
                self._handle_match_arms(k + 1, cb_end, scopes, call_hints)
        else:
            self.rewrite_subscripts(slo + 1, shi, scopes)

    def _handle_provide(self, slo: int, shi: int, scopes: list[list[VarBinding]], call_hints: dict[str, str]):
        # `provide { ... } { body }`
        j = slo + 1
        if j < shi and self.toks[j].text == "{":
            p_end = find_matching(self.toks, j, "{", "}")
            b = p_end + 1
            if b < shi and self.toks[b].text == "{":
                b_end = find_matching(self.toks, b, "{", "}")
                self.instrument_block(b, b_end, scopes, call_hints)

    def _rewrite_expr_blocks_and_subscripts(
        self,
        lo: int,
        hi: int,
        scopes: list[list[VarBinding]],
        call_hints: dict[str, str],
    ):
        """Handle expression-position `if`/`match`/`try`/`provide`/`loop` blocks and subscripts."""
        if lo >= hi:
            return
        first = self.toks[lo].text
        if first == "if":
            self._handle_if(lo, hi, scopes, call_hints)
            return
        if first == "match":
            self._handle_match(lo, hi, scopes, call_hints)
            return
        if first == "try":
            self._handle_try(lo, hi, scopes, call_hints)
            return
        if first == "provide":
            self._handle_provide(lo, hi, scopes, call_hints)
            return
        if first == "loop":
            self._handle_loop(lo, hi, scopes, call_hints)
            return
        self.rewrite_subscripts(lo, hi, scopes)

    def instrument_fn(self, fn: FnDef):
        if fn.full_name in self.pure_fns:
            return

        if not fn.is_main:
            if fn.needs_lbrace is not None and fn.needs_rbrace is not None:
                has_items = fn.needs_rbrace > fn.needs_lbrace + 1
                ins = ", __rp_Rp " if has_items else " __rp_Rp "
                self.edits.append(Edit(self.toks[fn.needs_rbrace].start, self.toks[fn.needs_rbrace].start, ins, "code"))
            else:
                self.edits.append(Edit(fn.insert_needs_offset, fn.insert_needs_offset, " needs { __rp_Rp }", "code"))

        # Compute insertion point right before the first token inside `{ ... }` (avoids comments after `{`)
        if fn.body_lbrace + 1 < fn.body_rbrace:
            entry_off = self.toks[fn.body_lbrace + 1].start
        else:
            entry_off = self.toks[fn.body_rbrace].start
        exit_off = self.toks[fn.body_rbrace].start

        if fn.is_main:
            self.edits.append(Edit(
                entry_off, entry_off,
                'provide { __rp_Rp } { __rp_Rp.frame_enter(std.bytes.of_str("main")); defer { __rp_Rp.finish_ok() }; ',
                "code",
            ))
            self.edits.append(Edit(exit_off, exit_off, " }", "code"))
        else:
            self.edits.append(Edit(
                entry_off, entry_off,
                f'__rp_Rp.frame_enter(std.bytes.of_str("{fn.full_name}")); defer {{ __rp_Rp.frame_leave() }}; ',
                "code",
            ))

        call_hints = self.infer_call_prim_hints(fn.body_lbrace + 1, fn.body_rbrace)
        root_scope: list[VarBinding] = []
        for p in fn.params:
            if p.name != "_" and not p.name.startswith("__") and not p.is_linear:
                root_scope.append(VarBinding(p.name, self.alloc_reg(), p.prim_elem))

        self.instrument_block(
            fn.body_lbrace,
            fn.body_rbrace,
            [root_scope],
            call_hints,
            is_void_tail=(not fn.has_ret and not fn.is_main),
        )

    def generate_impls(self) -> list[tuple[int, str]]:
        blocks: list[tuple[int, str]] = []

        for s in self.structs:
            if s.is_linear or s.impl_id in self.dropped_impls:
                continue
            gen_hdr = ""
            targs = ""
            if s.type_params:
                gen_hdr = "<" + ", ".join(f"{tp}: __rp_Trace" for tp in s.type_params) + ">"
                targs = "<" + ", ".join(s.type_params) + ">"
            tname = f"{s.name}{targs}"
            nf = len(s.fields)
            lines = [
                f"impl{gen_hdr} __rp_Trace for {tname} {{",
                f'    fn rp_kind(x: {tname}) -> str {{ "rec" }}',
                f"    fn rp_count(x: {tname}, depth: u64) -> u64 {{",
                "        if depth > __RP_MAX_DEPTH { return 1 }",
            ]
            if nf == 0:
                lines.append("        1")
            else:
                lines.append("        let tot: u64 = 0")
                for fname in s.fields:
                    lines.append(f"        if tot < __RP_MAX_ELEMENTS {{ let c = __rp_Trace.rp_count(x.{fname}, depth + 1); tot += if c == 0 {{ 1 }} else {{ c }} }}")
                lines.append("        if tot == 0 { 1 } else { tot }")
            lines.append("    }")
            lines.append(f"    fn rp_fill(x: {tname}, mut b: __rp_Buf, depth: u64) {{")
            lines.append('        if depth > __RP_MAX_DEPTH { __rp_buf_leaf(mut b, "str", 1, "…", ""); return }')
            lines.append(f'        __rp_buf_rec_head(mut b, {nf}, "", {nf})')
            for fname in s.fields:
                lines.append(f'        __rp_buf_rec_field_name(mut b, "{fname}")')
                lines.append(f"        __rp_Trace.rp_fill(x.{fname}, mut b, depth + 1)")
            lines.append("    }")
            lines.append("}")
            blocks.append((s.impl_id, "\n".join(lines)))

        for e in self.enums:
            if e.is_linear or e.impl_id in self.dropped_impls:
                continue
            gen_hdr = ""
            targs = ""
            if e.type_params:
                gen_hdr = "<" + ", ".join(f"{tp}: __rp_Trace" for tp in e.type_params) + ">"
                targs = "<" + ", ".join(e.type_params) + ">"
            tname = f"{e.name}{targs}"
            all_unit = all(v.kind == "unit" for v in e.variants)
            lines = [
                f"impl{gen_hdr} __rp_Trace for {tname} {{",
                f'    fn rp_kind(x: {tname}) -> str {{ "{("str" if all_unit else "rec")}" }}',
                f"    fn rp_count(x: {tname}, depth: u64) -> u64 {{",
                "        if depth > __RP_MAX_DEPTH { return 1 }",
                "        match x {",
            ]
            for v in e.variants:
                if v.kind == "unit":
                    lines.append(f"            .{v.name} => 1,")
                elif v.kind == "tuple":
                    binds = ", ".join(v.fields)
                    body = ["let tot: u64 = 0"]
                    for vf in v.fields:
                        body.append(f"if tot < __RP_MAX_ELEMENTS {{ let c = __rp_Trace.rp_count({vf}, depth + 1); tot += if c == 0 {{ 1 }} else {{ c }} }}")
                    body.append("if tot == 0 { 1 } else { tot }")
                    lines.append(f"            .{v.name}({binds}) => {{ {'; '.join(body)} }},")
                else:
                    binds = ", ".join(v.fields)
                    body = ["let tot: u64 = 0"]
                    for vf in v.fields:
                        body.append(f"if tot < __RP_MAX_ELEMENTS {{ let c = __rp_Trace.rp_count({vf}, depth + 1); tot += if c == 0 {{ 1 }} else {{ c }} }}")
                    body.append("if tot == 0 { 1 } else { tot }")
                    lines.append(f"            .{v.name} {{ {binds} }} => {{ {'; '.join(body)} }},")
            lines.append("        }")
            lines.append("    }")
            lines.append(f"    fn rp_fill(x: {tname}, mut b: __rp_Buf, depth: u64) {{")
            lines.append('        if depth > __RP_MAX_DEPTH { __rp_buf_leaf(mut b, "str", 1, "…", ""); return }')
            lines.append("        match x {")
            for v in e.variants:
                if v.kind == "unit":
                    lines.append(f'            .{v.name} => __rp_buf_leaf(mut b, "str", {len(v.name)}, "{v.name}", ""),')
                elif v.kind == "tuple":
                    binds = ", ".join(v.fields)
                    nf = 1 + len(v.fields)
                    stmts = [
                        f'__rp_buf_rec_head(mut b, {nf}, "", {nf})',
                        '__rp_buf_rec_field_name(mut b, "variant")',
                        f'__rp_buf_leaf(mut b, "str", {len(v.name)}, "{v.name}", "")',
                    ]
                    for idx_f, vf in enumerate(v.fields):
                        stmts.append(f'__rp_buf_rec_field_name(mut b, "{idx_f}")')
                        stmts.append(f"__rp_Trace.rp_fill({vf}, mut b, depth + 1)")
                    lines.append(f"            .{v.name}({binds}) => {{ {'; '.join(stmts)} }},")
                else:
                    binds = ", ".join(v.fields)
                    nf = 1 + len(v.fields)
                    stmts = [
                        f'__rp_buf_rec_head(mut b, {nf}, "", {nf})',
                        '__rp_buf_rec_field_name(mut b, "variant")',
                        f'__rp_buf_leaf(mut b, "str", {len(v.name)}, "{v.name}", "")',
                    ]
                    for vf in v.fields:
                        stmts.append(f'__rp_buf_rec_field_name(mut b, "{vf}")')
                        stmts.append(f"__rp_Trace.rp_fill({vf}, mut b, depth + 1)")
                    lines.append(f"            .{v.name} {{ {binds} }} => {{ {'; '.join(stmts)} }},")
            lines.append("        }")
            lines.append("    }")
            lines.append("}")
            blocks.append((e.impl_id, "\n".join(lines)))

        # Synthesize fixed-size array impls `[T; N]` for non-builtin lengths
        for arr_n in sorted(self.extra_array_lens):
            if arr_n in BUILTIN_ARRAY_LENS:
                continue
            arr_impl_id = 100000 + arr_n
            if arr_impl_id in self.dropped_impls:
                continue
            code = "\n".join([
                f"impl<T: __rp_Trace> __rp_Trace for [T; {arr_n}] {{",
                f"    fn rp_kind(x: [T; {arr_n}]) -> str {{ let s: [T] = x; __rp_slice_kind<T>(s) }}",
                f"    fn rp_grid_tag(x: [T; {arr_n}]) -> u8 {{ let s: [T] = x; __rp_slice_grid_tag<T>(s) }}",
                f"    fn rp_grid_len(x: [T; {arr_n}]) -> u64 {{ {arr_n} }}",
                f"    fn rp_grid_fill(x: [T; {arr_n}], mut b: __rp_Buf, depth: u64) {{ let s: [T] = x; __rp_slice_grid_fill<T>(s, mut b, depth) }}",
                f"    fn rp_count(x: [T; {arr_n}], depth: u64) -> u64 {{ let s: [T] = x; __rp_slice_count<T>(s, depth) }}",
                f"    fn rp_fill(x: [T; {arr_n}], mut b: __rp_Buf, depth: u64) {{ let s: [T] = x; __rp_slice_fill<T>(s, mut b, depth) }}",
                f"    fn rp_lin_len(x: [T; {arr_n}]) -> u64 {{ {arr_n} }}",
                f"    fn rp_lin_elem_diff(x: [T; {arr_n}], i: u64, j: u64) -> bool {{ let s: [T] = x; __rp_slice_elem_diff<T>(s, i, j) }}",
                f"    fn rp_lin_elem_count(x: [T; {arr_n}], i: u64, depth: u64) -> u64 {{ let s: [T] = x; __rp_Trace.rp_count(s[i], depth) }}",
                f"    fn rp_lin_elem_fill(x: [T; {arr_n}], i: u64, mut b: __rp_Buf, depth: u64) {{ let s: [T] = x; __rp_Trace.rp_fill(s[i], mut b, depth) }}",
                f"    fn rp_lin_base_text(x: [T; {arr_n}], i: u64) -> str {{ let s: [T] = x; __rp_elem_base_text<T>(s[i]) }}",
                "}",
            ])
            blocks.append((arr_impl_id, code))

        return blocks

    def build_output(self) -> tuple[str, dict[int, list[tuple[int, int, str, int]]], dict[int, int]]:
        """Apply all edits and return:
        - instrumented source text
        - span_map: emitted 1-based line -> list of (col_start, col_end, kind, eid)
        - impl_line_map: emitted 1-based line -> impl_id
        """
        for fn in self.fns:
            self.instrument_fn(fn)

        # Stable sort edits by (start, end, original order)
        indexed = list(enumerate(self.edits))
        indexed.sort(key=lambda pair: (pair[1].start, pair[1].end, pair[0]))

        out_parts: list[str] = []
        span_map: dict[int, list[tuple[int, int, str, int]]] = {}
        cur_line = 1
        cur_col = 1
        pos = 0

        def advance_text(s: str):
            nonlocal cur_line, cur_col
            nl = s.count("\n")
            if nl:
                cur_line += nl
                cur_col = len(s) - s.rfind("\n")
            else:
                cur_col += len(s)

        for _, ed in indexed:
            if ed.start > pos:
                chunk = self.src[pos:ed.start]
                out_parts.append(chunk)
                advance_text(chunk)
            c0 = cur_col
            l0 = cur_line
            out_parts.append(ed.text)
            advance_text(ed.text)
            if ed.kind in ("probe", "touch"):
                span_map.setdefault(l0, []).append((c0, cur_col, ed.kind, ed.eid, ed.reg_id))
            pos = ed.end

        if pos < len(self.src):
            tail = self.src[pos:]
            out_parts.append(tail)
            advance_text(tail)

        impl_line_map: dict[int, int] = {}
        impl_blocks = self.generate_impls()
        if impl_blocks:
            if not out_parts or not out_parts[-1].endswith("\n"):
                out_parts.append("\n")
                advance_text("\n")
            for iid, code in impl_blocks:
                header = f"// __rp_impl:{iid}\n"
                out_parts.append(header)
                advance_text(header)
                start_l = cur_line
                out_parts.append(code + "\n")
                advance_text(code + "\n")
                for ln in range(start_l, cur_line):
                    impl_line_map[ln] = iid

        return "".join(out_parts), span_map, impl_line_map


DIAG_LOC_RE = re.compile(r"solution\.blood:(\d+):(\d+)")
MISSING_ARR_RE = re.compile(r"no impl of `[^`]*__rp_Trace` for `\[[^;\]]+;\s*(\d+)\]`")
SERVICE_WIRING_FN_RE = re.compile(r"\(solution:(?:solution\.)?([A-Za-z_][A-Za-z0-9_.]*)\)")


def write_scratch_pkg(pkg_dir: str, work_dir: str, instrumented_src: str):
    os.makedirs(pkg_dir, exist_ok=True)
    pkg_blood = (
        "Package {\n"
        '    name: "solution"\n'
        '    entry: "solution.main"\n'
        "    ffi: Ffi {\n"
        '        symbols: ["rp_*"]\n'
        "        macos: Link {\n"
        '            c_sources: ["trace_blood.c"]\n'
        "        }\n"
        "        linux: Link {\n"
        '            c_sources: ["trace_blood.c"]\n'
        '            libs: ["m"]\n'
        "        }\n"
        "    }\n"
        "}\n"
    )
    with open(os.path.join(pkg_dir, "package.blood"), "w", encoding="utf-8") as f:
        f.write(pkg_blood)
    for src_name, dst_name in (("trace_blood.c", "trace_blood.c"), ("trace_blood.tmpl", "trace_blood.blood")):
        src_p = os.path.join(work_dir, src_name)
        if not os.path.exists(src_p) and src_name == "trace_blood.tmpl":
            src_p = os.path.join(work_dir, "trace_blood.blood")
        dst_p = os.path.join(pkg_dir, dst_name)
        if not os.path.exists(dst_p):
            shutil.copyfile(src_p, dst_p)
    with open(os.path.join(pkg_dir, "solution.blood"), "w", encoding="utf-8") as f:
        f.write(instrumented_src)


def find_containing_fn(toks: list[Token], fns: list[FnDef], line: int) -> FnDef | None:
    for f in fns:
        if toks[f.body_lbrace].line <= line <= toks[f.body_rbrace].line:
            return f
    return None


def main() -> int:
    if len(sys.argv) != 5:
        sys.stderr.write("usage: instrument_blood.py <src_blood> <blood_path> <work_dir> <out_bin>\n")
        return 2

    src_blood, blood_path, work_dir, out_bin = sys.argv[1:5]
    with open(src_blood, "r", encoding="utf-8") as f:
        src = f.read()

    toks = tokenize(src)
    structs, enums, fns, pure_blocks, extra_array_lens = parse_top_level(toks)
    pure_fns = find_pure_fns(toks, fns, pure_blocks)

    dropped_probes: set[int] = set()
    dropped_regs: set[int] = set()
    generic_probes: set[int] = set()
    dropped_touches: set[int] = set()
    generic_touches: set[int] = set()
    dropped_impls: set[int] = set()

    pkg_dir = os.path.join(work_dir, "traced_pkg")
    env = os.environ.copy()
    if not env.get("BLOOD_CC"):
        env["BLOOD_CC"] = "/usr/bin/clang"

    max_attempts = 5
    for attempt in range(max_attempts):
        inst = BloodInstrumenter(
            src=src,
            toks=toks,
            structs=structs,
            enums=enums,
            fns=fns,
            pure_fns=pure_fns,
            extra_array_lens=extra_array_lens,
            dropped_probes=dropped_probes,
            dropped_regs=dropped_regs,
            generic_probes=generic_probes,
            dropped_touches=dropped_touches,
            generic_touches=generic_touches,
            dropped_impls=dropped_impls,
        )
        instrumented_src, span_map, impl_line_map = inst.build_output()
        write_scratch_pkg(pkg_dir, work_dir, instrumented_src)

        chk = subprocess.run(
            [blood_path, "--json", "check"],
            cwd=pkg_dir,
            env=env,
            capture_output=True,
            text=True,
        )
        if chk.returncode == 0:
            break

        try:
            payload = json.loads(chk.stdout)
            diags = payload.get("diagnostics", [])
        except Exception:
            sys.stderr.write(chk.stderr or chk.stdout)
            return 1

        if not diags or attempt == max_attempts - 1:
            sys.stderr.write("\n".join(diags) if diags else (chk.stderr or chk.stdout))
            return 1

        all_recoverable = True
        made_progress = False
        for d in diags:
            # Synthesize missing `[T; N]` array impl if reported
            arr_m = MISSING_ARR_RE.search(d)
            if arr_m:
                arr_n = int(arr_m.group(1))
                if arr_n not in extra_array_lens and arr_n not in BUILTIN_ARRAY_LENS:
                    extra_array_lens.add(arr_n)
                    made_progress = True
                    continue

            loc_m = DIAG_LOC_RE.search(d)
            if not loc_m:
                all_recoverable = False
                break
            dline = int(loc_m.group(1))
            dcol = int(loc_m.group(2))

            # Diagnostic inside generated impl block
            if dline in impl_line_map:
                iid = impl_line_map[dline]
                if iid not in dropped_impls:
                    dropped_impls.add(iid)
                    made_progress = True
                continue

            # Diagnostic inside a tagged probe or touch span on dline
            matched_span = None
            for c0, c1, kind, eid, reg_id in span_map.get(dline, []):
                if c0 <= dcol < c1:
                    matched_span = (kind, eid, reg_id)
                    break
            if matched_span is None:
                # For touch wrapping `idx`, diagnostic col can point inside `idx` between open/close edits
                touch_spans = [(c0, c1, eid, reg_id) for c0, c1, kind, eid, reg_id in span_map.get(dline, []) if kind == "touch"]
                by_tid: dict[int, list[tuple[int, int, int]]] = {}
                for c0, c1, eid, reg_id in touch_spans:
                    by_tid.setdefault(eid, []).append((c0, c1, reg_id))
                for tid, pts in by_tid.items():
                    lo_c = min(p[0] for p in pts)
                    hi_c = max(p[1] for p in pts)
                    if lo_c <= dcol < hi_c:
                        matched_span = ("touch", tid, pts[0][2])
                        break

            if matched_span is not None:
                kind, eid, reg_id = matched_span
                if kind == "probe":
                    if "type_mismatch" in d and eid not in generic_probes:
                        generic_probes.add(eid)
                    elif reg_id > 0 and ("trait_impl" in d or "type_argument" in d):
                        dropped_regs.add(reg_id)
                    else:
                        dropped_probes.add(eid)
                    made_progress = True
                else:
                    if "type_mismatch" in d and eid not in generic_touches:
                        generic_touches.add(eid)
                    else:
                        dropped_touches.add(eid)
                    made_progress = True
                continue

            # `service_wiring` caused by a user fn called from a pure context
            if "service_wiring" in d and "__rp_Rp" in d:
                # Revert any user function referenced on this line back to pure
                reverted = False
                line_toks = [t for t in toks if t.line == dline and t.kind == "IDENT"]
                for t in line_toks:
                    for f in fns:
                        if not f.is_main and (f.short_name == t.text or f.full_name == t.text):
                            if f.full_name not in pure_fns:
                                pure_fns.add(f.full_name)
                                reverted = True
                if not reverted:
                    cf = find_containing_fn(toks, fns, dline)
                    if cf and not cf.is_main and cf.full_name not in pure_fns:
                        pure_fns.add(cf.full_name)
                        reverted = True
                if reverted:
                    made_progress = True
                    continue

            all_recoverable = False
            break

        if not all_recoverable or not made_progress:
            sys.stderr.write("\n".join(diags) + "\n")
            return 1

    abs_out = out_bin if os.path.isabs(out_bin) else os.path.abspath(os.path.join(work_dir, out_bin))
    bld = subprocess.run(
        [blood_path, "build", "--dev", "solution.main", "-o", abs_out],
        cwd=pkg_dir,
        env=env,
        capture_output=True,
        text=True,
    )
    if bld.returncode != 0:
        sys.stderr.write(bld.stderr or bld.stdout)
        return bld.returncode
    return 0


if __name__ == "__main__":
    sys.exit(main())
