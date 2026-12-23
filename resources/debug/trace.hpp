// Runtime for debugged C++ programs. `instrument.py` puts this in front of the solution and adds the
// calls; every step is written to `trace.txt` in the format described in `pkg/judge/trace.blood`.
#pragma once
#include <bits/stdc++.h>
#include <fcntl.h>
#include <signal.h>
#include <unistd.h>

namespace rp_ {

constexpr int MAX_STEPS = 3000;
constexpr size_t MAX_ITEMS = 48, MAX_ROWS = 14, MAX_COLS = 24, MAX_TEXT = 24, MAX_LINE = 64;
constexpr size_t MAX_TRACE = 24u << 20;

struct Slot {
    const char* name;
    const void* at;
    void (*show)(const void*, std::string&);
    int frame;
    std::string last;
    int version;
};
struct Call {
    const char* name;
    int id;
    int parent;
};

// Never freed, since the recording is still being finished while the program shuts down.
inline std::vector<Slot>& slots() { static auto* v = new std::vector<Slot>; return *v; }
inline std::vector<Call>& calls() { static auto* v = new std::vector<Call>; return *v; }
inline std::string& pending() { static auto* s = new std::string; return *s; }
inline int trace_fd = -1, steps = 0, versions = 0, last_line = 0;
inline size_t written = 0;
inline bool done = false;

inline void flush() {
    std::string& p = pending();
    size_t from = 0;
    while (from < p.size()) {
        ssize_t n = ::write(trace_fd, p.data() + from, p.size() - from);
        if (n <= 0) break;
        from += (size_t)n;
    }
    written += p.size();
    p.clear();
}

inline long printed() {
    if (!done) std::cout.flush();
    std::fflush(stdout);
    off_t n = ::lseek(1, 0, SEEK_CUR);
    return n < 0 ? 0 : (long)n;
}

inline void finish(const char* how, const char* why) {
    if (done) return;
    long out = printed();
    done = true;
    pending() += "E\t" + std::string(how) + "\t" + std::to_string(last_line) + "\t" + std::to_string(out) + "\t" + why + "\n";
    flush();
}

// The compiler's checks stop the program with an instruction that says which one failed.
inline const char* failed_check(void* context) {
#if defined(__arm64__) && defined(__APPLE__)
    auto pc = static_cast<ucontext_t*>(context)->uc_mcontext->__ss.__pc;
    unsigned code = (*reinterpret_cast<const unsigned*>(pc) >> 5) & 0xFFFF;
    if ((code & 0xFF00) == 0x5500) {
        if ((code & 0xFF) == 3) return "Division by zero";
        if ((code & 0xFF) == 18) return "Array index out of range";
        return "A number grew too large for its type";
    }
    return "Index out of range, or a container used while empty";
#else
    (void)context;
    return "Index out of range, overflow or division by zero";
#endif
}

inline void on_signal(int sig, siginfo_t*, void* context) {
    const char* why = sig == SIGTRAP || sig == SIGILL ? failed_check(context)
        : sig == SIGABRT ? "Aborted, perhaps by an exception nothing caught"
        : "Touched memory that is not there";
    finish("crash", why);
    ::_exit(0);
}

inline void open_trace() {
    if (trace_fd >= 0) return;
    trace_fd = ::open("trace.txt", O_WRONLY | O_CREAT | O_TRUNC, 0644);
    static char stack[1 << 16];
    stack_t alt{};
    alt.ss_sp = stack;
    alt.ss_size = sizeof stack;
    sigaltstack(&alt, nullptr);
    struct sigaction sa{};
    sa.sa_sigaction = on_signal;
    sa.sa_flags = SA_ONSTACK | SA_SIGINFO;
    for (int sig : {SIGSEGV, SIGBUS, SIGFPE, SIGILL, SIGTRAP, SIGABRT}) sigaction(sig, &sa, nullptr);
    std::atexit([] { finish("ok", ""); });
}

template <class T> concept Text = std::is_same_v<T, std::string> || std::is_same_v<T, std::string_view>;
template <class T> concept Char = std::is_same_v<T, char> || std::is_same_v<T, signed char> || std::is_same_v<T, unsigned char>;
template <class T> concept Whole = (std::is_integral_v<T> || std::is_same_v<T, __int128> || std::is_same_v<T, unsigned __int128>) && !std::is_same_v<T, bool> && !Char<T>;
template <class T> concept Record = requires(const T& x) { rp_fields(x, [](const char*, const auto&) {}); };
template <class T> concept Ranged = requires(const T& x) { std::begin(x); std::end(x); };
template <class T> concept Mapped = Ranged<T> && requires { typename T::mapped_type; };
template <class T> concept Keyed = Ranged<T> && !Mapped<T> && requires { typename T::key_type; };

template <class T> struct is_pair : std::false_type {};
template <class A, class B> struct is_pair<std::pair<A, B>> : std::true_type {};
template <class T> struct is_tuple : std::false_type {};
template <class... A> struct is_tuple<std::tuple<A...>> : std::true_type {};
template <class T> struct is_bits : std::false_type {};
template <size_t N> struct is_bits<std::bitset<N>> : std::true_type {};
template <class T> struct is_stack : std::false_type {};
template <class T, class C> struct is_stack<std::stack<T, C>> : std::true_type {};
template <class T> struct is_queue : std::false_type {};
template <class T, class C> struct is_queue<std::queue<T, C>> : std::true_type {};
template <class T> struct is_heap : std::false_type {};
template <class T, class C, class L> struct is_heap<std::priority_queue<T, C, L>> : std::true_type {};

// The adapters keep their container and comparison in protected members.
template <class A> const auto& inside(const A& a) {
    struct Peek : A { static const auto& of(const A& x) { return x.*(&Peek::c); } };
    return Peek::of(a);
}
template <class A> const auto& order(const A& a) {
    struct Peek : A { static const auto& of(const A& x) { return x.*(&Peek::comp); } };
    return Peek::of(a);
}

// Locals start out filled with 0xAA (0xFF for floats), which is how reading one too early shows.
template <class T> bool untouched(const T& x) {
    unsigned char raw[sizeof(T)];
    std::memcpy(raw, &x, sizeof(T));
    unsigned char want = std::is_floating_point_v<T> ? 0xFF : 0xAA;
    for (size_t i = 0; i < std::min(sizeof(T), (size_t)8); i++) if (raw[i] != want) return false;
    return sizeof(T) > 1 || std::is_same_v<T, bool>;
}

inline void put_char(std::string& out, unsigned char c) {
    if (c == '\n') out += "\\n";
    else if (c == '\t') out += "\\t";
    else if (c == 0) out += "\\0";
    else if (c < 32 || c == 127) out += '?';
    else out += (char)c;
}

inline void put_text(std::string& out, std::string_view s, size_t most) {
    size_t n = std::min(s.size(), most);
    while (n > 0 && n < s.size() && ((unsigned char)s[n] & 0xC0) == 0x80) n--;
    for (size_t i = 0; i < n; i++) put_char(out, (unsigned char)s[i]);
    if (n < s.size()) out += "…";
}

template <class T> void put_whole(std::string& out, T x) {
    if constexpr (sizeof(T) <= 8) out += std::to_string(x);
    else {
        bool neg = x < 0;
        std::string d;
        do { int r = (int)(x % 10); d += (char)('0' + (r < 0 ? -r : r)); x /= 10; } while (x != 0);
        if (neg) d += '-';
        out.append(d.rbegin(), d.rend());
    }
}

// A value inside another one, on one line.
template <class T> void atom(std::string& out, const T& x, int depth = 0) {
    if constexpr (std::is_same_v<T, bool>) {
        if (untouched(x)) out += '?'; else out += depth ? (x ? "1" : "0") : (x ? "true" : "false");
    } else if constexpr (Char<T>) put_char(out, (unsigned char)x);
    else if constexpr (Whole<T>) { if (untouched(x)) out += '?'; else put_whole(out, x); }
    else if constexpr (std::is_enum_v<T>) out += std::to_string((long long)x);
    else if constexpr (std::is_floating_point_v<T>) {
        if (untouched(x)) { out += '?'; return; }
        char b[40];
        std::snprintf(b, sizeof b, "%.6g", (double)x);
        out += b;
    } else if constexpr (Text<T>) put_text(out, x, MAX_TEXT);
    else if constexpr (is_bits<T>::value) put_text(out, x.to_string(), MAX_TEXT);
    else if constexpr (std::is_pointer_v<T>) out += untouched(x) ? "?" : x ? "•" : "null";
    else if constexpr (is_pair<T>::value) {
        out += '('; atom(out, x.first, depth + 1); out += ", "; atom(out, x.second, depth + 1); out += ')';
    } else if constexpr (is_tuple<T>::value) {
        out += '(';
        std::apply([&](const auto&... e) { size_t i = 0; ((out += i++ ? ", " : "", atom(out, e, depth + 1)), ...); }, x);
        out += ')';
    } else if constexpr (is_stack<T>::value || is_queue<T>::value || is_heap<T>::value) atom(out, inside(x), depth);
    else if constexpr (Record<T>) {
        out += '{';
        int i = 0;
        rp_fields(x, [&](const char*, const auto& e) { if (i++) out += ", "; atom(out, e, depth + 1); });
        out += '}';
    } else if constexpr (Ranged<T>) {
        out += '[';
        size_t i = 0;
        for (auto&& e : x) {
            if (i == 6 || depth > 1) { out += "…"; break; }
            if (i++) out += ", ";
            using E = std::decay_t<decltype(e)>;
            if constexpr (std::is_same_v<std::decay_t<T>, std::vector<bool>>) out += (bool)e ? "1" : "0";
            else atom<E>(out, e, depth + 1);
        }
        out += ']';
    } else out += '?';
}

template <class C> void row(std::string& out, const C& c, size_t most) {
    size_t i = 0;
    for (auto&& e : c) {
        if (i == most) break;
        if (i++) out += '\x1f';
        if constexpr (std::is_same_v<std::decay_t<C>, std::vector<bool>>) out += (bool)e ? "1" : "0";
        else atom(out, e, 1);
    }
}

inline void head(std::string& out, const char* kind, size_t n) { out += kind; out += '\t'; out += std::to_string(n); out += '\t'; }

template <class T> void show(const void* p, std::string& out) {
    const T& x = *static_cast<const T*>(p);
    if constexpr (std::is_same_v<T, bool> || Whole<T> || std::is_enum_v<T> || std::is_floating_point_v<T> || std::is_pointer_v<T>) {
        if (untouched(x)) { head(out, "unset", 0); return; }
        head(out, std::is_same_v<T, bool> ? "bool" : std::is_floating_point_v<T> ? "float" : std::is_pointer_v<T> ? "ptr" : "int", 1);
        atom(out, x);
    } else if constexpr (Char<T>) {
        if ((unsigned char)x == 0xAA) { head(out, "unset", 0); return; }
        head(out, "char", 1); atom(out, x);
    } else if constexpr (Text<T>) {
        head(out, "str", x.size()); put_text(out, x, MAX_ITEMS);
    } else if constexpr (std::is_array_v<T> && Char<std::remove_extent_t<T>>) {
        size_t n = strnlen((const char*)x, std::extent_v<T>);
        if (n && (unsigned char)x[0] == 0xAA) n = 0;
        head(out, "str", n); put_text(out, std::string_view((const char*)x, n), MAX_ITEMS);
    } else if constexpr (is_bits<T>::value) {
        // Bit 0 first, so positions match the indexes used in code.
        head(out, "seq", x.size());
        for (size_t i = 0; i < std::min(x.size(), MAX_ITEMS); i++) { if (i) out += '\x1f'; out += x[i] ? '1' : '0'; }
    } else if constexpr (is_pair<T>::value) {
        head(out, "rec", 2);
        out += "first\x1d"; atom(out, x.first); out += "\x1fsecond\x1d"; atom(out, x.second);
    } else if constexpr (is_tuple<T>::value) {
        head(out, "rec", std::tuple_size_v<T>);
        std::apply([&](const auto&... e) { size_t i = 0; ((out += (i ? "\x1f" : ""), out += std::to_string(i++) + "\x1d", atom(out, e)), ...); }, x);
    } else if constexpr (is_stack<T>::value) { 
        head(out, "stack", x.size());
        // Only the top matters when a stack is taller than what fits.
        size_t n = x.size(), from = n > MAX_ITEMS ? n - MAX_ITEMS : 0, i = 0;
        for (const auto& e : inside(x)) { if (i++ < from) continue; if (i > from + 1) out += '\x1f'; atom(out, e, 1); }
    } else if constexpr (is_queue<T>::value) {
        head(out, "queue", x.size());
        row(out, inside(x), MAX_ITEMS);
    } else if constexpr (is_heap<T>::value) {
        head(out, "heap", x.size());
        auto c = inside(x);
        size_t n = std::min(c.size(), MAX_ITEMS);
        auto cmp = order(x);
        std::partial_sort(c.begin(), c.begin() + (std::ptrdiff_t)n, c.end(), [&](const auto& a, const auto& b) { return cmp(b, a); });
        row(out, c, MAX_ITEMS);
    } else if constexpr (Record<T>) {
        std::string body;
        size_t n = 0;
        rp_fields(x, [&](const char* f, const auto& e) { if (n++) body += '\x1f'; body += f; body += '\x1d'; atom(body, e); });
        head(out, "rec", n);
        out += body;
    } else if constexpr (Mapped<T>) {
        head(out, "map", x.size());
        size_t i = 0;
        for (const auto& [k, v] : x) { if (i == MAX_ITEMS / 2) break; if (i++) out += '\x1f'; atom(out, k, 1); out += '\x1d'; atom(out, v, 1); }
    } else if constexpr (Keyed<T>) { head(out, "set", x.size()); row(out, x, MAX_ITEMS); }
    else if constexpr (Ranged<T>) {
        using E = std::decay_t<decltype(*std::begin(x))>;
        size_t n = (size_t)std::distance(std::begin(x), std::end(x));
        bool grid = false;
        if constexpr (std::is_same_v<T, std::vector<bool>>) grid = false;
        else if constexpr (std::is_array_v<std::remove_cvref_t<decltype(*std::begin(x))>>) grid = true;
        else if constexpr (Text<E>) {
            // Equal lengths mean a character map; anything else is a list of words.
            // Unused strings at the end of a big array do not count.
            size_t used = 0, i = 0;
            for (const auto& e : x) { i++; if (!e.empty()) used = i; }
            size_t w = used ? std::begin(x)->size() : 0;
            grid = used > 1 && w > 1;
            i = 0;
            for (const auto& e : x) if (i++ < used && e.size() != w) { grid = false; break; }
            if (grid) n = used;
        } else if constexpr (Ranged<E> && !Record<E>) grid = true;
        if constexpr (!std::is_same_v<T, std::vector<bool>> && Ranged<std::remove_cvref_t<decltype(*std::begin(x))>>) {
            if (grid) {
                head(out, "grid", n);
                size_t i = 0;
                for (const auto& r : x) { if (i == MAX_ROWS || i == n) break; if (i++) out += '\x1e'; row(out, r, MAX_COLS); }
                return;
            }
        }
        if constexpr (requires { x.pop_front(); }) head(out, "queue", n); else head(out, "seq", n);
        row(out, x, MAX_ITEMS);
    }
}

struct Frame {
    Frame(const char* name, const char* parent) {
        open_trace();
        static int ids = 0;
        int up = -1;
        if (*parent)
            for (size_t i = calls().size(); i-- > 0;) if (!std::strcmp(calls()[i].name, parent)) { up = calls()[i].id; break; }
        calls().push_back({name, ++ids, up});
    }
    ~Frame() { calls().pop_back(); }
    Frame(const Frame&) = delete;
};

struct Var {
    template <class T> Var(const char* name, const T& x) {
        slots().push_back({name, (const void*)std::addressof(x), &show<T>, calls().empty() ? 0 : calls().back().id, "", -1});
    }
    ~Var() { if (!slots().empty()) slots().pop_back(); }
    Var(const Var&) = delete;
};

// Records the state just before `line` runs. Always true, so it can lead a condition.
inline bool at(int line) {
    if (done) return true;
    last_line = line;
    auto& cs = calls();
    auto& vs = slots();
    // Globals, the running function, and the functions a lambda was written inside.
    std::vector<int> seen{0};
    for (int id = cs.empty() ? -1 : cs.back().id; id > 0;) {
        seen.push_back(id);
        int up = -1;
        for (const Call& c : cs) if (c.id == id) { up = c.parent; break; }
        id = up;
    }
    std::string list;
    static std::string& now = *new std::string;
    for (size_t i = 0; i < vs.size(); i++) {
        Slot& s = vs[i];
        if (std::find(seen.begin(), seen.end(), s.frame) == seen.end()) continue;
        bool hidden = false;
        for (size_t j = i + 1; j < vs.size() && !hidden; j++)
            hidden = !std::strcmp(vs[j].name, s.name) && std::find(seen.begin(), seen.end(), vs[j].frame) != seen.end();
        if (hidden) continue;
        now.clear();
        s.show(s.at, now);
        if (now.empty()) continue;
        if (s.version < 0 || now != s.last) {
            s.last = now;
            s.version = versions++;
            pending() += "N\t" + std::to_string(s.version) + "\t" + s.name + "\t" + now + "\n";
        }
        if (!list.empty()) list += ',';
        list += std::to_string(s.version);
    }
    std::string path;
    for (size_t i = cs.size() > 6 ? cs.size() - 6 : 0; i < cs.size(); i++) { if (!path.empty()) path += '>'; path += cs[i].name; }
    // Two checks of the same line with nothing in between look like one step.
    static std::string& before = *new std::string;
    std::string step = "S\t" + std::to_string(line) + "\t" + std::to_string(cs.size()) + "\t" + std::to_string(printed()) + "\t" + path + "\t" + list + "\n";
    if (step != before) pending() += step;
    before = std::move(step);
    if (pending().size() > 1u << 16) flush();
    if (++steps >= MAX_STEPS || written > MAX_TRACE) {
        finish("limit", "");
        ::_exit(0);
    }
    return true;
}

}  // namespace rp_
