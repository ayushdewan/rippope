"""Adds step recording to a C++ solution: `instrument.py solution.cpp traced.cpp INCLUDE_DIR`.

The program is parsed by the libclang that ships with Xcode, so statements, scopes and declarations are
exactly what the compiler sees. Only text is inserted; `trace.hpp` has the functions being called.
"""
import ctypes as C
import ctypes.util
import glob
import os
import re
import shutil
import subprocess
import sys

UNEXPOSED, STRUCT, CLASS, FIELD, FUNC, VAR, PARAM, METHOD, NAMESPACE = 1, 2, 4, 6, 8, 9, 10, 21, 22
CTOR, DTOR, FUNC_TEMPLATE, CLASS_TEMPLATE = 24, 25, 30, 31
LAMBDA = 144
LABEL, COMPOUND, CASE, DEFAULT, IF, SWITCH, WHILE, DO, FOR, GOTO = 201, 202, 203, 204, 205, 206, 207, 208, 209, 210
RETURN, CATCH, TRY, RANGE_FOR, NULL, DECL = 214, 223, 224, 225, 230, 231
MACRO_USE = 502
FUNCTIONS = (FUNC, METHOD, CTOR, DTOR, FUNC_TEMPLATE)


class Cursor(C.Structure):
    _fields_ = [("kind", C.c_int), ("xdata", C.c_int), ("data", C.c_void_p * 3)]


class Loc(C.Structure):
    _fields_ = [("ptr", C.c_void_p * 2), ("n", C.c_uint)]


class Range(C.Structure):
    _fields_ = [("ptr", C.c_void_p * 2), ("a", C.c_uint), ("b", C.c_uint)]


class Str(C.Structure):
    _fields_ = [("data", C.c_void_p), ("flags", C.c_uint)]


class Type(C.Structure):
    _fields_ = [("kind", C.c_int), ("data", C.c_void_p * 2)]


VISIT = C.CFUNCTYPE(C.c_int, Cursor, Cursor, C.c_void_p)


def run(*cmd):
    return subprocess.run(cmd, capture_output=True, text=True).stdout.strip()


def _find_linux_libclang():
    found = os.environ.get("RIPPOPE_LIBCLANG") or ctypes.util.find_library("clang")
    if found:
        return found
    patterns = (
        "/usr/lib/*-linux-gnu/libclang-*.so.1",
        "/usr/lib/*-linux-gnu/libclang.so.1",
        "/usr/lib/llvm-*/lib/libclang.so.1",
        "/usr/lib/llvm-*/lib/libclang-*.so.1",
        "/usr/lib64/libclang.so*",
        "/usr/lib/libclang.so*",
    )
    for pat in patterns:
        matches = sorted(glob.glob(pat), reverse=True)
        if matches:
            return matches[0]
    return "/usr/lib/llvm-19/lib/libclang.so.1"


def load():
    if sys.platform == "darwin":
        clang = run("/usr/bin/xcrun", "-f", "clang")
        lib = C.CDLL(os.path.join(os.path.dirname(os.path.dirname(clang)), "lib", "libclang.dylib"))
    else:
        clang = os.environ.get("RIPPOPE_CLANG") or shutil.which("clang++") or shutil.which("clang") or "/usr/bin/clang"
        lib = C.CDLL(_find_linux_libclang())
    for name, res, args in [
        ("createIndex", C.c_void_p, [C.c_int, C.c_int]),
        ("parseTranslationUnit", C.c_void_p, [C.c_void_p, C.c_char_p, C.POINTER(C.c_char_p), C.c_int, C.c_void_p, C.c_uint, C.c_uint]),
        ("getTranslationUnitCursor", Cursor, [C.c_void_p]),
        ("visitChildren", C.c_uint, [Cursor, VISIT, C.c_void_p]),
        ("getCursorLocation", Loc, [Cursor]),
        ("Location_isFromMainFile", C.c_int, [Loc]),
        ("getCursorExtent", Range, [Cursor]),
        ("getRangeStart", Loc, [Range]),
        ("getRangeEnd", Loc, [Range]),
        ("getExpansionLocation", None, [Loc, C.c_void_p, C.POINTER(C.c_uint), C.POINTER(C.c_uint), C.POINTER(C.c_uint)]),
        ("getCursorSpelling", Str, [Cursor]),
        ("getCString", C.c_char_p, [Str]),
        ("disposeString", None, [Str]),
        ("getCursorType", Type, [Cursor]),
        ("isConstQualifiedType", C.c_uint, [Type]),
        ("getCXXAccessSpecifier", C.c_int, [Cursor]),
        ("isCursorDefinition", C.c_uint, [Cursor]),
        ("Cursor_isBitField", C.c_uint, [Cursor]),
    ]:
        fn = getattr(lib, "clang_" + name)
        fn.restype, fn.argtypes = res, args
    return lib, clang


class Instrumenter:
    def __init__(self, path, include):
        self.lib, clang = load()
        with open(path, "rb") as f:
            self.src = f.read()
        flags = ["-std=c++20", "-x", "c++", "-w", "-I", include]
        if sys.platform == "darwin":
            flags += ["-isysroot", run("/usr/bin/xcrun", "--show-sdk-path")]
        elif os.environ.get("RIPPOPE_CXX_STDLIB") == "libc++":
            flags += ["-stdlib=libc++"]
        flags += ["-resource-dir", run(clang, "-print-resource-dir")]
        argv = (C.c_char_p * len(flags))(*[f.encode() for f in flags])
        index = self.lib.clang_createIndex(0, 0)
        self.unit = self.lib.clang_parseTranslationUnit(index, path.encode(), argv, len(flags), None, 0, 1)  # 1 keeps a record of macros
        if not self.unit:
            raise RuntimeError("could not parse the program")
        self.inserts = []
        self.stepped = set()
        self.bodies = []
        self.rewritten = set()
        self.count = 0
        self.tree = [c for c in self.children(self.lib.clang_getTranslationUnitCursor(self.unit))
                     if self.lib.clang_Location_isFromMainFile(self.lib.clang_getCursorLocation(c))]
        self.macros = []
        self.macros = [(self.start(c)[0], self.end(c)[0]) for c in self.tree if c.kind == MACRO_USE]

    # Reading the tree

    def children(self, cur):
        out = []

        def visit(c, _parent, _data):
            out.append(Cursor.from_buffer_copy(c))
            return 1

        self.lib.clang_visitChildren(cur, VISIT(visit), None)
        return out

    def place(self, loc):
        """Offset, line, and whether the text there was written out rather than made by a macro."""
        off, line = C.c_uint(), C.c_uint()
        self.lib.clang_getExpansionLocation(loc, None, C.byref(line), None, C.byref(off))
        return off.value, line.value, not any(a <= off.value < b for a, b in self.macros)

    def start(self, cur):
        return self.place(self.lib.clang_getRangeStart(self.lib.clang_getCursorExtent(cur)))

    def end(self, cur):
        return self.place(self.lib.clang_getRangeEnd(self.lib.clang_getCursorExtent(cur)))

    def name(self, cur):
        s = self.lib.clang_getCursorSpelling(cur)
        text = (self.lib.clang_getCString(s) or b"").decode()
        self.lib.clang_disposeString(s)
        return text

    def is_const(self, cur):
        return bool(self.lib.clang_isConstQualifiedType(self.lib.clang_getCursorType(cur)))

    # Reading the text

    def skip(self, i):
        """The offset after whatever single character, literal or comment starts at `i`."""
        s = self.src
        if s[i:i + 2] == b"//":
            j = s.find(b"\n", i)
            return len(s) if j < 0 else j
        if s[i:i + 2] == b"/*":
            j = s.find(b"*/", i + 2)
            return len(s) if j < 0 else j + 2
        c = s[i:i + 1]
        if c == b'"' and s[i - 1:i] == b"R":
            tag = s[i + 1:s.find(b"(", i)]
            return s.find(b")" + tag + b'"', i) + len(tag) + 2
        if c == b'"' or (c == b"'" and not s[i - 1:i].isalnum()):
            j = i + 1
            while j < len(s) and s[j:j + 1] != c:
                j += 2 if s[j:j + 1] == b"\\" else 1
            return j + 1
        return i + 1

    def header(self, at):
        """Offsets of the parentheses after `at` and of the semicolons directly inside them."""
        i = self.src.find(b"(", at)
        opened, depth, semis = i, 0, []
        while i < len(self.src):
            c = self.src[i:i + 1]
            if c in (b"(", b"[", b"{"):
                depth += 1
            elif c in (b")", b"]", b"}"):
                depth -= 1
                if depth == 0:
                    return opened, i, semis
            elif c == b";" and depth == 1:
                semis.append(i)
            i = self.skip(i)
        raise RuntimeError("unbalanced parentheses")

    def past_semicolon(self, i):
        j = i
        while j < len(self.src):
            if self.src[j:j + 1].isspace() or self.src[j:j + 2] in (b"//", b"/*"):
                j = self.skip(j)
            else:
                return j + 1 if self.src[j:j + 1] == b";" else i
        return i

    def stmt_end(self, cur):
        if cur.kind == COMPOUND:
            return self.end(cur)[0]
        if cur.kind in (IF, FOR, WHILE, RANGE_FOR, LABEL, CASE, DEFAULT, SWITCH):
            kids = self.children(cur)
            if kids:
                return self.stmt_end(kids[-1])
        return self.past_semicolon(self.end(cur)[0])

    # Writing

    def put(self, off, text, drop=0):
        self.inserts.append((off, len(self.inserts), drop, text))

    def var(self, name, const_only_iter=False):
        self.count += 1
        kind = "ConstVar" if const_only_iter else "Var"
        return ' rp_::%s rp_v%d("%s", %s);' % (kind, self.count, name, name)

    def names(self, decl, include_const=False):
        """Variables a declaration brings in, including structured bindings."""
        if decl.kind not in (VAR, UNEXPOSED):
            return []
        if self.is_const(decl) and not include_const:
            return []
        name = self.name(decl)
        if re.fullmatch(r"[A-Za-z_]\w*", name):
            return [name]
        text = self.src[self.start(decl)[0]:self.end(decl)[0]].decode(errors="replace")
        m = re.match(r"(?:const\s+)?auto[\s&]*\[([\w\s,]+)\]", text)
        return [n.strip() for n in m.group(1).split(",") if n.strip() != "_"] if m else []

    def var_decls(self, decls):
        out = []
        for d in decls:
            is_c = d.kind in (VAR, UNEXPOSED) and self.is_const(d)
            for n in self.names(d, include_const=is_c):
                out.append(self.var(n, const_only_iter=is_c))
        return "".join(out)

    def inject_record(self, cur, members):
        if not self.lib.clang_isCursorDefinition(cur) or not self.end(cur)[2]:
            return
        own = [self.name(m) for m in members if m.kind == FIELD and self.name(m) and not self.lib.clang_Cursor_isBitField(m)]
        if not own:
            return
        end_off = self.end(cur)[0]
        brace = self.src.rfind(b"}", self.start(cur)[0], end_off)
        if brace > self.start(cur)[0]:
            counts = ", ".join("this->%s" % f for f in own)
            shows = " ".join('rp_::rec_field(b, n, d, "%s", this->%s);' % (f, f) for f in own)
            locs = " || ".join("rp_::rec_loc(i, t, p, h, d, this->%s)" % f for f in own)
            cls_name = self.name(cur).split("<")[0].strip()
            same_fn = ""
            if re.fullmatch(r"[A-Za-z_]\w*", cls_name):
                sames = " && ".join("rp_::same(this->%s, o.%s)" % (f, f) for f in own)
                same_fn = " bool rp_same_(const %s& o) const { return %s; }" % (cls_name, sames)
            self.put(brace, " public: size_t rp_count_(int d) const { return rp_::rec_count(d, %s); } void rp_show_(std::string& b, size_t& n, int d) const { %s } bool rp_locate_(const void* t, const void* p, rp_::IterHit& h, int d) const { size_t i = 0; return %s; }%s " % (counts, shows, locs, same_fn))

    def step(self, cur):
        off, line, _ = self.start(cur)
        if off not in self.stepped:
            self.stepped.add(off)
            self.put(off, "rp_::at(%d); " % line)

    def lambdas(self, cur, owner, label):
        """Instruments functions written inside an expression."""
        for kid in self.children(cur):
            if kid.kind == LAMBDA:
                # Unnamed ones are mostly comparators, whose steps would bury everything else.
                if label:
                    self.function(kid, label, owner)
            else:
                self.lambdas(kid, owner, self.name(kid) if kid.kind == VAR else label)

    def body(self, cur, owner, lead="", parent=None, tail=""):
        """A statement controlled by another one. It gets braces if it has none."""
        off, _, plain = self.start(cur)
        # `if (x) chmax(a, b);` is fine too: the macro is the whole statement.
        plain = plain or (parent is not None and parent < off and any(a == off for a, _ in self.macros))
        if cur.kind == COMPOUND:
            if plain:
                self.put(off + 1, lead)
            self.block(cur, owner)
            if plain and tail:
                self.put(self.end(cur)[0] - 1, tail)
        elif plain:
            self.put(off, "{" + lead + " ")
            self.stmt(cur, owner)
            self.put(self.stmt_end(cur), tail + " }")

    def block(self, cur, owner, switch=False):
        for kid in self.children(cur):
            self.stmt(kid, owner, switch)

    def stmt(self, cur, owner, switch=False):
        kind = cur.kind
        off, line, plain = self.start(cur)
        if kind == NULL:
            return
        if kind == COMPOUND:
            self.block(cur, owner)
            return
        if kind in (CASE, DEFAULT, LABEL):
            # Declarations are not recorded between cases, where a jump could skip them.
            last = self.children(cur)[-1:]
            if last and self.start(last[0])[2]:
                self.stmt(last[0], owner, True)
            return
        if kind == TRY:
            for kid in self.children(cur):
                self.block(kid if kid.kind == COMPOUND else self.children(kid)[-1], owner)
            return
        if kind == DECL:
            for d in self.children(cur):
                if d.kind in (STRUCT, CLASS, CLASS_TEMPLATE):
                    self.top(d)
            self.step(cur)
            self.lambdas(cur, owner, "")
            if not switch and self.place(self.lib.clang_getRangeEnd(self.lib.clang_getCursorExtent(cur)))[2]:
                self.put(self.stmt_end(cur), self.var_decls(self.children(cur)))
            return
        if kind not in (IF, FOR, WHILE, RANGE_FOR, DO, SWITCH):
            self.step(cur)
            self.lambdas(cur, owner, "")
            return

        kids = self.children(cur)
        if kind == DO:
            self.step(cur)
            self.body(kids[0], owner)
            return
        if not plain:
            # The loop comes from a macro such as `rep(i, 0, n)`: leave its header alone.
            self.step(cur)
            lead = self.var_decls([d for k in kids[:-1] for d in ([k] if k.kind in (VAR, UNEXPOSED) else self.children(k))])
            if kind != IF:
                self.body(kids[-1], owner, lead + " rp_::at(%d);" % line, off, " rp_::at(%d);" % line)
            return

        opened, closed, semis = self.header(off)
        inner = [k for k in kids if self.start(k)[0] > closed]
        head = [k for k in kids if self.start(k)[0] < closed]
        for k in head:
            self.lambdas(k, owner, "")
        fresh_decls = [d for k in head for d in ([k] if k.kind in (VAR, UNEXPOSED) else self.children(k) if k.kind == DECL else [])]
        if kind == SWITCH:
            self.step(cur)
            if inner and inner[0].kind == COMPOUND:
                self.block(inner[0], owner, True)
        elif kind == IF:
            self.step(cur)
            for k in inner:
                self.body(k, owner, self.var_decls(fresh_decls) if k is inner[0] else "", off)
        elif kind == RANGE_FOR:
            self.step(cur)
            # The step at the end keeps moving on to the next item apart from the last line of the body.
            self.body(inner[-1], owner, self.var_decls(fresh_decls) + " rp_::at(%d);" % line, off, " rp_::at(%d);" % line)
        elif kind == WHILE:
            if any(k.kind in (VAR, DECL) for k in head):
                self.body(inner[-1], owner, self.var_decls(fresh_decls) + " rp_::at(%d);" % line, off)
            else:
                self.put(opened + 1, "rp_::at(%d) && (" % line)
                self.put(closed, ")")
                self.body(inner[-1], owner, "", off)
        elif len(semis) == 2:
            # The counter moves in front of the loop so it can be watched from the first check on.
            self.put(off, "{ rp_::at(%d); " % line, opened + 1 - off)
            self.put(semis[0] + 1, self.var_decls(fresh_decls) + " for (; rp_::at(%d)" % line)
            if self.src[semis[0] + 1:semis[1]].strip():
                self.put(semis[0] + 1, " && (")
                self.put(semis[1], ")")
            if self.src[semis[1] + 1:closed].strip():
                self.put(semis[1] + 1, " rp_::at(%d)," % line)
            self.body(inner[-1], owner, "", off)
            self.put(self.stmt_end(cur), " }")

    def function(self, cur, name, parent, fields=()):
        kids = self.children(cur)
        blocks = [k for k in kids if k.kind == COMPOUND]
        if not blocks or not self.start(blocks[-1])[2]:
            return
        body = blocks[-1]
        begin = self.start(body)[0]
        if b"constexpr" in self.src[self.start(cur)[0]:begin] or b"consteval" in self.src[self.start(cur)[0]:begin]:
            return
        params = [self.name(k) for k in kids if k.kind == PARAM and self.name(k)] if name != "main" else []
        seen = [f for f in fields if f not in params] + params
        self.put(begin + 1, ' rp_::Frame rp_f("%s", "%s");' % (name, parent) + "".join(self.var(n) for n in seen))
        self.block(body, name)
        self.bodies.append(body)
        inside = self.children(body)
        if not inside or inside[-1].kind != RETURN:
            off, line, _ = self.end(body)
            self.put(off - 1, "rp_::at(%d); " % line)

    def top(self, cur, fields=()):
        kind = cur.kind
        if kind in FUNCTIONS:
            if not self.name(cur).startswith("operator"):
                self.function(cur, self.name(cur).split("<")[0], "", fields)
        elif kind == NAMESPACE:
            self.decls(self.children(cur))
        elif kind in (STRUCT, CLASS, CLASS_TEMPLATE):
            members = self.children(cur)
            if not self.lib.clang_isCursorDefinition(cur):
                return
            own = [self.name(m) for m in members if m.kind == FIELD and self.name(m) and not self.lib.clang_Cursor_isBitField(m)]
            for m in members:
                if m.kind in (STRUCT, CLASS, CLASS_TEMPLATE):
                    self.top(m)
                elif m.kind in FUNCTIONS and b"static" not in self.src[self.start(m)[0]:self.start(m)[0] + 7]:
                    self.top(m, own[:8])
                elif m.kind in FUNCTIONS:
                    self.top(m)
            self.inject_record(cur, members)
        elif kind == VAR and not self.is_const(cur) and self.end(cur)[2]:
            self.lambdas(cur, "", "")
            # `int a, b;` arrives as two declarations that end at the same semicolon.
            i = self.end(cur)[0]
            while i < len(self.src) and self.src[i:i + 1] != b";":
                i = self.skip(i)
            if b"extern" not in self.src[self.start(cur)[0]:self.end(cur)[0]]:
                self.put(i + 1, "".join(" static" + self.var(n) for n in self.names(cur)))

    def outside_macro(self, off):
        return not any(a <= off < b for a, b in self.macros)

    def next_code(self, i):
        while i < len(self.src):
            if self.src[i:i + 1].isspace() or self.src[i:i + 2] in (b"//", b"/*"):
                i = self.skip(i)
            else:
                return i
        return i

    def rewrite_subscripts(self, cur):
        kind = cur.kind
        is_sub = kind == 113 or (kind == 103 and self.name(cur) == "operator[]")
        if is_sub:
            start, _, plain_s = self.start(cur)
            end, _, plain_e = self.end(cur)
            span = (start, end)
            if span not in self.rewritten:
                self.rewritten.add(span)
                kids = self.children(cur)
                if kind == 103:
                    kids = [k for k in kids if self.name(k) != "operator[]"]
                base = None
                for k in kids:
                    if self.start(k)[0] == start:
                        base = k
                        break
                if base is not None and end > start + 2 and self.src[end - 1:end] == b"]":
                    lb = self.next_code(self.end(base)[0])
                    if lb < end - 1 and self.src[lb:lb + 1] == b"[":
                        if plain_s and plain_e and self.outside_macro(start) and self.outside_macro(lb) and self.outside_macro(end - 1):
                            idx_text = self.src[lb + 1:end - 1].lstrip()
                            if not idx_text.startswith(b"{"):
                                self.put(start, "rp_::sub(")
                                self.put(lb, ", (", 1)
                                self.put(end - 1, "))", 1)
        for kid in self.children(cur):
            self.rewrite_subscripts(kid)

    def decls(self, cursors):
        for cur in cursors:
            self.top(cur)

    def result(self):
        self.decls(self.tree)
        for b in self.bodies:
            self.rewrite_subscripts(b)
        out, at = [b'#include "trace.hpp"\n#line 1\n'], 0
        for off, _, drop, text in sorted(self.inserts):
            out += [self.src[at:off], text.encode()]
            at = max(at, off + drop)
        return b"".join(out + [self.src[at:]])


if __name__ == "__main__":
    sys.setrecursionlimit(20000)
    code = Instrumenter(sys.argv[1], sys.argv[3]).result()
    with open(sys.argv[2], "wb") as f:
        f.write(code)
