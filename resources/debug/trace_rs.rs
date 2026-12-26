use ::std::any::Any;
use ::std::collections::{BTreeMap, BTreeSet, BinaryHeap, HashMap, HashSet, VecDeque};
use ::std::fs::{File, OpenOptions};
use ::std::io::Write;
use ::std::ops::{Index, IndexMut};
use ::std::slice::SliceIndex;
use ::std::sync::Mutex;

const MAX_STEPS: usize = 3000;
const MAX_ELEMENTS: usize = 512;
const MAX_DEPTH: usize = 6;
const MAX_TEXT: usize = 32;
const MAX_TRACE: usize = 32 << 20;
const RESCAN_BYTES: usize = 128 << 10;
const RESCAN_ITEMS: usize = 2048;

extern "C" {
    fn lseek(fd: i32, offset: i64, whence: i32) -> i64;
    fn atexit(cb: extern "C" fn()) -> i32;
}

static STATE: Mutex<Option<State>> = Mutex::new(None);

enum BaseVal {
    Bytes(Vec<u8>),
    Key(String),
}

struct Region {
    len: usize,
    elem_size: usize,
    data_ptr: usize,
    bulk: bool,
    filled: bool,
    pending: bool,
    active: BTreeSet<usize>,
    base: Option<BaseVal>,
    base_text: String,
    synced: isize,
    over_count: usize,
    owner_frame: usize,
}

struct CallFrame {
    name: &'static str,
    id: usize,
}

pub struct State {
    file: Option<File>,
    pending: String,
    written: usize,
    versions: usize,
    steps: usize,
    last_line: usize,
    max_user_line: usize,
    done: bool,
    no_region: usize,
    calls: Vec<CallFrame>,
    next_frame_id: usize,
    known: HashMap<(usize, String), (usize, String)>,
    node_cache: HashMap<String, usize>,
    prev_step: String,
    regions: HashMap<(usize, usize), Region>,
    bulk_keys: Vec<(usize, usize)>,
}

impl State {
    fn new() -> Self {
        let file = OpenOptions::new()
            .write(true)
            .create(true)
            .truncate(true)
            .open("trace.txt")
            .ok();
        State {
            file,
            pending: String::with_capacity(65536),
            written: 0,
            versions: 0,
            steps: 0,
            last_line: 0,
            max_user_line: usize::MAX,
            done: false,
            no_region: 0,
            calls: Vec::new(),
            next_frame_id: 0,
            known: HashMap::new(),
            node_cache: HashMap::new(),
            prev_step: String::new(),
            regions: HashMap::new(),
            bulk_keys: Vec::new(),
        }
    }

    fn flush(&mut self) {
        if self.pending.is_empty() {
            return;
        }
        if let Some(ref mut f) = self.file {
            let _ = f.write_all(self.pending.as_bytes());
            let _ = f.flush();
        }
        self.written += self.pending.len();
        self.pending.clear();
    }

    fn printed(&self) -> u64 {
        if !self.done {
            let _ = ::std::io::stdout().flush();
        }
        let pos = unsafe { lseek(1, 0, 1) };
        if pos < 0 { 0 } else { pos as u64 }
    }

    fn finish(&mut self, how: &str, line: usize, why: &str) {
        if self.done {
            return;
        }
        let out = self.printed();
        self.done = true;
        self.pending.push_str("E\t");
        self.pending.push_str(how);
        self.pending.push('\t');
        self.pending.push_str(&line.to_string());
        self.pending.push('\t');
        self.pending.push_str(&out.to_string());
        self.pending.push('\t');
        self.pending.push_str(why);
        self.pending.push('\n');
        self.flush();
    }

    fn finish_overload(&mut self, line: usize, name: &str, kind: &str, count: usize, cap: usize, cause: &str) -> ! {
        let msg = format!("{}\x1f{}\x1f{}\x1f{}\x1f{}", name, kind, count, cap, cause);
        self.finish("overload", line, &msg);
        ::std::process::exit(0);
    }

    fn current_frame_id(&self) -> usize {
        self.calls.last().map(|c| c.id).unwrap_or(0)
    }

    pub fn emit_body(&mut self, body: String) -> usize {
        if let Some(&id) = self.node_cache.get(&body) {
            return id;
        }
        let id = self.versions;
        self.versions += 1;
        self.pending.push_str("N\t");
        self.pending.push_str(&id.to_string());
        self.pending.push_str("\t\t");
        self.pending.push_str(&body);
        self.pending.push('\n');
        self.node_cache.insert(body, id);
        id
    }

    pub fn emit_child<T: RpTrace + ?Sized>(&mut self, val: &T, depth: usize) -> usize {
        let mut body = String::new();
        val.rp_format(&mut body, depth, self);
        if body.is_empty() {
            body.push_str("unset\t0\t");
        }
        self.emit_body(body)
    }

    pub fn emit_char(&mut self, c: char) -> usize {
        let mut body = String::from("char\t1\t");
        put_char(&mut body, c);
        self.emit_body(body)
    }

    pub fn emit_str_lit(&mut self, s: &str) -> usize {
        let mut body = format!("str\t{}\t", s.chars().count());
        put_text(&mut body, s, MAX_TEXT);
        self.emit_body(body)
    }

    fn add_bulk_key(&mut self, key: (usize, usize)) {
        if !self.bulk_keys.contains(&key) {
            self.bulk_keys.push(key);
        }
    }

    fn remove_bulk_key(&mut self, key: (usize, usize)) {
        if let Some(pos) = self.bulk_keys.iter().position(|k| *k == key) {
            self.bulk_keys.swap_remove(pos);
        }
    }
}

fn with_state<R>(f: impl FnOnce(&mut State) -> R) -> R {
    let mut guard = STATE.lock().unwrap_or_else(|e| e.into_inner());
    let st = guard.get_or_insert_with(State::new);
    f(st)
}

extern "C" fn on_atexit() {
    if let Ok(mut guard) = STATE.try_lock() {
        if let Some(ref mut st) = *guard {
            let line = st.last_line;
            st.finish("ok", line, "");
        }
    }
}

pub struct MainGuard;
impl Drop for MainGuard {
    fn drop(&mut self) {
        if let Ok(mut guard) = STATE.try_lock() {
            if let Some(ref mut st) = *guard {
                let line = st.last_line;
                st.finish("ok", line, "");
            }
        }
    }
}

pub fn init_main(max_user_line: usize) -> MainGuard {
    with_state(|st| {
        st.max_user_line = max_user_line;
    });
    unsafe {
        atexit(on_atexit);
    }
    ::std::panic::set_hook(Box::new(|info| {
        let raw_msg = if let Some(s) = info.payload().downcast_ref::<&str>() {
            (*s).to_string()
        } else if let Some(s) = info.payload().downcast_ref::<String>() {
            s.clone()
        } else {
            String::from("panic")
        };
        let mut clean_msg = String::new();
        put_text(&mut clean_msg, &raw_msg, 200);
        if let Ok(mut guard) = STATE.try_lock() {
            let st = guard.get_or_insert_with(State::new);
            let loc_line = info.location().and_then(|loc| {
                let f = loc.file();
                let l = loc.line() as usize;
                if l > 0 && l <= st.max_user_line && (f.ends_with(".rs") && !f.contains("/rustc/")) {
                    Some(l)
                } else {
                    None
                }
            });
            let crash_line = loc_line.unwrap_or(st.last_line);
            st.finish("crash", crash_line, &clean_msg);
        }
    }));
    MainGuard
}

pub struct FrameGuard;
impl Drop for FrameGuard {
    fn drop(&mut self) {
        if let Ok(mut guard) = STATE.try_lock() {
            if let Some(ref mut st) = *guard {
                if let Some(frame) = st.calls.pop() {
                    st.known.retain(|(fid, _), _| *fid != frame.id);
                    let mut drop_keys = Vec::new();
                    for (k, g) in st.regions.iter() {
                        if g.owner_frame == frame.id {
                            drop_keys.push(*k);
                        }
                    }
                    for k in drop_keys {
                        st.regions.remove(&k);
                        st.remove_bulk_key(k);
                    }
                }
            }
        }
    }
}

pub fn enter(name: &'static str) -> FrameGuard {
    with_state(|st| {
        st.next_frame_id += 1;
        let id = st.next_frame_id;
        st.calls.push(CallFrame { name, id });
    });
    FrameGuard
}

pub struct StepCtx {
    line: usize,
    fault_line: usize,
    active: bool,
    var_ids: Vec<usize>,
    seen: Vec<String>,
}

pub fn begin_step(line: usize) -> StepCtx {
    let (active, fault_line) = with_state(|st| {
        if st.done {
            (false, line)
        } else {
            let fl = if st.last_line > 0 { st.last_line } else { line };
            (true, fl)
        }
    });
    StepCtx {
        line,
        fault_line,
        active,
        var_ids: Vec::new(),
        seen: Vec::new(),
    }
}

impl StepCtx {
    pub fn record<T: RpTrace + ?Sized>(&mut self, name: &str, val: &T) {
        if !self.active {
            return;
        }
        if self.seen.iter().any(|s| s == name) {
            return;
        }
        self.seen.push(name.to_string());
        let fault_line = self.fault_line;
        let vid = with_state(|st| {
            if st.done {
                return None;
            }
            let count = val.rp_count(0, st);
            if count >= MAX_ELEMENTS {
                let kind = val.rp_kind_name();
                let (cause, cap, final_count) = if let Some(key) = val.rp_region_key() {
                    if let Some(g) = st.regions.get(&key) {
                        if g.bulk {
                            (
                                if g.filled { "filled" } else { "used" },
                                g.len,
                                count.max(g.over_count),
                            )
                        } else {
                            ("grew", g.len.max(count), count)
                        }
                    } else {
                        ("grew", count, count)
                    }
                } else {
                    ("grew", count, count)
                };
                st.finish_overload(fault_line, name, kind, final_count, cap, cause);
            }
            let mut body = String::new();
            val.rp_format(&mut body, 0, st);
            if body.is_empty() {
                return None;
            }
            let fid = st.current_frame_id();
            let k = (fid, name.to_string());
            if let Some(&(old_id, ref old_body)) = st.known.get(&k) {
                if *old_body == body {
                    return Some(old_id);
                }
            }
            let id = st.versions;
            st.versions += 1;
            st.pending.push_str("N\t");
            st.pending.push_str(&id.to_string());
            st.pending.push('\t');
            st.pending.push_str(name);
            st.pending.push('\t');
            st.pending.push_str(&body);
            st.pending.push('\n');
            st.known.insert(k, (id, body));
            Some(id)
        });
        if let Some(id) = vid {
            self.var_ids.push(id);
        }
    }
}

pub fn end_step(ctx: StepCtx) {
    if !ctx.active {
        return;
    }
    with_state(|st| {
        if st.done {
            return;
        }
        st.last_line = ctx.line;
        let depth = st.calls.len();
        let start_call = depth.saturating_sub(6);
        let mut path = String::new();
        for (i, c) in st.calls[start_call..].iter().enumerate() {
            if i > 0 {
                path.push('>');
            }
            path.push_str(c.name);
        }
        let mut list = String::new();
        for (i, id) in ctx.var_ids.iter().enumerate() {
            if i > 0 {
                list.push(',');
            }
            list.push_str(&id.to_string());
        }
        let out = st.printed();
        let fid = st.current_frame_id();
        let step_line = format!("S\t{}\t{}\t{}\t{}\t{}\t{}\n", ctx.line, depth, out, path, list, fid);
        if step_line != st.prev_step {
            st.pending.push_str(&step_line);
            st.prev_step = step_line;
        }
        if st.pending.len() > (1 << 16) {
            st.flush();
        }
        st.steps += 1;
        if st.steps >= MAX_STEPS || st.written > MAX_TRACE {
            st.finish("limit", ctx.line, "");
            ::std::process::exit(0);
        }
    });
}

pub fn put_char(out: &mut String, c: char) {
    match c {
        '\n' => out.push_str("\\n"),
        '\t' => out.push_str("\\t"),
        '\0' => out.push_str("\\0"),
        c if (c as u32) < 32 || (c as u32) == 127 => out.push('?'),
        _ => out.push(c),
    }
}

pub fn put_text(out: &mut String, s: &str, most: usize) {
    let mut count = 0usize;
    let mut truncated = false;
    for c in s.chars() {
        if count >= most {
            truncated = true;
            break;
        }
        put_char(out, c);
        count += 1;
    }
    if truncated {
        out.push('…');
    }
}

fn sanitize_hint(s: &str) -> String {
    let mut out = String::with_capacity(s.len());
    for c in s.chars() {
        if matches!(c, '\t' | '\n' | '\r' | ';' | '=') || (c as u32) < 32 {
            out.push('?');
        } else {
            out.push(c);
        }
    }
    out
}

fn format_float(x: f64) -> String {
    if x.is_nan() {
        return String::from("NaN");
    }
    if x.is_infinite() {
        return if x.is_sign_negative() {
            String::from("-inf")
        } else {
            String::from("inf")
        };
    }
    if x == 0.0 {
        return String::from("0");
    }
    let abs = x.abs();
    if abs >= 1e-4 && abs < 1e6 {
        let exp = abs.log10().floor() as i32;
        let dec = (5 - exp).max(0) as usize;
        let s = format!("{:.*}", dec, x);
        if s.contains('.') {
            let t = s.trim_end_matches('0').trim_end_matches('.');
            t.to_string()
        } else {
            s
        }
    } else {
        let s = format!("{:.5e}", x);
        if let Some(pos) = s.find('e') {
            let mant = s[..pos].trim_end_matches('0').trim_end_matches('.');
            let exp_str = &s[pos + 1..];
            let exp_val: i32 = exp_str.parse().unwrap_or(0);
            if exp_val >= 0 {
                format!("{}e+{:02}", mant, exp_val)
            } else {
                format!("{}e-{:02}", mant, -exp_val)
            }
        } else {
            s
        }
    }
}

pub fn head(out: &mut String, kind: &str, n: usize) {
    out.push_str(kind);
    out.push('\t');
    out.push_str(&n.to_string());
    out.push('\t');
}

pub struct Wrap<T>(pub T);

pub trait RpPrimary {
    fn rp_visit(&self, name: &str, step: &mut StepCtx);
    fn rp_field_count(&self, depth: usize, st: &mut State) -> Option<usize>;
    fn rp_field_emit(&self, name: &str, depth: usize, st: &mut State, body: &mut String, n: &mut usize);
    fn rp_field_key(&self, depth: usize, out: &mut String);
}

impl<T: RpTrace + ?Sized> RpPrimary for &Wrap<&T> {
    fn rp_visit(&self, name: &str, step: &mut StepCtx) {
        step.record(name, self.0);
    }
    fn rp_field_count(&self, depth: usize, st: &mut State) -> Option<usize> {
        Some(self.0.rp_count(depth, st).max(1))
    }
    fn rp_field_emit(&self, name: &str, depth: usize, st: &mut State, body: &mut String, n: &mut usize) {
        if *n > 0 {
            body.push('\x1f');
        }
        *n += 1;
        body.push_str(name);
        body.push('\x1d');
        let id = st.emit_child(self.0, depth);
        body.push_str(&id.to_string());
    }
    fn rp_field_key(&self, depth: usize, out: &mut String) {
        self.0.rp_eq_key(depth, out);
    }
}

pub trait RpFallback {
    fn rp_visit(&self, _name: &str, _step: &mut StepCtx) {}
    fn rp_field_count(&self, _depth: usize, _st: &mut State) -> Option<usize> { None }
    fn rp_field_emit(&self, _name: &str, _depth: usize, _st: &mut State, _body: &mut String, _n: &mut usize) {}
    fn rp_field_key(&self, _depth: usize, _out: &mut String) {}
}

impl<T: ?Sized> RpFallback for Wrap<&T> {}

pub trait RpTrace {
    fn rp_count(&self, depth: usize, st: &mut State) -> usize;
    fn rp_format(&self, out: &mut String, depth: usize, st: &mut State);
    fn rp_kind_name(&self) -> &'static str { "unset" }
    fn rp_region_key(&self) -> Option<(usize, usize)> { None }
    fn rp_is_scalar_cell() -> bool where Self: Sized { false }
    fn rp_is_str_row() -> bool where Self: Sized { false }
    fn rp_as_str(&self) -> Option<&str> { None }
    fn rp_is_scalar_linear() -> bool where Self: Sized { false }
    fn rp_linear_len(&self) -> usize { 0 }
    fn rp_linear_active_width(&self, _st: &mut State) -> usize { 0 }
    fn rp_emit_linear_cells(&self, _limit: usize, _depth: usize, _st: &mut State, _out: &mut String) {}
    fn rp_is_bytewise() -> bool where Self: Sized { false }
    fn rp_raw_bytes(&self) -> Option<&[u8]> { None }
    fn rp_base_hint_text(&self) -> String { String::from("…") }
    fn rp_eq_key(&self, depth: usize, out: &mut String);
}

macro_rules! impl_int_trace {
    ($($t:ty),*) => {$(
        impl RpTrace for $t {
            fn rp_count(&self, _depth: usize, _st: &mut State) -> usize { 1 }
            fn rp_format(&self, out: &mut String, _depth: usize, _st: &mut State) {
                head(out, "int", 1);
                out.push_str(&self.to_string());
            }
            fn rp_kind_name(&self) -> &'static str { "int" }
            fn rp_is_scalar_cell() -> bool { true }
            fn rp_is_bytewise() -> bool { true }
            fn rp_raw_bytes(&self) -> Option<&[u8]> {
                Some(unsafe {
                    ::std::slice::from_raw_parts(self as *const $t as *const u8, ::std::mem::size_of::<$t>())
                })
            }
            fn rp_base_hint_text(&self) -> String {
                if *self == 0 { String::new() } else { sanitize_hint(&self.to_string()) }
            }
            fn rp_eq_key(&self, _depth: usize, out: &mut String) {
                out.push_str(&self.to_string());
            }
        }
    )*};
}
impl_int_trace!(i8, i16, i32, i64, i128, isize, u8, u16, u32, u64, u128, usize);

macro_rules! impl_float_trace {
    ($($t:ty),*) => {$(
        impl RpTrace for $t {
            fn rp_count(&self, _depth: usize, _st: &mut State) -> usize { 1 }
            fn rp_format(&self, out: &mut String, _depth: usize, _st: &mut State) {
                head(out, "float", 1);
                out.push_str(&format_float(*self as f64));
            }
            fn rp_kind_name(&self) -> &'static str { "float" }
            fn rp_is_scalar_cell() -> bool { true }
            fn rp_is_bytewise() -> bool { true }
            fn rp_raw_bytes(&self) -> Option<&[u8]> {
                Some(unsafe {
                    ::std::slice::from_raw_parts(self as *const $t as *const u8, ::std::mem::size_of::<$t>())
                })
            }
            fn rp_base_hint_text(&self) -> String {
                if *self == 0.0 { String::new() } else { sanitize_hint(&format_float(*self as f64)) }
            }
            fn rp_eq_key(&self, _depth: usize, out: &mut String) {
                out.push_str(&format_float(*self as f64));
            }
        }
    )*};
}
impl_float_trace!(f32, f64);

impl RpTrace for bool {
    fn rp_count(&self, _depth: usize, _st: &mut State) -> usize { 1 }
    fn rp_format(&self, out: &mut String, _depth: usize, _st: &mut State) {
        head(out, "bool", 1);
        out.push_str(if *self { "true" } else { "false" });
    }
    fn rp_kind_name(&self) -> &'static str { "bool" }
    fn rp_is_scalar_cell() -> bool { true }
    fn rp_is_bytewise() -> bool { true }
    fn rp_raw_bytes(&self) -> Option<&[u8]> {
        Some(unsafe { ::std::slice::from_raw_parts(self as *const bool as *const u8, 1) })
    }
    fn rp_base_hint_text(&self) -> String {
        if *self { String::from("true") } else { String::new() }
    }
    fn rp_eq_key(&self, _depth: usize, out: &mut String) {
        out.push_str(if *self { "true" } else { "false" });
    }
}

impl RpTrace for char {
    fn rp_count(&self, _depth: usize, _st: &mut State) -> usize { 1 }
    fn rp_format(&self, out: &mut String, _depth: usize, _st: &mut State) {
        head(out, "char", 1);
        put_char(out, *self);
    }
    fn rp_kind_name(&self) -> &'static str { "char" }
    fn rp_is_scalar_cell() -> bool { true }
    fn rp_is_bytewise() -> bool { true }
    fn rp_raw_bytes(&self) -> Option<&[u8]> {
        Some(unsafe { ::std::slice::from_raw_parts(self as *const char as *const u8, ::std::mem::size_of::<char>()) })
    }
    fn rp_base_hint_text(&self) -> String {
        if *self == '\0' {
            String::new()
        } else {
            let mut s = String::new();
            put_char(&mut s, *self);
            sanitize_hint(&s)
        }
    }
    fn rp_eq_key(&self, _depth: usize, out: &mut String) {
        put_char(out, *self);
    }
}

impl RpTrace for () {
    fn rp_count(&self, depth: usize, _st: &mut State) -> usize { if depth == 0 { 0 } else { 1 } }
    fn rp_format(&self, out: &mut String, _depth: usize, _st: &mut State) {
        head(out, "tuple", 0);
    }
    fn rp_kind_name(&self) -> &'static str { "tuple" }
    fn rp_base_hint_text(&self) -> String { String::new() }
    fn rp_eq_key(&self, _depth: usize, out: &mut String) { out.push_str("()"); }
}

impl RpTrace for str {
    fn rp_count(&self, depth: usize, _st: &mut State) -> usize {
        if depth == 0 { self.chars().count() } else { 1 }
    }
    fn rp_format(&self, out: &mut String, depth: usize, _st: &mut State) {
        head(out, "str", self.chars().count());
        put_text(out, self, if depth == 0 { MAX_ELEMENTS } else { MAX_TEXT });
    }
    fn rp_kind_name(&self) -> &'static str { "str" }
    fn rp_as_str(&self) -> Option<&str> { Some(self) }
    fn rp_base_hint_text(&self) -> String {
        if self.is_empty() { String::new() } else { String::from("…") }
    }
    fn rp_eq_key(&self, _depth: usize, out: &mut String) {
        out.push('"');
        out.push_str(self);
        out.push('"');
    }
}

impl RpTrace for String {
    fn rp_count(&self, depth: usize, st: &mut State) -> usize {
        self.as_str().rp_count(depth, st)
    }
    fn rp_format(&self, out: &mut String, depth: usize, st: &mut State) {
        self.as_str().rp_format(out, depth, st);
    }
    fn rp_kind_name(&self) -> &'static str { "str" }
    fn rp_is_str_row() -> bool { true }
    fn rp_as_str(&self) -> Option<&str> { Some(self.as_str()) }
    fn rp_base_hint_text(&self) -> String {
        if self.is_empty() { String::new() } else { String::from("…") }
    }
    fn rp_eq_key(&self, depth: usize, out: &mut String) {
        self.as_str().rp_eq_key(depth, out);
    }
}

impl<'a> RpTrace for &'a str {
    fn rp_count(&self, depth: usize, st: &mut State) -> usize {
        (*self).rp_count(depth, st)
    }
    fn rp_format(&self, out: &mut String, depth: usize, st: &mut State) {
        (*self).rp_format(out, depth, st);
    }
    fn rp_kind_name(&self) -> &'static str { "str" }
    fn rp_is_str_row() -> bool { true }
    fn rp_as_str(&self) -> Option<&str> { Some(*self) }
    fn rp_base_hint_text(&self) -> String { (*self).rp_base_hint_text() }
    fn rp_eq_key(&self, depth: usize, out: &mut String) { (*self).rp_eq_key(depth, out); }
}

impl<T: RpTrace> RpTrace for &T {
    fn rp_count(&self, depth: usize, st: &mut State) -> usize { (**self).rp_count(depth, st) }
    fn rp_format(&self, out: &mut String, depth: usize, st: &mut State) { (**self).rp_format(out, depth, st); }
    fn rp_kind_name(&self) -> &'static str { (**self).rp_kind_name() }
    fn rp_region_key(&self) -> Option<(usize, usize)> { (**self).rp_region_key() }
    fn rp_is_scalar_cell() -> bool { T::rp_is_scalar_cell() }
    fn rp_is_str_row() -> bool { T::rp_is_str_row() }
    fn rp_as_str(&self) -> Option<&str> { (**self).rp_as_str() }
    fn rp_is_scalar_linear() -> bool { T::rp_is_scalar_linear() }
    fn rp_linear_len(&self) -> usize { (**self).rp_linear_len() }
    fn rp_linear_active_width(&self, st: &mut State) -> usize { (**self).rp_linear_active_width(st) }
    fn rp_emit_linear_cells(&self, limit: usize, depth: usize, st: &mut State, out: &mut String) {
        (**self).rp_emit_linear_cells(limit, depth, st, out);
    }
    fn rp_base_hint_text(&self) -> String { (**self).rp_base_hint_text() }
    fn rp_eq_key(&self, depth: usize, out: &mut String) { (**self).rp_eq_key(depth, out); }
}

impl<T: RpTrace> RpTrace for &mut T {
    fn rp_count(&self, depth: usize, st: &mut State) -> usize { (**self).rp_count(depth, st) }
    fn rp_format(&self, out: &mut String, depth: usize, st: &mut State) { (**self).rp_format(out, depth, st); }
    fn rp_kind_name(&self) -> &'static str { (**self).rp_kind_name() }
    fn rp_region_key(&self) -> Option<(usize, usize)> { (**self).rp_region_key() }
    fn rp_is_scalar_cell() -> bool { T::rp_is_scalar_cell() }
    fn rp_is_str_row() -> bool { T::rp_is_str_row() }
    fn rp_as_str(&self) -> Option<&str> { (**self).rp_as_str() }
    fn rp_is_scalar_linear() -> bool { T::rp_is_scalar_linear() }
    fn rp_linear_len(&self) -> usize { (**self).rp_linear_len() }
    fn rp_linear_active_width(&self, st: &mut State) -> usize { (**self).rp_linear_active_width(st) }
    fn rp_emit_linear_cells(&self, limit: usize, depth: usize, st: &mut State, out: &mut String) {
        (**self).rp_emit_linear_cells(limit, depth, st, out);
    }
    fn rp_base_hint_text(&self) -> String { (**self).rp_base_hint_text() }
    fn rp_eq_key(&self, depth: usize, out: &mut String) { (**self).rp_eq_key(depth, out); }
}

impl<'a, T: RpTrace> RpTrace for &'a [T] {
    fn rp_count(&self, depth: usize, st: &mut State) -> usize { (*self).rp_count(depth, st) }
    fn rp_format(&self, out: &mut String, depth: usize, st: &mut State) { (*self).rp_format(out, depth, st); }
    fn rp_kind_name(&self) -> &'static str { (*self).rp_kind_name() }
    fn rp_region_key(&self) -> Option<(usize, usize)> { (*self).rp_region_key() }
    fn rp_is_scalar_linear() -> bool { T::rp_is_scalar_cell() }
    fn rp_linear_len(&self) -> usize { self.len() }
    fn rp_linear_active_width(&self, st: &mut State) -> usize { (*self).rp_linear_active_width(st) }
    fn rp_emit_linear_cells(&self, limit: usize, depth: usize, st: &mut State, out: &mut String) {
        (*self).rp_emit_linear_cells(limit, depth, st, out);
    }
    fn rp_raw_bytes(&self) -> Option<&[u8]> { (*self).rp_raw_bytes() }
    fn rp_base_hint_text(&self) -> String { (*self).rp_base_hint_text() }
    fn rp_eq_key(&self, depth: usize, out: &mut String) { (*self).rp_eq_key(depth, out); }
}

impl<'a, T: RpTrace> RpTrace for &'a mut [T] {
    fn rp_count(&self, depth: usize, st: &mut State) -> usize { (**self).rp_count(depth, st) }
    fn rp_format(&self, out: &mut String, depth: usize, st: &mut State) { (**self).rp_format(out, depth, st); }
    fn rp_kind_name(&self) -> &'static str { (**self).rp_kind_name() }
    fn rp_region_key(&self) -> Option<(usize, usize)> { (**self).rp_region_key() }
    fn rp_is_scalar_linear() -> bool { T::rp_is_scalar_cell() }
    fn rp_linear_len(&self) -> usize { self.len() }
    fn rp_linear_active_width(&self, st: &mut State) -> usize { (**self).rp_linear_active_width(st) }
    fn rp_emit_linear_cells(&self, limit: usize, depth: usize, st: &mut State, out: &mut String) {
        (**self).rp_emit_linear_cells(limit, depth, st, out);
    }
    fn rp_raw_bytes(&self) -> Option<&[u8]> { (**self).rp_raw_bytes() }
    fn rp_base_hint_text(&self) -> String { (**self).rp_base_hint_text() }
    fn rp_eq_key(&self, depth: usize, out: &mut String) { (**self).rp_eq_key(depth, out); }
}

impl<T: RpTrace + ?Sized> RpTrace for Box<T> {
    fn rp_count(&self, depth: usize, st: &mut State) -> usize { (**self).rp_count(depth, st) }
    fn rp_format(&self, out: &mut String, depth: usize, st: &mut State) { (**self).rp_format(out, depth, st); }
    fn rp_kind_name(&self) -> &'static str { (**self).rp_kind_name() }
    fn rp_region_key(&self) -> Option<(usize, usize)> { (**self).rp_region_key() }
    fn rp_base_hint_text(&self) -> String { (**self).rp_base_hint_text() }
    fn rp_eq_key(&self, depth: usize, out: &mut String) { (**self).rp_eq_key(depth, out); }
}

impl<T: RpTrace + ?Sized> RpTrace for ::std::rc::Rc<T> {
    fn rp_count(&self, depth: usize, st: &mut State) -> usize { (**self).rp_count(depth, st) }
    fn rp_format(&self, out: &mut String, depth: usize, st: &mut State) { (**self).rp_format(out, depth, st); }
    fn rp_kind_name(&self) -> &'static str { (**self).rp_kind_name() }
    fn rp_region_key(&self) -> Option<(usize, usize)> { (**self).rp_region_key() }
    fn rp_base_hint_text(&self) -> String { (**self).rp_base_hint_text() }
    fn rp_eq_key(&self, depth: usize, out: &mut String) { (**self).rp_eq_key(depth, out); }
}

impl<T: RpTrace + ?Sized> RpTrace for ::std::sync::Arc<T> {
    fn rp_count(&self, depth: usize, st: &mut State) -> usize { (**self).rp_count(depth, st) }
    fn rp_format(&self, out: &mut String, depth: usize, st: &mut State) { (**self).rp_format(out, depth, st); }
    fn rp_kind_name(&self) -> &'static str { (**self).rp_kind_name() }
    fn rp_region_key(&self) -> Option<(usize, usize)> { (**self).rp_region_key() }
    fn rp_base_hint_text(&self) -> String { (**self).rp_base_hint_text() }
    fn rp_eq_key(&self, depth: usize, out: &mut String) { (**self).rp_eq_key(depth, out); }
}

impl<T: RpTrace + ?Sized> RpTrace for ::std::cell::RefCell<T> {
    fn rp_count(&self, depth: usize, st: &mut State) -> usize {
        match self.try_borrow() {
            Ok(v) => (*v).rp_count(depth, st),
            Err(_) => 1,
        }
    }
    fn rp_format(&self, out: &mut String, depth: usize, st: &mut State) {
        match self.try_borrow() {
            Ok(v) => (*v).rp_format(out, depth, st),
            Err(_) => {
                head(out, "str", 10);
                out.push_str("<borrowed>");
            }
        }
    }
    fn rp_kind_name(&self) -> &'static str { "rec" }
    fn rp_eq_key(&self, depth: usize, out: &mut String) {
        match self.try_borrow() {
            Ok(v) => (*v).rp_eq_key(depth, out),
            Err(_) => out.push_str("<borrowed>"),
        }
    }
}

impl<T: RpTrace> RpTrace for ::std::collections::LinkedList<T> {
    fn rp_count(&self, depth: usize, st: &mut State) -> usize {
        if depth > MAX_DEPTH { return 1; }
        let mut tot = 0usize;
        for e in self.iter() {
            tot += e.rp_count(depth + 1, st).max(1);
            if tot >= MAX_ELEMENTS { return tot; }
        }
        tot
    }
    fn rp_format(&self, out: &mut String, depth: usize, st: &mut State) {
        if depth > MAX_DEPTH {
            head(out, "str", 1);
            out.push('…');
            return;
        }
        head(out, "seq", self.len());
        if !self.is_empty() {
            out.push('\x01');
            for (i, e) in self.iter().enumerate() {
                if i > 0 { out.push(','); }
                let id = st.emit_child(e, depth + 1);
                out.push_str(&id.to_string());
            }
        }
        out.push_str("\tlist=1");
    }
    fn rp_kind_name(&self) -> &'static str { "seq" }
    fn rp_eq_key(&self, depth: usize, out: &mut String) {
        out.push('L');
        for e in self.iter().take(16) {
            e.rp_eq_key(depth + 1, out);
            out.push(',');
        }
    }
}

impl<T: RpTrace> RpTrace for ::std::cmp::Reverse<T> {
    fn rp_count(&self, depth: usize, st: &mut State) -> usize { self.0.rp_count(depth, st) }
    fn rp_format(&self, out: &mut String, depth: usize, st: &mut State) { self.0.rp_format(out, depth, st); }
    fn rp_kind_name(&self) -> &'static str { self.0.rp_kind_name() }
    fn rp_is_scalar_cell() -> bool { T::rp_is_scalar_cell() }
    fn rp_base_hint_text(&self) -> String { self.0.rp_base_hint_text() }
    fn rp_eq_key(&self, depth: usize, out: &mut String) { self.0.rp_eq_key(depth, out); }
}

impl<T: RpTrace> RpTrace for Option<T> {
    fn rp_count(&self, depth: usize, st: &mut State) -> usize {
        match self {
            Some(v) => v.rp_count(depth, st),
            None => if depth == 0 { 0 } else { 1 },
        }
    }
    fn rp_format(&self, out: &mut String, depth: usize, st: &mut State) {
        match self {
            Some(v) => v.rp_format(out, depth, st),
            None => {
                if depth == 0 {
                    head(out, "unset", 0);
                } else {
                    head(out, "str", 4);
                    out.push_str("None");
                }
            }
        }
    }
    fn rp_kind_name(&self) -> &'static str {
        match self {
            Some(v) => v.rp_kind_name(),
            None => "unset",
        }
    }
    fn rp_base_hint_text(&self) -> String {
        match self {
            None => String::new(),
            Some(v) => v.rp_base_hint_text(),
        }
    }
    fn rp_eq_key(&self, depth: usize, out: &mut String) {
        match self {
            None => out.push_str("None"),
            Some(v) => {
                out.push_str("Some(");
                if depth < MAX_DEPTH {
                    v.rp_eq_key(depth + 1, out);
                }
                out.push(')');
            }
        }
    }
}

impl<T: RpTrace, E: RpTrace> RpTrace for Result<T, E> {
    fn rp_count(&self, depth: usize, st: &mut State) -> usize {
        if depth > MAX_DEPTH { return 1; }
        match self {
            Ok(v) => v.rp_count(depth + 1, st).max(1),
            Err(e) => e.rp_count(depth + 1, st).max(1),
        }
    }
    fn rp_format(&self, out: &mut String, depth: usize, st: &mut State) {
        if depth > MAX_DEPTH {
            head(out, "str", 1);
            out.push('…');
            return;
        }
        head(out, "rec", 1);
        out.push('\x01');
        match self {
            Ok(v) => {
                out.push_str("Ok\x1d");
                let id = st.emit_child(v, depth + 1);
                out.push_str(&id.to_string());
            }
            Err(e) => {
                out.push_str("Err\x1d");
                let id = st.emit_child(e, depth + 1);
                out.push_str(&id.to_string());
            }
        }
    }
    fn rp_kind_name(&self) -> &'static str { "rec" }
    fn rp_eq_key(&self, depth: usize, out: &mut String) {
        match self {
            Ok(v) => {
                out.push_str("Ok(");
                if depth < MAX_DEPTH { v.rp_eq_key(depth + 1, out); }
                out.push(')');
            }
            Err(e) => {
                out.push_str("Err(");
                if depth < MAX_DEPTH { e.rp_eq_key(depth + 1, out); }
                out.push(')');
            }
        }
    }
}

macro_rules! impl_tuple_trace {
    ($n:expr, $(($idx:tt, $T:ident)),+) => {
        impl<$($T: RpTrace),+> RpTrace for ($($T,)+) {
            fn rp_count(&self, depth: usize, st: &mut State) -> usize {
                if depth > MAX_DEPTH { return 1; }
                let mut tot = 0usize;
                $(
                    if tot < MAX_ELEMENTS {
                        tot += self.$idx.rp_count(depth + 1, st).max(1);
                    }
                )+
                tot.max(1)
            }
            #[allow(unused_assignments)]
            fn rp_format(&self, out: &mut String, depth: usize, st: &mut State) {
                if depth > MAX_DEPTH {
                    head(out, "str", 1);
                    out.push('…');
                    return;
                }
                head(out, "tuple", $n);
                out.push('\x01');
                let mut first = true;
                $(
                    if !first { out.push(','); }
                    first = false;
                    let id = st.emit_child(&self.$idx, depth + 1);
                    out.push_str(&id.to_string());
                )+
            }
            fn rp_kind_name(&self) -> &'static str { "tuple" }
            #[allow(unused_assignments)]
            fn rp_eq_key(&self, depth: usize, out: &mut String) {
                out.push('(');
                if depth < MAX_DEPTH {
                    let mut first = true;
                    $(
                        if !first { out.push(','); }
                        first = false;
                        self.$idx.rp_eq_key(depth + 1, out);
                    )+
                }
                out.push(')');
            }
        }
    };
}

impl_tuple_trace!(2, (0, A), (1, B));
impl_tuple_trace!(3, (0, A), (1, B), (2, C));
impl_tuple_trace!(4, (0, A), (1, B), (2, C), (3, D));
impl_tuple_trace!(5, (0, A), (1, B), (2, C), (3, D), (4, E));
impl_tuple_trace!(6, (0, A), (1, B), (2, C), (3, D), (4, E), (5, F));

fn elem_base_val<T: RpTrace>(elem: &T) -> BaseVal {
    if let Some(bytes) = elem.rp_raw_bytes() {
        BaseVal::Bytes(bytes.to_vec())
    } else {
        let mut key = String::new();
        elem.rp_eq_key(0, &mut key);
        BaseVal::Key(key)
    }
}

fn elem_matches_base<T: RpTrace>(elem: &T, base: &BaseVal) -> bool {
    match base {
        BaseVal::Bytes(b) => elem.rp_raw_bytes() == Some(b.as_slice()),
        BaseVal::Key(k) => {
            let mut cur = String::new();
            elem.rp_eq_key(0, &mut cur);
            cur == *k
        }
    }
}

fn scan_slice_range<T: RpTrace>(slice: &[T], g: &mut Region, lo: usize, hi: usize, mark_filled: bool) {
    if lo >= hi || g.active.len() > MAX_ELEMENTS {
        return;
    }
    let mut counted = g.active.len();
    let exact_cap = hi <= 4096;
    if T::rp_is_bytewise() {
        if let Some(BaseVal::Bytes(ref base_bytes)) = g.base {
            let stride = ::std::mem::size_of::<T>();
            if stride > 0 && base_bytes.len() == stride {
                let raw = unsafe {
                    ::std::slice::from_raw_parts(slice.as_ptr() as *const u8, slice.len() * stride)
                };
                const BLK: usize = 4096;
                let mut i = lo;
                while i < hi && (exact_cap || g.active.len() <= MAX_ELEMENTS) {
                    let k = BLK.min(hi - i);
                    let blk = &raw[i * stride..(i + k) * stride];
                    if k >= 2 && &blk[..stride] == base_bytes.as_slice() && &blk[..(k - 1) * stride] == &blk[stride..] {
                        i += k;
                        continue;
                    }
                    for j in 0..k {
                        if !(exact_cap || g.active.len() <= MAX_ELEMENTS) {
                            break;
                        }
                        let off = (i + j) * stride;
                        if &raw[off..off + stride] != base_bytes.as_slice() {
                            if g.active.len() <= MAX_ELEMENTS {
                                if g.active.insert(i + j) {
                                    counted += 1;
                                }
                            } else if !g.active.contains(&(i + j)) {
                                counted += 1;
                            }
                        }
                    }
                    i += k;
                }
                if counted > g.over_count && counted > MAX_ELEMENTS {
                    g.over_count = counted;
                }
                if mark_filled && g.active.len() > MAX_ELEMENTS {
                    g.filled = true;
                }
                return;
            }
        }
    }
    if let Some(ref base) = g.base {
        for i in lo..hi {
            if !(exact_cap || g.active.len() <= MAX_ELEMENTS) {
                break;
            }
            if !elem_matches_base(&slice[i], base) {
                if g.active.len() <= MAX_ELEMENTS {
                    if g.active.insert(i) {
                        counted += 1;
                    }
                } else if !g.active.contains(&i) {
                    counted += 1;
                }
            }
        }
    }
    if counted > g.over_count && counted > MAX_ELEMENTS {
        g.over_count = counted;
    }
    if mark_filled && g.active.len() > MAX_ELEMENTS {
        g.filled = true;
    }
}

fn pick_base_idx(n: usize, active: &BTreeSet<usize>) -> usize {
    let mut i = n - 1;
    while i > 0 && active.contains(&i) {
        i -= 1;
    }
    i
}

fn sync_slice_region<T: RpTrace>(slice: &[T], st: &mut State) -> Option<(usize, usize)> {
    if st.no_region > 0 {
        return None;
    }
    let elem_size = ::std::mem::size_of::<T>();
    let data_ptr = slice.as_ptr() as usize;
    let key = (data_ptr, elem_size);
    let n = slice.len();
    let cur_step = st.steps as isize;
    let owner_frame = st.current_frame_id();

    let already_synced = st.regions.get(&key).map_or(false, |g| g.synced == cur_step && g.len == n);
    if already_synced {
        return Some(key);
    }

    let mut reg = st.regions.remove(&key).unwrap_or(Region {
        len: 0,
        elem_size,
        data_ptr,
        bulk: false,
        filled: false,
        pending: false,
        active: BTreeSet::new(),
        base: None,
        base_text: String::new(),
        synced: -1,
        over_count: 0,
        owner_frame,
    });

    reg.data_ptr = data_ptr;
    reg.elem_size = elem_size;
    if n < reg.len {
        reg.active.retain(|&idx| idx < n);
        if n == 0 {
            let was_bulk = reg.bulk;
            reg = Region {
                len: 0,
                elem_size,
                data_ptr,
                bulk: false,
                filled: false,
                pending: false,
                active: BTreeSet::new(),
                base: None,
                base_text: String::new(),
                synced: cur_step,
                over_count: 0,
                owner_frame,
            };
            if was_bulk {
                st.remove_bulk_key(key);
            }
            st.regions.insert(key, reg);
            return Some(key);
        }
    }

    if !reg.bulk {
        if n >= reg.len && n - reg.len >= MAX_ELEMENTS {
            let old_len = reg.len;
            reg.bulk = true;
            for i in 0..old_len {
                if reg.active.len() > MAX_ELEMENTS {
                    break;
                }
                reg.active.insert(i);
            }
            let bidx = n - 1;
            reg.base = Some(elem_base_val(&slice[bidx]));
            reg.base_text = slice[bidx].rp_base_hint_text();
            scan_slice_range(slice, &mut reg, old_len, n, true);
            st.add_bulk_key(key);
        }
    } else if n > reg.len {
        if n - reg.len >= MAX_ELEMENTS {
            let old_len = reg.len;
            let saved_base = reg.base.take();
            reg.base = Some(elem_base_val(&slice[n - 1]));
            scan_slice_range(slice, &mut reg, old_len, n, true);
            if saved_base.is_some() {
                reg.base = saved_base;
            }
        } else {
            for i in reg.len..n {
                if reg.active.len() > MAX_ELEMENTS {
                    break;
                }
                reg.active.insert(i);
            }
        }
    }
    reg.len = n;
    if reg.bulk && reg.pending {
        reg.pending = false;
        if reg.base.is_none() && n > 0 {
            let bidx = pick_base_idx(n, &reg.active);
            reg.base = Some(elem_base_val(&slice[bidx]));
            reg.base_text = slice[bidx].rp_base_hint_text();
        }
        scan_slice_range(slice, &mut reg, 0, n, true);
    } else if reg.bulk && reg.base.is_some() {
        let budget = if T::rp_is_bytewise() {
            (RESCAN_BYTES / elem_size.max(1)).max(1)
        } else if T::rp_is_scalar_linear() {
            let elen = if n > 0 { slice[0].rp_linear_len() } else { 0 };
            (RESCAN_ITEMS / elen.max(1)).max(1)
        } else {
            RESCAN_ITEMS
        };
        let hi = n.min(budget);
        scan_slice_range(slice, &mut reg, 0, hi, true);
    }
    reg.synced = cur_step;
    st.regions.insert(key, reg);
    Some(key)
}

fn make_bulk_hint(g: &Region, dense: bool, m: usize) -> String {
    let mut h = format!("cap={};mode={}", g.len, if dense { "dense" } else { "sparse" });
    if !g.base_text.is_empty() {
        h.push_str(";base=");
        h.push_str(&g.base_text);
    }
    if dense && g.active.len() != m {
        h.push_str(";act=");
        let mut first = true;
        for &idx in g.active.iter() {
            if idx >= m {
                break;
            }
            if !first {
                h.push(',');
            }
            first = false;
            h.push_str(&idx.to_string());
        }
    }
    h
}

fn is_char_grid<T: RpTrace>(slice: &[T]) -> Option<usize> {
    if !T::rp_is_str_row() {
        return None;
    }
    let n = slice.len();
    if n < 2 || n >= MAX_ELEMENTS {
        return None;
    }
    let mut used = 0usize;
    for (i, item) in slice.iter().enumerate() {
        let s = item.rp_as_str()?;
        if !s.is_empty() {
            used = i + 1;
        }
    }
    if used < 2 {
        return None;
    }
    let w = slice[0].rp_as_str()?.chars().count();
    if w < 2 || w >= MAX_ELEMENTS {
        return None;
    }
    for item in slice[..used].iter() {
        if item.rp_as_str()?.chars().count() != w {
            return None;
        }
    }
    Some(used)
}

fn is_scalar_grid<T: RpTrace>(slice: &[T]) -> Option<(usize, usize)> {
    if !T::rp_is_scalar_linear() {
        return None;
    }
    let n = slice.len();
    if n < 2 || n >= MAX_ELEMENTS {
        return None;
    }
    let w = slice[0].rp_linear_len();
    if w == 0 || w >= MAX_ELEMENTS {
        return None;
    }
    for item in slice[1..].iter() {
        if item.rp_linear_len() != w {
            return None;
        }
    }
    Some((n, w))
}

fn slice_count<T: RpTrace>(slice: &[T], depth: usize, st: &mut State) -> usize {
    if depth > MAX_DEPTH {
        return 1;
    }
    if let Some(key) = sync_slice_region(slice, st) {
        let bulk_info = st.regions.get(&key).and_then(|g| {
            if g.bulk {
                Some((g.active.len(), g.over_count, g.active.iter().copied().collect::<Vec<_>>()))
            } else {
                None
            }
        });
        if let Some((act_len, over_count, act_idxs)) = bulk_info {
            if act_len >= MAX_ELEMENTS {
                return act_len.max(over_count);
            }
            let mut tot = 0usize;
            for idx in act_idxs {
                if idx < slice.len() {
                    tot += slice[idx].rp_count(depth + 1, st).max(1);
                    if tot >= MAX_ELEMENTS {
                        return tot;
                    }
                }
            }
            return tot;
        }
    }
    if let Some(used) = is_char_grid(slice) {
        let w = slice[0].rp_as_str().map(|s| s.chars().count()).unwrap_or(0);
        return used * w;
    }
    if let Some((n, w)) = is_scalar_grid(slice) {
        return n * w;
    }
    let base_n = slice.len();
    if T::rp_is_scalar_cell() {
        return base_n;
    }
    if base_n >= MAX_ELEMENTS {
        return base_n;
    }
    let mut tot = 0usize;
    for item in slice.iter() {
        tot += item.rp_count(depth + 1, st).max(1);
        if tot >= MAX_ELEMENTS {
            return tot.max(base_n);
        }
    }
    tot
}

fn slice_format<T: RpTrace>(slice: &[T], out: &mut String, depth: usize, st: &mut State) {
    if depth > MAX_DEPTH {
        head(out, "str", 1);
        out.push('…');
        return;
    }
    if let Some(key) = sync_slice_region(slice, st) {
        let bulk_snap = st.regions.get(&key).and_then(|g| {
            if g.bulk {
                let m = g.active.iter().next_back().map(|&x| x + 1).unwrap_or(0);
                let dense = m < MAX_ELEMENTS;
                let hint = make_bulk_hint(g, dense, m);
                let idxs: Vec<usize> = g.active.iter().copied().collect();
                Some((m, dense, hint, idxs))
            } else {
                None
            }
        });
        if let Some((m, dense, hint, idxs)) = bulk_snap {
            if !dense {
                head(out, "map", idxs.len());
                if !idxs.is_empty() {
                    out.push('\x01');
                    for (i, idx) in idxs.iter().enumerate() {
                        if i > 0 {
                            out.push('\x1f');
                        }
                        let kid = st.emit_body(format!("int\t1\t{}", idx));
                        let vid = st.emit_child(&slice[*idx], depth + 1);
                        out.push_str(&kid.to_string());
                        out.push('\x1d');
                        out.push_str(&vid.to_string());
                    }
                }
                out.push('\t');
                out.push_str(&hint);
                return;
            }
            if T::rp_is_scalar_linear() && m > 0 {
                let mut cols = 0usize;
                for i in 0..m {
                    let rw = slice[i].rp_linear_active_width(st);
                    if rw > cols {
                        cols = rw;
                    }
                }
                let mut ok = cols > 0 && m * cols < MAX_ELEMENTS;
                if ok {
                    for i in 0..m {
                        if slice[i].rp_linear_len() < cols {
                            ok = false;
                            break;
                        }
                    }
                }
                if ok {
                    head(out, "grid", m);
                    out.push('\x01');
                    for i in 0..m {
                        if i > 0 {
                            out.push('\x1e');
                        }
                        slice[i].rp_emit_linear_cells(cols, depth + 1, st, out);
                    }
                    out.push('\t');
                    out.push_str(&hint);
                    return;
                }
            }
            head(out, "seq", m);
            if m > 0 {
                out.push('\x01');
                for i in 0..m {
                    if i > 0 {
                        out.push(',');
                    }
                    let cid = st.emit_child(&slice[i], depth + 1);
                    out.push_str(&cid.to_string());
                }
            }
            out.push('\t');
            out.push_str(&hint);
            return;
        }
    }
    if let Some(used) = is_char_grid(slice) {
        head(out, "grid", used);
        out.push('\x01');
        for i in 0..used {
            if i > 0 {
                out.push('\x1e');
            }
            if let Some(s) = slice[i].rp_as_str() {
                for (j, ch) in s.chars().enumerate() {
                    if j > 0 {
                        out.push(',');
                    }
                    let cid = st.emit_char(ch);
                    out.push_str(&cid.to_string());
                }
            }
        }
        return;
    }
    if let Some((rows, cols)) = is_scalar_grid(slice) {
        head(out, "grid", rows);
        out.push('\x01');
        for i in 0..rows {
            if i > 0 {
                out.push('\x1e');
            }
            slice[i].rp_emit_linear_cells(cols, depth + 1, st, out);
        }
        return;
    }
    head(out, "seq", slice.len());
    if !slice.is_empty() {
        out.push('\x01');
        for (i, item) in slice.iter().enumerate() {
            if i > 0 {
                out.push(',');
            }
            let cid = st.emit_child(item, depth + 1);
            out.push_str(&cid.to_string());
        }
    }
}

fn slice_kind_name<T: RpTrace>(slice: &[T]) -> &'static str {
    if is_char_grid(slice).is_some() || is_scalar_grid(slice).is_some() {
        "grid"
    } else {
        "seq"
    }
}

fn slice_active_width<T: RpTrace>(slice: &[T], st: &mut State) -> usize {
    if let Some(key) = sync_slice_region(slice, st) {
        if let Some(g) = st.regions.get(&key) {
            if g.bulk {
                return g.active.iter().next_back().map(|&x| x + 1).unwrap_or(0);
            }
        }
    }
    slice.len()
}

fn slice_emit_cells<T: RpTrace>(slice: &[T], limit: usize, depth: usize, st: &mut State, out: &mut String) {
    for j in 0..limit {
        if j > 0 {
            out.push(',');
        }
        let cid = st.emit_child(&slice[j], depth);
        out.push_str(&cid.to_string());
    }
}

fn slice_raw_bytes<T: RpTrace>(slice: &[T]) -> Option<&[u8]> {
    if T::rp_is_bytewise() {
        Some(unsafe {
            ::std::slice::from_raw_parts(
                slice.as_ptr() as *const u8,
                slice.len() * ::std::mem::size_of::<T>(),
            )
        })
    } else {
        None
    }
}

fn slice_base_hint<T: RpTrace>(slice: &[T]) -> String {
    if slice.is_empty() {
        return String::new();
    }
    if let Some(raw) = slice_raw_bytes(slice) {
        if raw.iter().all(|&b| b == 0) {
            return String::new();
        }
    }
    String::from("…")
}

fn slice_eq_key<T: RpTrace>(slice: &[T], depth: usize, out: &mut String) {
    out.push('[');
    if depth < MAX_DEPTH {
        for (i, item) in slice.iter().enumerate() {
            if i > 0 {
                out.push(',');
            }
            item.rp_eq_key(depth + 1, out);
        }
    }
    out.push(']');
}

impl<T: RpTrace> RpTrace for [T] {
    fn rp_count(&self, depth: usize, st: &mut State) -> usize { slice_count(self, depth, st) }
    fn rp_format(&self, out: &mut String, depth: usize, st: &mut State) { slice_format(self, out, depth, st); }
    fn rp_kind_name(&self) -> &'static str { slice_kind_name(self) }
    fn rp_region_key(&self) -> Option<(usize, usize)> { Some((self.as_ptr() as usize, ::std::mem::size_of::<T>())) }
    fn rp_linear_len(&self) -> usize { self.len() }
    fn rp_linear_active_width(&self, st: &mut State) -> usize { slice_active_width(self, st) }
    fn rp_emit_linear_cells(&self, limit: usize, depth: usize, st: &mut State, out: &mut String) {
        slice_emit_cells(self, limit, depth, st, out);
    }
    fn rp_raw_bytes(&self) -> Option<&[u8]> { slice_raw_bytes(self) }
    fn rp_base_hint_text(&self) -> String { slice_base_hint(self) }
    fn rp_eq_key(&self, depth: usize, out: &mut String) { slice_eq_key(self, depth, out); }
}

impl<T: RpTrace> RpTrace for Vec<T> {
    fn rp_count(&self, depth: usize, st: &mut State) -> usize { slice_count(self.as_slice(), depth, st) }
    fn rp_format(&self, out: &mut String, depth: usize, st: &mut State) { slice_format(self.as_slice(), out, depth, st); }
    fn rp_kind_name(&self) -> &'static str { slice_kind_name(self.as_slice()) }
    fn rp_region_key(&self) -> Option<(usize, usize)> { Some((self.as_ptr() as usize, ::std::mem::size_of::<T>())) }
    fn rp_is_scalar_linear() -> bool { T::rp_is_scalar_cell() }
    fn rp_linear_len(&self) -> usize { self.len() }
    fn rp_linear_active_width(&self, st: &mut State) -> usize { slice_active_width(self.as_slice(), st) }
    fn rp_emit_linear_cells(&self, limit: usize, depth: usize, st: &mut State, out: &mut String) {
        slice_emit_cells(self.as_slice(), limit, depth, st, out);
    }
    fn rp_raw_bytes(&self) -> Option<&[u8]> { slice_raw_bytes(self.as_slice()) }
    fn rp_base_hint_text(&self) -> String { slice_base_hint(self.as_slice()) }
    fn rp_eq_key(&self, depth: usize, out: &mut String) { slice_eq_key(self.as_slice(), depth, out); }
}

impl<T: RpTrace, const N: usize> RpTrace for [T; N] {
    fn rp_count(&self, depth: usize, st: &mut State) -> usize { slice_count(self.as_slice(), depth, st) }
    fn rp_format(&self, out: &mut String, depth: usize, st: &mut State) { slice_format(self.as_slice(), out, depth, st); }
    fn rp_kind_name(&self) -> &'static str { slice_kind_name(self.as_slice()) }
    fn rp_region_key(&self) -> Option<(usize, usize)> { Some((self.as_ptr() as usize, ::std::mem::size_of::<T>())) }
    fn rp_is_scalar_linear() -> bool { T::rp_is_scalar_cell() }
    fn rp_linear_len(&self) -> usize { N }
    fn rp_linear_active_width(&self, st: &mut State) -> usize { slice_active_width(self.as_slice(), st) }
    fn rp_emit_linear_cells(&self, limit: usize, depth: usize, st: &mut State, out: &mut String) {
        slice_emit_cells(self.as_slice(), limit, depth, st, out);
    }
    fn rp_raw_bytes(&self) -> Option<&[u8]> { slice_raw_bytes(self.as_slice()) }
    fn rp_base_hint_text(&self) -> String { slice_base_hint(self.as_slice()) }
    fn rp_eq_key(&self, depth: usize, out: &mut String) { slice_eq_key(self.as_slice(), depth, out); }
}

impl<T: RpTrace> RpTrace for VecDeque<T> {
    fn rp_count(&self, depth: usize, st: &mut State) -> usize {
        if depth > MAX_DEPTH { return 1; }
        let base_n = self.len();
        if base_n >= MAX_ELEMENTS { return base_n; }
        let mut tot = 0usize;
        for item in self.iter() {
            tot += item.rp_count(depth + 1, st).max(1);
            if tot >= MAX_ELEMENTS { return tot.max(base_n); }
        }
        tot
    }
    fn rp_format(&self, out: &mut String, depth: usize, st: &mut State) {
        if depth > MAX_DEPTH {
            head(out, "str", 1);
            out.push('…');
            return;
        }
        head(out, "queue", self.len());
        if !self.is_empty() {
            out.push('\x01');
            for (i, item) in self.iter().enumerate() {
                if i > 0 { out.push(','); }
                let cid = st.emit_child(item, depth + 1);
                out.push_str(&cid.to_string());
            }
        }
    }
    fn rp_kind_name(&self) -> &'static str { "queue" }
    fn rp_base_hint_text(&self) -> String { if self.is_empty() { String::new() } else { String::from("…") } }
    fn rp_eq_key(&self, depth: usize, out: &mut String) {
        out.push_str("dq[");
        if depth < MAX_DEPTH {
            for (i, item) in self.iter().enumerate() {
                if i > 0 { out.push(','); }
                item.rp_eq_key(depth + 1, out);
            }
        }
        out.push(']');
    }
}

impl<T: RpTrace> RpTrace for BinaryHeap<T> {
    fn rp_count(&self, depth: usize, st: &mut State) -> usize {
        if depth > MAX_DEPTH { return 1; }
        let base_n = self.len();
        if base_n >= MAX_ELEMENTS { return base_n; }
        let mut tot = 0usize;
        for item in self.as_slice().iter() {
            tot += item.rp_count(depth + 1, st).max(1);
            if tot >= MAX_ELEMENTS { return tot.max(base_n); }
        }
        tot
    }
    fn rp_format(&self, out: &mut String, depth: usize, st: &mut State) {
        if depth > MAX_DEPTH {
            head(out, "str", 1);
            out.push('…');
            return;
        }
        let s = self.as_slice();
        head(out, "heap", s.len());
        if !s.is_empty() {
            out.push('\x01');
            for (i, item) in s.iter().enumerate() {
                if i > 0 { out.push(','); }
                let cid = st.emit_child(item, depth + 1);
                out.push_str(&cid.to_string());
            }
        }
    }
    fn rp_kind_name(&self) -> &'static str { "heap" }
    fn rp_base_hint_text(&self) -> String { if self.is_empty() { String::new() } else { String::from("…") } }
    fn rp_eq_key(&self, depth: usize, out: &mut String) {
        out.push_str("hp[");
        if depth < MAX_DEPTH {
            for (i, item) in self.as_slice().iter().enumerate() {
                if i > 0 { out.push(','); }
                item.rp_eq_key(depth + 1, out);
            }
        }
        out.push(']');
    }
}

impl<T: RpTrace> RpTrace for BTreeSet<T> {
    fn rp_count(&self, depth: usize, st: &mut State) -> usize {
        if depth > MAX_DEPTH { return 1; }
        let base_n = self.len();
        if base_n >= MAX_ELEMENTS { return base_n; }
        st.no_region += 1;
        let mut tot = 0usize;
        for item in self.iter() {
            tot += item.rp_count(depth + 1, st).max(1);
            if tot >= MAX_ELEMENTS {
                st.no_region -= 1;
                return tot.max(base_n);
            }
        }
        st.no_region -= 1;
        tot
    }
    fn rp_format(&self, out: &mut String, depth: usize, st: &mut State) {
        if depth > MAX_DEPTH {
            head(out, "str", 1);
            out.push('…');
            return;
        }
        head(out, "set", self.len());
        if !self.is_empty() {
            out.push('\x01');
            st.no_region += 1;
            for (i, item) in self.iter().enumerate() {
                if i > 0 { out.push(','); }
                let cid = st.emit_child(item, depth + 1);
                out.push_str(&cid.to_string());
            }
            st.no_region -= 1;
        }
    }
    fn rp_kind_name(&self) -> &'static str { "set" }
    fn rp_base_hint_text(&self) -> String { if self.is_empty() { String::new() } else { String::from("…") } }
    fn rp_eq_key(&self, depth: usize, out: &mut String) {
        out.push('{');
        if depth < MAX_DEPTH {
            for (i, item) in self.iter().enumerate() {
                if i > 0 { out.push(','); }
                item.rp_eq_key(depth + 1, out);
            }
        }
        out.push('}');
    }
}

impl<T: RpTrace, S> RpTrace for HashSet<T, S> {
    fn rp_count(&self, depth: usize, st: &mut State) -> usize {
        if depth > MAX_DEPTH { return 1; }
        let base_n = self.len();
        if base_n >= MAX_ELEMENTS { return base_n; }
        st.no_region += 1;
        let mut tot = 0usize;
        for item in self.iter() {
            tot += item.rp_count(depth + 1, st).max(1);
            if tot >= MAX_ELEMENTS {
                st.no_region -= 1;
                return tot.max(base_n);
            }
        }
        st.no_region -= 1;
        tot
    }
    fn rp_format(&self, out: &mut String, depth: usize, st: &mut State) {
        if depth > MAX_DEPTH {
            head(out, "str", 1);
            out.push('…');
            return;
        }
        head(out, "set", self.len());
        if !self.is_empty() {
            let mut items: Vec<(String, &T)> = self
                .iter()
                .map(|x| {
                    let mut k = String::new();
                    x.rp_eq_key(0, &mut k);
                    (k, x)
                })
                .collect();
            items.sort_by(|a, b| a.0.cmp(&b.0));
            out.push('\x01');
            st.no_region += 1;
            for (i, (_, item)) in items.iter().enumerate() {
                if i > 0 { out.push(','); }
                let cid = st.emit_child(*item, depth + 1);
                out.push_str(&cid.to_string());
            }
            st.no_region -= 1;
        }
    }
    fn rp_kind_name(&self) -> &'static str { "set" }
    fn rp_base_hint_text(&self) -> String { if self.is_empty() { String::new() } else { String::from("…") } }
    fn rp_eq_key(&self, depth: usize, out: &mut String) {
        out.push('{');
        if depth < MAX_DEPTH {
            let mut ks: Vec<String> = self
                .iter()
                .map(|x| {
                    let mut k = String::new();
                    x.rp_eq_key(depth + 1, &mut k);
                    k
                })
                .collect();
            ks.sort();
            for (i, k) in ks.iter().enumerate() {
                if i > 0 { out.push(','); }
                out.push_str(k);
            }
        }
        out.push('}');
    }
}

impl<K: RpTrace, V: RpTrace> RpTrace for BTreeMap<K, V> {
    fn rp_count(&self, depth: usize, st: &mut State) -> usize {
        if depth > MAX_DEPTH { return 1; }
        let base_n = self.len();
        if base_n >= MAX_ELEMENTS { return base_n; }
        let mut tot = 0usize;
        for (k, v) in self.iter() {
            st.no_region += 1;
            let ek = k.rp_count(depth + 1, st).max(1);
            st.no_region -= 1;
            let ev = v.rp_count(depth + 1, st).max(1);
            tot += ek + ev - 1;
            if tot >= MAX_ELEMENTS { return tot.max(base_n); }
        }
        tot
    }
    fn rp_format(&self, out: &mut String, depth: usize, st: &mut State) {
        if depth > MAX_DEPTH {
            head(out, "str", 1);
            out.push('…');
            return;
        }
        head(out, "map", self.len());
        if !self.is_empty() {
            out.push('\x01');
            for (i, (k, v)) in self.iter().enumerate() {
                if i > 0 { out.push('\x1f'); }
                st.no_region += 1;
                let kid = st.emit_child(k, depth + 1);
                st.no_region -= 1;
                let vid = st.emit_child(v, depth + 1);
                out.push_str(&kid.to_string());
                out.push('\x1d');
                out.push_str(&vid.to_string());
            }
        }
    }
    fn rp_kind_name(&self) -> &'static str { "map" }
    fn rp_base_hint_text(&self) -> String { if self.is_empty() { String::new() } else { String::from("…") } }
    fn rp_eq_key(&self, depth: usize, out: &mut String) {
        out.push('{');
        if depth < MAX_DEPTH {
            for (i, (k, v)) in self.iter().enumerate() {
                if i > 0 { out.push(','); }
                k.rp_eq_key(depth + 1, out);
                out.push(':');
                v.rp_eq_key(depth + 1, out);
            }
        }
        out.push('}');
    }
}

impl<K: RpTrace, V: RpTrace, S> RpTrace for HashMap<K, V, S> {
    fn rp_count(&self, depth: usize, st: &mut State) -> usize {
        if depth > MAX_DEPTH { return 1; }
        let base_n = self.len();
        if base_n >= MAX_ELEMENTS { return base_n; }
        let mut tot = 0usize;
        for (k, v) in self.iter() {
            st.no_region += 1;
            let ek = k.rp_count(depth + 1, st).max(1);
            st.no_region -= 1;
            let ev = v.rp_count(depth + 1, st).max(1);
            tot += ek + ev - 1;
            if tot >= MAX_ELEMENTS { return tot.max(base_n); }
        }
        tot
    }
    fn rp_format(&self, out: &mut String, depth: usize, st: &mut State) {
        if depth > MAX_DEPTH {
            head(out, "str", 1);
            out.push('…');
            return;
        }
        head(out, "map", self.len());
        if !self.is_empty() {
            let mut entries: Vec<(String, &K, &V)> = self
                .iter()
                .map(|(k, v)| {
                    let mut ks = String::new();
                    k.rp_eq_key(0, &mut ks);
                    (ks, k, v)
                })
                .collect();
            entries.sort_by(|a, b| a.0.cmp(&b.0));
            out.push('\x01');
            for (i, (_, k, v)) in entries.iter().enumerate() {
                if i > 0 { out.push('\x1f'); }
                st.no_region += 1;
                let kid = st.emit_child(*k, depth + 1);
                st.no_region -= 1;
                let vid = st.emit_child(*v, depth + 1);
                out.push_str(&kid.to_string());
                out.push('\x1d');
                out.push_str(&vid.to_string());
            }
        }
    }
    fn rp_kind_name(&self) -> &'static str { "map" }
    fn rp_base_hint_text(&self) -> String { if self.is_empty() { String::new() } else { String::from("…") } }
    fn rp_eq_key(&self, depth: usize, out: &mut String) {
        out.push('{');
        if depth < MAX_DEPTH {
            let mut ks: Vec<String> = self
                .iter()
                .map(|(k, v)| {
                    let mut s = String::new();
                    k.rp_eq_key(depth + 1, &mut s);
                    s.push(':');
                    v.rp_eq_key(depth + 1, &mut s);
                    s
                })
                .collect();
            ks.sort();
            for (i, s) in ks.iter().enumerate() {
                if i > 0 { out.push(','); }
                out.push_str(s);
            }
        }
        out.push('}');
    }
}

pub fn touch_raw(data_ptr: usize, elem_size: usize, len: usize, idx: usize) {
    if idx >= len || len == 0 {
        return;
    }
    with_state(|st| {
        if st.done || st.no_region > 0 {
            return;
        }
        let key = (data_ptr, elem_size);
        if let Some(g) = st.regions.get_mut(&key) {
            if g.bulk && idx < g.len && g.active.len() <= MAX_ELEMENTS {
                g.active.insert(idx);
            }
            return;
        }
        if elem_size > 0 {
            for i in 0..st.bulk_keys.len() {
                let bk = st.bulk_keys[i];
                if bk.1 != elem_size {
                    continue;
                }
                if let Some(g) = st.regions.get_mut(&bk) {
                    if !g.bulk || g.len == 0 {
                        continue;
                    }
                    let lo = g.data_ptr;
                    let hi = lo.saturating_add(g.len.saturating_mul(elem_size));
                    if data_ptr >= lo && data_ptr < hi && (data_ptr - lo) % elem_size == 0 {
                        let pos = (data_ptr - lo) / elem_size + idx;
                        if pos < g.len && g.active.len() <= MAX_ELEMENTS {
                            g.active.insert(pos);
                        }
                        return;
                    }
                }
            }
        }
        if len >= MAX_ELEMENTS {
            let owner_frame = st.current_frame_id();
            let mut active = BTreeSet::new();
            active.insert(idx);
            st.regions.insert(
                key,
                Region {
                    len,
                    elem_size,
                    data_ptr,
                    bulk: true,
                    filled: false,
                    pending: true,
                    active,
                    base: None,
                    base_text: String::new(),
                    synced: -1,
                    over_count: 0,
                    owner_frame,
                },
            );
            st.add_bulk_key(key);
        }
    });
}

pub trait RpBorrow {
    fn rp_borrow(&self) -> &Self { self }
}
impl<T: ?Sized> RpBorrow for T {}

pub trait RpBorrowMut {
    fn rp_borrow_mut(&mut self) -> &mut Self { self }
}
impl<T: ?Sized> RpBorrowMut for T {}

pub struct SubR<T>(pub T);

pub trait RpSubRPrim<'a> {
    type Elem;
    #[track_caller]
    fn rp_do<I: SliceIndex<[Self::Elem]> + 'static>(&self, i: I) -> &'a I::Output;
}

pub trait RpSubRFallback<'a> {
    type Container: ?Sized;
    #[track_caller]
    fn rp_do<I>(&self, i: I) -> &'a <Self::Container as Index<I>>::Output
    where
        Self::Container: Index<I>;
}

impl<'a, C: ?Sized + 'a> RpSubRFallback<'a> for SubR<&'a C> {
    type Container = C;
    #[track_caller]
    fn rp_do<I>(&self, i: I) -> &'a C::Output
    where
        C: Index<I>,
    {
        Index::index(self.0, i)
    }
}

macro_rules! impl_sub_r_prim {
    ($($ty:ty => ($len:expr, $slice:expr)),* $(,)?) => {$(
        impl<'a, T: 'a> RpSubRPrim<'a> for &SubR<$ty> {
            type Elem = T;
            #[track_caller]
            fn rp_do<I: SliceIndex<[T]> + 'static>(&self, i: I) -> &'a I::Output {
                let s: &'a [T] = $slice(self.0);
                if let Some(&u) = (&i as &dyn Any).downcast_ref::<usize>() {
                    touch_raw(s.as_ptr() as usize, ::std::mem::size_of::<T>(), $len(s), u);
                }
                &s[i]
            }
        }
    )*};
}

impl_sub_r_prim!(
    &'a Vec<T> => (|s: &[T]| s.len(), |v: &'a Vec<T>| v.as_slice()),
    &'a [T] => (|s: &[T]| s.len(), |v: &'a [T]| v),
);

impl<'a, T: 'a, const N: usize> RpSubRPrim<'a> for &SubR<&'a [T; N]> {
    type Elem = T;
    #[track_caller]
    fn rp_do<I: SliceIndex<[T]> + 'static>(&self, i: I) -> &'a I::Output {
        let s: &'a [T] = self.0.as_slice();
        if let Some(&u) = (&i as &dyn Any).downcast_ref::<usize>() {
            touch_raw(s.as_ptr() as usize, ::std::mem::size_of::<T>(), N, u);
        }
        &s[i]
    }
}

impl<'a, 'b, T: 'a> RpSubRPrim<'a> for &SubR<&'a &'b [T]> {
    type Elem = T;
    #[track_caller]
    fn rp_do<I: SliceIndex<[T]> + 'static>(&self, i: I) -> &'a I::Output {
        let s: &'a [T] = &**self.0;
        if let Some(&u) = (&i as &dyn Any).downcast_ref::<usize>() {
            touch_raw(s.as_ptr() as usize, ::std::mem::size_of::<T>(), s.len(), u);
        }
        &s[i]
    }
}

impl<'a, 'b, T: 'a> RpSubRPrim<'a> for &SubR<&'a &'b mut [T]> {
    type Elem = T;
    #[track_caller]
    fn rp_do<I: SliceIndex<[T]> + 'static>(&self, i: I) -> &'a I::Output {
        let s: &'a [T] = &**self.0;
        if let Some(&u) = (&i as &dyn Any).downcast_ref::<usize>() {
            touch_raw(s.as_ptr() as usize, ::std::mem::size_of::<T>(), s.len(), u);
        }
        &s[i]
    }
}

impl<'a, 'b, T: 'a> RpSubRPrim<'a> for &SubR<&'a &'b Vec<T>> {
    type Elem = T;
    #[track_caller]
    fn rp_do<I: SliceIndex<[T]> + 'static>(&self, i: I) -> &'a I::Output {
        let s: &'a [T] = self.0.as_slice();
        if let Some(&u) = (&i as &dyn Any).downcast_ref::<usize>() {
            touch_raw(s.as_ptr() as usize, ::std::mem::size_of::<T>(), s.len(), u);
        }
        &s[i]
    }
}

impl<'a, 'b, T: 'a> RpSubRPrim<'a> for &SubR<&'a &'b mut Vec<T>> {
    type Elem = T;
    #[track_caller]
    fn rp_do<I: SliceIndex<[T]> + 'static>(&self, i: I) -> &'a I::Output {
        let s: &'a [T] = self.0.as_slice();
        if let Some(&u) = (&i as &dyn Any).downcast_ref::<usize>() {
            touch_raw(s.as_ptr() as usize, ::std::mem::size_of::<T>(), s.len(), u);
        }
        &s[i]
    }
}

impl<'a, 'b, T: 'a, const N: usize> RpSubRPrim<'a> for &SubR<&'a &'b [T; N]> {
    type Elem = T;
    #[track_caller]
    fn rp_do<I: SliceIndex<[T]> + 'static>(&self, i: I) -> &'a I::Output {
        let s: &'a [T] = self.0.as_slice();
        if let Some(&u) = (&i as &dyn Any).downcast_ref::<usize>() {
            touch_raw(s.as_ptr() as usize, ::std::mem::size_of::<T>(), N, u);
        }
        &s[i]
    }
}

impl<'a, 'b, T: 'a, const N: usize> RpSubRPrim<'a> for &SubR<&'a &'b mut [T; N]> {
    type Elem = T;
    #[track_caller]
    fn rp_do<I: SliceIndex<[T]> + 'static>(&self, i: I) -> &'a I::Output {
        let s: &'a [T] = self.0.as_slice();
        if let Some(&u) = (&i as &dyn Any).downcast_ref::<usize>() {
            touch_raw(s.as_ptr() as usize, ::std::mem::size_of::<T>(), N, u);
        }
        &s[i]
    }
}

pub struct SubMO<T>(pub Option<T>);

pub trait RpSubMOPrim<'a> {
    type Elem;
    #[track_caller]
    fn rp_do_mut<I: SliceIndex<[Self::Elem]> + 'static>(&mut self, i: I) -> &'a mut I::Output;
}

pub trait RpSubMOFallback<'a> {
    type Container: ?Sized;
    #[track_caller]
    fn rp_do_mut<I>(&mut self, i: I) -> &'a mut <Self::Container as Index<I>>::Output
    where
        Self::Container: IndexMut<I>;
}

impl<'a, C: ?Sized + 'a> RpSubMOFallback<'a> for SubMO<&'a mut C> {
    type Container = C;
    #[track_caller]
    fn rp_do_mut<I>(&mut self, i: I) -> &'a mut C::Output
    where
        C: IndexMut<I>,
    {
        IndexMut::index_mut(self.0.take().unwrap(), i)
    }
}

impl<'a, T: 'a> RpSubMOPrim<'a> for &mut SubMO<&'a mut Vec<T>> {
    type Elem = T;
    #[track_caller]
    fn rp_do_mut<I: SliceIndex<[T]> + 'static>(&mut self, i: I) -> &'a mut I::Output {
        let v = self.0.take().unwrap();
        if let Some(&u) = (&i as &dyn Any).downcast_ref::<usize>() {
            touch_raw(v.as_ptr() as usize, ::std::mem::size_of::<T>(), v.len(), u);
        }
        &mut v.as_mut_slice()[i]
    }
}

impl<'a, T: 'a, const N: usize> RpSubMOPrim<'a> for &mut SubMO<&'a mut [T; N]> {
    type Elem = T;
    #[track_caller]
    fn rp_do_mut<I: SliceIndex<[T]> + 'static>(&mut self, i: I) -> &'a mut I::Output {
        let v = self.0.take().unwrap();
        if let Some(&u) = (&i as &dyn Any).downcast_ref::<usize>() {
            touch_raw(v.as_ptr() as usize, ::std::mem::size_of::<T>(), N, u);
        }
        &mut v.as_mut_slice()[i]
    }
}

impl<'a, T: 'a> RpSubMOPrim<'a> for &mut SubMO<&'a mut [T]> {
    type Elem = T;
    #[track_caller]
    fn rp_do_mut<I: SliceIndex<[T]> + 'static>(&mut self, i: I) -> &'a mut I::Output {
        let v = self.0.take().unwrap();
        if let Some(&u) = (&i as &dyn Any).downcast_ref::<usize>() {
            touch_raw(v.as_ptr() as usize, ::std::mem::size_of::<T>(), v.len(), u);
        }
        &mut v[i]
    }
}

impl<'a, 'b, T: 'a> RpSubMOPrim<'a> for &mut SubMO<&'a mut &'b mut [T]> {
    type Elem = T;
    #[track_caller]
    fn rp_do_mut<I: SliceIndex<[T]> + 'static>(&mut self, i: I) -> &'a mut I::Output {
        let v: &'a mut [T] = &mut **self.0.take().unwrap();
        if let Some(&u) = (&i as &dyn Any).downcast_ref::<usize>() {
            touch_raw(v.as_ptr() as usize, ::std::mem::size_of::<T>(), v.len(), u);
        }
        &mut v[i]
    }
}

impl<'a, 'b, T: 'a> RpSubMOPrim<'a> for &mut SubMO<&'a mut &'b mut Vec<T>> {
    type Elem = T;
    #[track_caller]
    fn rp_do_mut<I: SliceIndex<[T]> + 'static>(&mut self, i: I) -> &'a mut I::Output {
        let v: &'a mut Vec<T> = &mut **self.0.take().unwrap();
        if let Some(&u) = (&i as &dyn Any).downcast_ref::<usize>() {
            touch_raw(v.as_ptr() as usize, ::std::mem::size_of::<T>(), v.len(), u);
        }
        &mut v.as_mut_slice()[i]
    }
}

impl<'a, 'b, T: 'a, const N: usize> RpSubMOPrim<'a> for &mut SubMO<&'a mut &'b mut [T; N]> {
    type Elem = T;
    #[track_caller]
    fn rp_do_mut<I: SliceIndex<[T]> + 'static>(&mut self, i: I) -> &'a mut I::Output {
        let v: &'a mut [T; N] = &mut **self.0.take().unwrap();
        if let Some(&u) = (&i as &dyn Any).downcast_ref::<usize>() {
            touch_raw(v.as_ptr() as usize, ::std::mem::size_of::<T>(), N, u);
        }
        &mut v.as_mut_slice()[i]
    }
}

#[macro_export]
macro_rules! __rp_sub_r {
    ($c:expr, $i:expr) => {{
        use crate::__rp::{RpBorrow as _, RpSubRPrim as _, RpSubRFallback as _};
        let __rp_i = $i;
        (&&crate::__rp::SubR(($c).rp_borrow())).rp_do(__rp_i)
    }};
}

#[macro_export]
macro_rules! __rp_sub_m {
    ($c:expr, $i:expr) => {{
        use crate::__rp::{RpBorrowMut as _, RpSubMOPrim as _, RpSubMOFallback as _};
        let __rp_i = $i;
        (&mut &mut crate::__rp::SubMO(Some(($c).rp_borrow_mut()))).rp_do_mut(__rp_i)
    }};
}
