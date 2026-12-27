"""Runs `solution.py` from the current directory and records every step in `trace.txt`, in the format
described in `pkg/judge/trace.blood`.
"""
import ast
import collections
import copy
import heapq
import os
import sys
import threading
import traceback
import types

MAX_STEPS = 3000
MAX_ELEMENTS = 512
MAX_DEPTH = 6
MAX_TEXT = 32
MAX_TRACE = 32 << 20
RESCAN_ITEMS = 2048
NAME = "solution.py"

trace = open("trace.txt", "w", encoding="utf-8", errors="replace")
written = 0
prev_step = ""
versions = 0
steps = 0
last_line = 0
raising = None
known = {}
frame_ids = {}
next_frame_id = 1
obj_oids = {}
next_oid = 1
step_heap_ids = []
step_heap_oids = set()
node_cache = {}
regions = {}
heap_refs = {}
no_region = 0
HIDDEN = (types.ModuleType, types.FunctionType, types.BuiltinFunctionType, types.MethodType, type, types.GeneratorType, types.CodeType)
SCALAR = (bool, int, float, type(None))


class Region:
    __slots__ = ("obj", "len", "bulk", "base", "base_text", "active", "filled", "pending", "synced")

    def __init__(self, obj, length=0, bulk=False, base=None, base_text="", pending=False):
        self.obj = obj
        self.len = length
        self.bulk = bulk
        self.base = base
        self.base_text = base_text
        self.active = set()
        self.filled = False
        self.pending = pending
        self.synced = -1


def is_linear(x):
    return isinstance(x, (list, bytearray)) or type(x).__name__ == "array"


def same_val(a, b):
    if a is b:
        return True
    if type(a) is not type(b):
        return False
    try:
        return bool(a == b)
    except Exception:
        return False


def sanitize_hint(text):
    return "".join("?" if c in "\t\n;= \r" and c != " " else c for c in text)


def compute_base_text(b):
    if b is None or b is False:
        return ""
    if isinstance(b, bool):
        return "true"
    if isinstance(b, int):
        return "" if b == 0 else sanitize_hint(whole(b))
    if isinstance(b, float):
        return "" if b == 0.0 else sanitize_hint("%.6g" % b)
    if isinstance(b, (list, dict, set, frozenset, tuple, str, bytes, bytearray)):
        return "" if len(b) == 0 else "…"
    return "…"


def scan_range(o, g, lo, hi, base, mark_filled=True):
    if lo >= hi or len(g.active) > MAX_ELEMENTS:
        return
    if isinstance(o, list):
        sub = o if (lo == 0 and hi == len(o)) else o[lo:hi]
        try:
            if sub.count(base) == len(sub):
                if type(base) is not bool and type(base) in (int, float, type(None)):
                    return
        except Exception:
            pass
    for i in range(lo, hi):
        if len(g.active) > MAX_ELEMENTS:
            break
        if not same_val(o[i], base):
            g.active.add(i)
    if mark_filled and len(g.active) > MAX_ELEMENTS:
        g.filled = True


def sync_region(o):
    if no_region > 0 or not is_linear(o):
        return None
    oid = id(o)
    n = len(o)
    g = regions.get(oid)
    if g is None or g.obj is not o:
        g = Region(o, length=0, bulk=False)
        regions[oid] = g
    if g.synced == steps and g.len == n:
        return g
    if n < g.len:
        g.active = {i for i in g.active if i < n}
        if n == 0:
            g = Region(o, length=0, bulk=False)
            g.synced = steps
            regions[oid] = g
            return g
    if not g.bulk:
        if n - g.len >= MAX_ELEMENTS:
            old_len = g.len
            g.bulk = True
            for i in range(old_len):
                if len(g.active) > MAX_ELEMENTS:
                    break
                g.active.add(i)
            g.base = o[n - 1]
            g.base_text = compute_base_text(g.base)
            scan_range(o, g, old_len, n, g.base, True)
    elif n > g.len:
        if n - g.len >= MAX_ELEMENTS:
            tail = o[n - 1]
            scan_range(o, g, g.len, n, tail, True)
        else:
            for i in range(g.len, n):
                if len(g.active) > MAX_ELEMENTS:
                    break
                g.active.add(i)
    g.len = n
    if g.bulk and g.pending:
        g.pending = False
        scan_range(o, g, 0, n, g.base, True)
    elif g.bulk:
        scan_range(o, g, 0, min(n, RESCAN_ITEMS), g.base, True)
    g.synced = steps
    return g


def mark_touch(o, i):
    if no_region > 0 or not is_linear(o):
        return
    if not isinstance(i, int) or isinstance(i, bool):
        return
    n = len(o)
    if i < 0:
        i += n
    if i < 0 or i >= n:
        return
    oid = id(o)
    g = regions.get(oid)
    if g is not None and g.obj is o:
        if g.bulk and i < g.len and len(g.active) <= MAX_ELEMENTS:
            g.active.add(i)
        return
    if n >= MAX_ELEMENTS:
        base = o[n - 1]
        g = Region(o, length=n, bulk=True, base=base, base_text=compute_base_text(base), pending=True)
        g.active.add(i)
        regions[oid] = g


def rp_sub(o, i):
    v = o[i]
    mark_touch(o, i)
    return v


def rp_touch(o, i):
    mark_touch(o, i)
    return i


def is_pure_target(node):
    if isinstance(node, (ast.Name, ast.Constant)):
        return True
    if isinstance(node, ast.Attribute):
        return is_pure_target(node.value)
    if isinstance(node, ast.Subscript):
        return not isinstance(node.slice, ast.Slice) and is_pure_target(node.value) and is_pure_target(node.slice)
    return False


def to_load_copy(node):
    cp = copy.deepcopy(node)
    for sub in ast.walk(cp):
        if hasattr(sub, "ctx"):
            sub.ctx = ast.Load()
    return cp


class SubscriptRewriter(ast.NodeTransformer):
    def visit_AnnAssign(self, node):
        if node.value is not None:
            node.value = self.visit(node.value)
        node.target = self.visit(node.target)
        return node

    def visit_FunctionDef(self, node):
        node.decorator_list = [self.visit(d) for d in node.decorator_list]
        node.args.defaults = [self.visit(d) for d in node.args.defaults]
        node.args.kw_defaults = [self.visit(d) if d is not None else None for d in node.args.kw_defaults]
        node.body = [self.visit(s) for s in node.body]
        return node

    visit_AsyncFunctionDef = visit_FunctionDef

    def visit_Subscript(self, node):
        if isinstance(node.slice, ast.Slice) or isinstance(node.ctx, ast.Del):
            return self.generic_visit(node)
        orig_value = node.value
        if isinstance(node.ctx, ast.Store):
            if is_pure_target(orig_value):
                load_copy = to_load_copy(orig_value)
                node.value = self.visit(node.value)
                node.slice = self.visit(node.slice)
                node.slice = ast.Call(
                    func=ast.Name(id="__rp_touch__", ctx=ast.Load()),
                    args=[load_copy, node.slice],
                    keywords=[],
                )
                return node
            return self.generic_visit(node)
        node = self.generic_visit(node)
        return ast.Call(
            func=ast.Name(id="__rp_sub__", ctx=ast.Load()),
            args=[node.value, node.slice],
            keywords=[],
        )


def install_heapq_hooks():
    def wrap_first(fn):
        def wrapped(*args, **kwargs):
            if args and isinstance(args[0], list):
                heap_refs[id(args[0])] = args[0]
            return fn(*args, **kwargs)
        return wrapped

    for fname in ("heappush", "heappop", "heapify", "heappushpop", "heapreplace"):
        orig = getattr(heapq, fname, None)
        if callable(orig):
            setattr(heapq, fname, wrap_first(orig))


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
    if isinstance(x, HIDDEN) or callable(x):
        return None
    mod = type(x).__module__
    if mod != "__main__" and not isinstance(x, types.SimpleNamespace) and not hasattr(type(x), "__dataclass_fields__"):
        return None
    fields = [(k, v) for k, v in list(getattr(x, "__dict__", {}).items())[:16]]
    fields += [(k, getattr(x, k)) for k in getattr(type(x), "__slots__", ()) if isinstance(k, str) and hasattr(x, k)]
    return fields or None


def oid_of(x):
    global next_oid
    key = id(x)
    oid = obj_oids.get(key)
    if oid is None:
        oid = next_oid
        next_oid += 1
        obj_oids[key] = oid
    return oid


def has_object_ref(fields):
    for _, v in fields:
        if object_fields(v) is not None:
            return True
        if isinstance(v, dict) and any(object_fields(cv) is not None for cv in v.values()):
            return True
        if isinstance(v, list) and any(object_fields(cv) is not None for cv in v):
            return True
    return False


def crawl_heap_object(root):
    queue = collections.deque([root])
    while queue and len(step_heap_ids) < 64:
        obj = queue.popleft()
        oid = oid_of(obj)
        if oid in step_heap_oids:
            continue
        fields = object_fields(obj)
        if fields is None:
            continue
        step_heap_oids.add(oid)
        pair_parts = []
        for k, v in fields:
            if object_fields(v) is not None:
                coid = oid_of(v)
                cid = emit_body("ptr\t1\t@%d" % coid)
                if coid not in step_heap_oids:
                    queue.append(v)
            elif isinstance(v, dict) and any(object_fields(cv) is not None for cv in v.values()):
                mp = []
                for dk, dv in list(v.items())[:32]:
                    kid = emit_child(dk, 1, set())
                    if object_fields(dv) is not None:
                        coid = oid_of(dv)
                        vid = emit_body("ptr\t1\t@%d" % coid)
                        if coid not in step_heap_oids:
                            queue.append(dv)
                    else:
                        vid = emit_child(dv, 1, set())
                    mp.append("%d\x1d%d" % (kid, vid))
                cid = emit_body("map\t%d\t\x01%s" % (len(mp), "\x1f".join(mp)))
            elif isinstance(v, list) and any(object_fields(cv) is not None for cv in v):
                lp = []
                for cv in v[:32]:
                    if object_fields(cv) is not None:
                        coid = oid_of(cv)
                        vid = emit_body("ptr\t1\t@%d" % coid)
                        if coid not in step_heap_oids:
                            queue.append(cv)
                    elif cv is None:
                        vid = emit_body("ptr\t1\tnull")
                    else:
                        vid = emit_child(cv, 1, set())
                    lp.append(str(vid))
                cid = emit_body("seq\t%d\t\x01%s" % (len(lp), ",".join(lp)))
            else:
                cid = emit_child(v, 1, set())
            pair_parts.append("%s\x1d%d" % (k, cid))
        body = "rec\t%d\t\x01%s\toid=%d" % (len(pair_parts), "\x1f".join(pair_parts), oid)
        hid = emit_body(body)
        step_heap_ids.append(str(hid))


def is_true_grid(x):
    if not isinstance(x, list) or len(x) < 2 or len(x) >= MAX_ELEMENTS:
        return False
    if all(isinstance(r, str) for r in x):
        return 1 < len(x[0]) < MAX_ELEMENTS and len({len(r) for r in x}) == 1
    if all(isinstance(r, list) for r in x):
        w = len(x[0])
        if w == 0 or w >= MAX_ELEMENTS or any(len(r) != w for r in x):
            return False
        return all(isinstance(c, SCALAR) for r in x for c in r)
    return False


def is_heap_list(x):
    return isinstance(x, list) and heap_refs.get(id(x)) is x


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
    if is_heap_list(x):
        return "heap"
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
    global no_region
    if depth > MAX_DEPTH:
        return 1
    if isinstance(x, SCALAR):
        return 1
    if isinstance(x, (str, bytes, bytearray)):
        if isinstance(x, bytearray):
            g = sync_region(x)
            if g is not None and g.bulk:
                return len(g.active)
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
                no_region += 1
                try:
                    ek = max(1, count_elements(k, depth + 1, seen))
                finally:
                    no_region -= 1
                ev = max(1, count_elements(v, depth + 1, seen))
                tot += ek + ev - 1
                if tot >= MAX_ELEMENTS:
                    return max(tot, base_n)
            return tot
        if is_linear(x):
            g = sync_region(x)
            if g is not None and g.bulk:
                if len(g.active) >= MAX_ELEMENTS:
                    return len(g.active)
                tot = 0
                for idx in g.active:
                    tot += max(1, count_elements(x[idx], depth + 1, seen))
                    if tot >= MAX_ELEMENTS:
                        return tot
                return tot
        if isinstance(x, (list, tuple, set, frozenset, collections.deque)) or type(x).__name__ == "array":
            if is_true_grid(x):
                return sum(len(r) for r in x)
            base_n = len(x)
            if base_n >= MAX_ELEMENTS:
                return base_n
            tot = 0
            is_set = isinstance(x, (set, frozenset))
            if is_set:
                no_region += 1
            try:
                for e in x:
                    tot += max(1, count_elements(e, depth + 1, seen))
                    if tot >= MAX_ELEMENTS:
                        return max(tot, base_n)
            finally:
                if is_set:
                    no_region -= 1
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
    emit_raw("N\t%d\t\t%s\n" % (nid, body))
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


def make_bulk_hint(g, dense, m):
    h = "cap=%d;mode=%s" % (g.len, "dense" if dense else "sparse")
    if g.base_text:
        h += ";base=" + g.base_text
    if dense and len(g.active) != m:
        acts = sorted(i for i in g.active if i < m)
        h += ";act=" + ",".join(str(i) for i in acts)
    return h


def emit_raw(line):
    global written
    trace.write(line)
    written += len(line.encode("utf-8", errors="replace"))


def format_bulk(x, g, depth, seen):
    m = (max(g.active) + 1) if g.active else 0
    dense = m < MAX_ELEMENTS
    hint = make_bulk_hint(g, dense, m)
    if not dense:
        idxs = sorted(g.active)
        pairs = "\x1f".join("%d\x1d%d" % (emit_body("int\t1\t%d" % idx), emit_child(x[idx], depth + 1, seen)) for idx in idxs)
        body = ("\x01" + pairs) if pairs else ""
        return "map\t%d\t%s\t%s" % (len(idxs), body, hint)
    kind = "heap" if is_heap_list(x) else "seq"
    items = [x[i] for i in range(m)]
    if kind == "seq" and m > 0 and isinstance(x, list) and is_true_grid(items):
        cols = len(items[0])
        if m * cols < MAX_ELEMENTS:
            is_char_grid = isinstance(items[0], str)
            rows = "\x1e".join(",".join(str(emit_char(c) if is_char_grid else emit_child(c, depth + 1, seen)) for c in r) for r in items)
            return "grid\t%d\t\x01%s\t%s" % (m, rows, hint)
    return "%s\t%d\t%s\t%s" % (kind, m, format_seq(items, depth, seen), hint)


def format_value(x, depth=0, seen=None):
    global no_region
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
    if isinstance(x, bytes):
        return "str\t%d\t%s" % (len(x), clean(repr(bytes(x[:MAX_TEXT])), MAX_TEXT))
    if isinstance(x, bytearray):
        g = sync_region(x)
        if g is not None and g.bulk:
            return format_bulk(x, g, depth, seen if seen is not None else set())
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
            g = sync_region(x)
            if g is not None and g.bulk:
                return format_bulk(x, g, depth, seen)
            if is_heap_list(x):
                return "heap\t%d\t%s" % (len(x), format_seq(list(x), depth, seen))
            if isinstance(x, list) and is_true_grid(x):
                is_char_grid = isinstance(x[0], str)
                rows = "\x1e".join(",".join(str(emit_char(c) if is_char_grid else emit_child(c, depth + 1, seen)) for c in r) for r in x)
                return "grid\t%d\t\x01%s" % (len(x), rows)
            return "seq\t%d\t%s" % (len(x), format_seq(list(x), depth, seen))
        if isinstance(x, (set, frozenset)):
            no_region += 1
            try:
                return "set\t%d\t%s" % (len(x), format_seq(sorted_if_possible(x), depth, seen))
            finally:
                no_region -= 1
        if isinstance(x, dict):
            if not x:
                return "map\t0\t"
            out_pairs = []
            for k, v in x.items():
                no_region += 1
                try:
                    kid = emit_child(k, depth + 1, seen)
                finally:
                    no_region -= 1
                vid = emit_child(v, depth + 1, seen)
                out_pairs.append("%d\x1d%d" % (kid, vid))
            return "map\t%d\t\x01%s" % (len(x), "\x1f".join(out_pairs))
        fields = object_fields(x)
        if fields is not None:
            if depth == 0 and has_object_ref(fields):
                coid = oid_of(x)
                crawl_heap_object(x)
                return "ptr\t1\t@%d" % coid
            if depth > 0 and oid_of(x) in step_heap_oids:
                return "ptr\t1\t@%d" % oid_of(x)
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
    step_heap_ids.clear()
    step_heap_oids.clear()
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
                g = regions.get(id(value))
                if g is not None and g.obj is value and g.bulk:
                    cause = "filled" if g.filled else "used"
                    cap = g.len
                else:
                    cause = "grew"
                    cap = g.len if (g is not None and g.obj is value) else n
                finish("overload", fault_line, "%s\x1f%s\x1f%d\x1f%d\x1f%s" % (name, k, n, cap, cause))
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
            emit_raw("N\t%d\t%s\t%s\n" % (versions, name, text))
            old = (versions, text)
            known[(owner, name)] = old
            versions += 1
        ids.append(str(old[0]))
    fid = frame_ids.get(id(frame))
    if fid is None:
        global next_frame_id
        fid = next_frame_id
        next_frame_id += 1
        frame_ids[id(frame)] = fid
    path = ">".join("main" if c.f_code.co_name == "<module>" else c.f_code.co_name.strip("<>") for c in reversed(calls[:6]))
    if step_heap_ids:
        step_line = "S\t%d\t%d\t%d\t%s\t%s\t%d\t%s\n" % (line, len(calls), printed(), path, ",".join(ids), fid, ",".join(step_heap_ids))
    else:
        step_line = "S\t%d\t%d\t%d\t%s\t%s\t%d\n" % (line, len(calls), printed(), path, ",".join(ids), fid)
    global prev_step
    if step_line != prev_step:
        emit_raw(step_line)
        prev_step = step_line
    steps += 1
    if steps >= MAX_STEPS or written > MAX_TRACE:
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
        frame_ids.pop(id(frame), None)
        for key in [k for k in known if k[0] == id(frame)]:
            del known[key]
    return watch


def main():
    with open(NAME, encoding="utf-8") as f:
        src = f.read()
    try:
        tree = ast.parse(src, NAME)
        tree = SubscriptRewriter().visit(tree)
        ast.fix_missing_locations(tree)
        code = compile(tree, NAME, "exec")
    except SyntaxError:
        code = compile(src, NAME, "exec")
    install_heapq_hooks()
    module = types.ModuleType("__main__")
    module.__file__ = NAME
    module.__dict__["__rp_sub__"] = rp_sub
    module.__dict__["__rp_touch__"] = rp_touch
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
