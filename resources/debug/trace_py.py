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
MAX_ITEMS, MAX_ROWS, MAX_COLS, MAX_TEXT = 48, 14, 24, 24
NAME = "solution.py"

trace = open("trace.txt", "w", encoding="utf-8", errors="replace")
versions = 0
steps = 0
last_line = 0
raising = None
known = {}
HIDDEN = (types.ModuleType, types.FunctionType, types.BuiltinFunctionType, types.MethodType, type, types.GeneratorType, types.CodeType)


def clean(text, most):
    text = text if len(text) <= most else text[:most] + "…"
    return "".join(c if c.isprintable() else {"\n": "\\n", "\t": "\\t"}.get(c, "?") for c in text)


def whole(x):
    # Printing a huge integer can be slow or refused.
    return str(x) if x.bit_length() < 200 else "≈2^%d" % (x.bit_length() - 1)


def atom(x, depth=0):
    if isinstance(x, bool) and depth:
        return "1" if x else "0"
    if isinstance(x, bool) or x is None:
        return str(x)
    if isinstance(x, int):
        return whole(x)
    if isinstance(x, float):
        return "%.6g" % x
    if isinstance(x, str):
        return clean(x, MAX_TEXT)
    if isinstance(x, (bytes, bytearray)):
        return clean(repr(bytes(x[:MAX_TEXT])), MAX_TEXT)
    if isinstance(x, (list, tuple, set, frozenset, collections.deque, dict)):
        left, right = ("(", ")") if isinstance(x, tuple) else ("{", "}") if isinstance(x, (set, frozenset, dict)) else ("[", "]")
        if depth > 1:
            return left + "…" + right
        shown = []
        for i, e in enumerate(x):
            if i == 6:
                shown.append("…")
                break
            shown.append("%s: %s" % (atom(e, depth + 1), atom(x[e], depth + 1)) if isinstance(x, dict) else atom(e, depth + 1))
        return left + ", ".join(shown) + right
    return "•" + type(x).__name__


def row(items, most):
    out = []
    for i, e in enumerate(items):
        if i == most:
            break
        out.append(atom(e, 1))
    return "\x1f".join(out)


def pairs(items):
    return "\x1f".join("%s\x1d%s" % (k if isinstance(k, str) else atom(k, 1), atom(v, 1)) for k, v in items)


def is_grid(x):
    if len(x) < 1 or not all(isinstance(r, (list, str, bytearray)) for r in x[:MAX_ITEMS]):
        return False
    if any(isinstance(r, str) for r in x[:MAX_ITEMS]):
        # Equal lengths mean a character map; anything else is a list of words.
        return len(x) > 1 and all(isinstance(r, str) for r in x[:MAX_ITEMS]) and len(x[0]) > 1 and len({len(r) for r in x}) == 1
    return True


def show(x):
    """Kind, size and contents of a value, or None if it is not worth a machine."""
    if isinstance(x, bool):
        return "bool\t1\t" + ("true" if x else "false")
    if x is None:
        return "ptr\t1\tNone"
    if isinstance(x, int):
        return "int\t1\t" + whole(x)
    if isinstance(x, float):
        return "float\t1\t" + atom(x)
    if isinstance(x, str):
        return "str\t%d\t%s" % (len(x), clean(x, MAX_ITEMS))
    if isinstance(x, collections.deque):
        return "queue\t%d\t%s" % (len(x), row(x, MAX_ITEMS))
    if isinstance(x, tuple):
        if len(x) <= 6:
            return "rec\t%d\t%s" % (len(x), pairs((str(i), e) for i, e in enumerate(x)))
        return "seq\t%d\t%s" % (len(x), row(x, MAX_ITEMS))
    if isinstance(x, (list, bytearray)) or type(x).__name__ == "array":
        if isinstance(x, list) and is_grid(x):
            return "grid\t%d\t%s" % (len(x), "\x1e".join(row(r, MAX_COLS) for r in x[:MAX_ROWS]))
        return "seq\t%d\t%s" % (len(x), row(x, MAX_ITEMS))
    if isinstance(x, (set, frozenset)):
        return "set\t%d\t%s" % (len(x), row(sorted_if_possible(x), MAX_ITEMS))
    if isinstance(x, dict):
        shown = []
        for k in x:
            if len(shown) == MAX_ITEMS // 2:
                break
            shown.append((atom(k, 1), x[k]))
        return "map\t%d\t%s" % (len(x), pairs(shown))
    if isinstance(x, HIDDEN) or callable(x) or not type(x).__module__ == "__main__":
        return None
    fields = [(k, v) for k, v in list(getattr(x, "__dict__", {}).items())[:12]]
    fields += [(k, getattr(x, k)) for k in getattr(type(x), "__slots__", ()) if isinstance(k, str) and hasattr(x, k)]
    return "rec\t%d\t%s" % (len(fields), pairs(fields)) if fields else None


def sorted_if_possible(x):
    try:
        return sorted(x)
    except TypeError:
        return list(x)


def printed():
    try:
        sys.stdout.flush()
        return os.lseek(1, 0, os.SEEK_CUR)
    except (OSError, ValueError):
        return 0


def finish(how, line, why=""):
    trace.write("E\t%s\t%d\t%d\t%s\n" % (how, line, printed(), clean(why, 200)))
    trace.flush()
    os._exit(0)


def record(frame, line):
    global versions, steps, last_line
    last_line = line
    calls = []
    f = frame
    while f:
        if f.f_code.co_filename == NAME:
            calls.append(f)
        f = f.f_back
    # Keyed by variable, so each name keeps one place however the function changes.
    seen = {}
    for scope, owner in ((frame.f_globals, 0), (frame.f_locals, id(frame))):
        for name, value in list(scope.items()):
            if name.startswith("__") or name.startswith(".") or name == "_":
                continue
            text = show(value)
            if text:
                seen[name] = (owner, text)
            elif owner:
                seen.pop(name, None)
        if frame.f_locals is frame.f_globals:
            break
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
        # Shows what the last line of a function did.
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
