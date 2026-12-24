"""Runs `solution.py` from the current directory and records every step in `trace.txt`, in the format
described in `pkg/judge/trace.blood`.
"""
import collections
import os
import sys
import threading
import traceback
import types

MAX_STEPS = 3000
MAX_ELEMENTS = 512
MAX_DEPTH = 6
MAX_TEXT = 32
NAME = "solution.py"

trace = open("trace.txt", "w", encoding="utf-8", errors="replace")
versions = 0
steps = 0
last_line = 0
raising = None
known = {}
node_cache = {}
HIDDEN = (types.ModuleType, types.FunctionType, types.BuiltinFunctionType, types.MethodType, type, types.GeneratorType, types.CodeType)
SCALAR = (bool, int, float, type(None))


def clean(text, most):
    text = text if len(text) <= most else text[:most] + "…"
    return "".join(c if c.isprintable() else {"\n": "\\n", "\t": "\\t"}.get(c, "?") for c in text)


def whole(x):
    return str(x) if x.bit_length() < 200 else "≈2^%d" % (x.bit_length() - 1)


def sorted_if_possible(x):
    try:
        return sorted(x)
    except TypeError:
        return list(x)


def object_fields(x):
    if isinstance(x, HIDDEN) or callable(x) or type(x).__module__ != "__main__":
        return None
    fields = [(k, v) for k, v in list(getattr(x, "__dict__", {}).items())[:16]]
    fields += [(k, getattr(x, k)) for k in getattr(type(x), "__slots__", ()) if isinstance(k, str) and hasattr(x, k)]
    return fields or None


def is_true_grid(x):
    if not isinstance(x, list) or len(x) < 2:
        return False
    if all(isinstance(r, str) for r in x):
        return len(x[0]) > 1 and len({len(r) for r in x}) == 1
    if all(isinstance(r, list) for r in x):
        w = len(x[0])
        if w == 0 or any(len(r) != w for r in x):
            return False
        return all(isinstance(c, SCALAR) for r in x for c in r)
    return False


def kind_of(x):
    if isinstance(x, bool):
        return "bool"
    if x is None:
        return "ptr"
    if isinstance(x, int):
        return "int"
    if isinstance(x, float):
        return "float"
    if isinstance(x, str):
        return "str"
    if isinstance(x, collections.deque):
        return "queue"
    if isinstance(x, tuple):
        return "tuple"
    if isinstance(x, (list, bytearray)) or type(x).__name__ == "array":
        return "grid" if is_true_grid(x) else "seq"
    if isinstance(x, (set, frozenset)):
        return "set"
    if isinstance(x, dict):
        return "map"
    if object_fields(x) is not None:
        return "rec"
    return None


def count_elements(x, depth=0, seen=None):
    if depth > MAX_DEPTH:
        return 1
    if isinstance(x, SCALAR):
        return 1
    if isinstance(x, (str, bytes, bytearray)):
        return len(x) if depth == 0 else 1
    if seen is None:
        seen = set()
    oid = id(x)
    if oid in seen:
        return 1
    seen.add(oid)
    try:
        if isinstance(x, dict):
            base_n = len(x)
            if base_n >= MAX_ELEMENTS:
                return base_n
            tot = 0
            for k, v in x.items():
                ek = max(1, count_elements(k, depth + 1, seen))
                ev = max(1, count_elements(v, depth + 1, seen))
                tot += ek + ev - 1
                if tot >= MAX_ELEMENTS:
                    return max(tot, base_n)
            return tot
        if isinstance(x, (list, tuple, set, frozenset, collections.deque)) or type(x).__name__ == "array":
            if is_true_grid(x):
                return sum(len(r) for r in x)
            base_n = len(x)
            if base_n >= MAX_ELEMENTS:
                return base_n
            tot = 0
            for e in x:
                tot += max(1, count_elements(e, depth + 1, seen))
                if tot >= MAX_ELEMENTS:
                    return max(tot, base_n)
            return tot
        fields = object_fields(x)
        if fields is not None:
            tot = 0
            for _, v in fields:
                tot += max(1, count_elements(v, depth + 1, seen))
                if tot >= MAX_ELEMENTS:
                    return tot
            return max(1, tot)
        return 1
    finally:
        seen.discard(oid)


def emit_body(body):
    global versions
    hit = node_cache.get(body)
    if hit is not None:
        return hit
    nid = versions
    versions += 1
    trace.write("N\t%d\t\t%s\n" % (nid, body))
    node_cache[body] = nid
    return nid


def emit_child(x, depth, seen):
    body = format_value(x, depth, seen)
    if body is None:
        body = "str\t1\t•" + type(x).__name__
    return emit_body(body)


def emit_char(c):
    return emit_body("char\t1\t" + clean(c, 1))


def format_seq(items, depth, seen):
    if not items:
        return ""
    return "\x01" + ",".join(str(emit_child(e, depth + 1, seen)) for e in items)


def format_value(x, depth=0, seen=None):
    if depth > MAX_DEPTH:
        return "str\t1\t…"
    if isinstance(x, bool):
        return "bool\t1\t" + ("true" if x else "false")
    if x is None:
        return "ptr\t1\tNone"
    if isinstance(x, int):
        return "int\t1\t" + whole(x)
    if isinstance(x, float):
        return "float\t1\t%.6g" % x
    if isinstance(x, str):
        return "str\t%d\t%s" % (len(x), clean(x, MAX_ELEMENTS if depth == 0 else MAX_TEXT))
    if isinstance(x, (bytes, bytearray)):
        return "str\t%d\t%s" % (len(x), clean(repr(bytes(x[:MAX_TEXT])), MAX_TEXT))
    if seen is None:
        seen = set()
    oid = id(x)
    if oid in seen:
        return "str\t1\t↻"
    seen.add(oid)
    try:
        if isinstance(x, collections.deque):
            return "queue\t%d\t%s" % (len(x), format_seq(list(x), depth, seen))
        if isinstance(x, tuple):
            return "tuple\t%d\t%s" % (len(x), format_seq(list(x), depth, seen))
        if isinstance(x, list) or type(x).__name__ == "array":
            if isinstance(x, list) and is_true_grid(x):
                is_char_grid = isinstance(x[0], str)
                rows = "\x1e".join(",".join(str(emit_char(c) if is_char_grid else emit_child(c, depth + 1, seen)) for c in r) for r in x)
                return "grid\t%d\t\x01%s" % (len(x), rows)
            return "seq\t%d\t%s" % (len(x), format_seq(list(x), depth, seen))
        if isinstance(x, (set, frozenset)):
            return "set\t%d\t%s" % (len(x), format_seq(sorted_if_possible(x), depth, seen))
        if isinstance(x, dict):
            if not x:
                return "map\t0\t"
            pairs = "\x1f".join("%d\x1d%d" % (emit_child(k, depth + 1, seen), emit_child(v, depth + 1, seen)) for k, v in x.items())
            return "map\t%d\t\x01%s" % (len(x), pairs)
        fields = object_fields(x)
        if fields is not None:
            pairs = "\x1f".join("%s\x1d%d" % (k, emit_child(v, depth + 1, seen)) for k, v in fields)
            return "rec\t%d\t\x01%s" % (len(fields), pairs)
        return None
    finally:
        seen.discard(oid)


def printed():
    try:
        sys.stdout.flush()
        return os.lseek(1, 0, os.SEEK_CUR)
    except (OSError, ValueError):
        return 0


def finish(how, line, why=""):
    trace.write("E\t%s\t%d\t%d\t%s\n" % (how, line, printed(), clean(why, 200) if how != "overload" else why))
    trace.flush()
    os._exit(0)


def record(frame, line):
    global versions, steps, last_line
    fault_line = last_line if last_line > 0 else line
    calls = []
    f = frame
    while f:
        if f.f_code.co_filename == NAME:
            calls.append(f)
        f = f.f_back
    seen = {}
    for scope, owner in ((frame.f_globals, 0), (frame.f_locals, id(frame))):
        for name, value in list(scope.items()):
            if name.startswith("__") or name.startswith(".") or name == "_":
                continue
            k = kind_of(value)
            if k is None:
                if owner:
                    seen.pop(name, None)
                continue
            n = count_elements(value)
            if n >= MAX_ELEMENTS:
                finish("overload", fault_line, "%s\x1f%s\x1f%d" % (name, k, n))
            text = format_value(value)
            if text:
                seen[name] = (owner, text)
            elif owner:
                seen.pop(name, None)
        if frame.f_locals is frame.f_globals:
            break
    last_line = line
    ids = []
    for name, (owner, text) in seen.items():
        old = known.get((owner, name))
        if old is None or old[1] != text:
            trace.write("N\t%d\t%s\t%s\n" % (versions, name, text))
            old = (versions, text)
            known[(owner, name)] = old
            versions += 1
        ids.append(str(old[0]))
    path = ">".join("main" if c.f_code.co_name == "<module>" else c.f_code.co_name.strip("<>") for c in reversed(calls[:6]))
    trace.write("S\t%d\t%d\t%d\t%s\t%s\n" % (line, len(calls), printed(), path, ",".join(ids)))
    steps += 1
    if steps >= MAX_STEPS:
        finish("limit", line)


def watch(frame, event, arg):
    global raising
    if frame.f_code.co_filename != NAME:
        return None
    if event == "exception":
        raising = frame
    elif event == "line":
        raising = None
        record(frame, frame.f_lineno)
    elif event == "return" and raising is not frame and (frame.f_code.co_name == "<module>" or arg is None):
        record(frame, frame.f_lineno)
    if event == "return":
        for key in [k for k in known if k[0] == id(frame)]:
            del known[key]
    return watch


def main():
    with open(NAME, encoding="utf-8") as f:
        code = compile(f.read(), NAME, "exec")
    module = types.ModuleType("__main__")
    module.__file__ = NAME
    sys.modules["__main__"] = module
    sys.argv = [NAME]
    threading.settrace(watch)
    sys.settrace(watch)
    try:
        exec(code, module.__dict__)
    except SystemExit:
        pass
    except BaseException as e:
        sys.settrace(None)
        lines = [t.lineno for t in traceback.extract_tb(e.__traceback__) if t.filename == NAME]
        finish("crash", lines[-1] if lines else last_line, "%s: %s" % (type(e).__name__, e))
    sys.settrace(None)
    finish("ok", last_line)


main()
