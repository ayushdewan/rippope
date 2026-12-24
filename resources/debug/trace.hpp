// Runtime for debugged C++ programs. `instrument.py` puts this in front of the solution and adds the
// calls; every step is written to `trace.txt` in the format described in `pkg/judge/trace.blood`.
#pragma once
#include <bits/stdc++.h>
#include <fcntl.h>
#include <signal.h>
#include <unistd.h>

namespace rp_ {

constexpr int MAX_STEPS = 3000;
constexpr size_t MAX_ELEMENTS = 512, MAX_TEXT = 32;
constexpr int MAX_DEPTH = 6;
constexpr size_t MAX_TRACE = 32u << 20;

struct IterHit {
    const char* state = nullptr;
    std::vector<size_t> path;
    int elem_node = -1;
};

struct Slot {
    const char* name;
    const void* at;
    bool is_iter;
    size_t (*count)(const void*);
    const char* (*kind_tag)(const void*);
    void (*show)(const void*, std::string&);
    bool (*locate)(const void*, const void*, const void*, IterHit&);
    void (*show_iter)(const void*, const std::vector<size_t>&, std::string&);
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
inline std::unordered_map<std::string, int>& node_cache() { static auto* m = new std::unordered_map<std::string, int>; return *m; }
inline int trace_fd = -1, steps = 0, versions = 0, last_line = 0;
inline size_t written = 0;
inline bool done = false;

template <class T> inline const void* type_tag() {
    static char tag = 0;
    return &tag;
}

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

inline void finish(const char* how, const std::string& why) {
    if (done) return;
    long out = printed();
    done = true;
    pending() += "E\t" + std::string(how) + "\t" + std::to_string(last_line) + "\t" + std::to_string(out) + "\t" + why + "\n";
    flush();
}

inline void finish_overload(const char* name, const char* kind, size_t count) {
    std::string msg = std::string(name) + "\x1f" + std::string(kind) + "\x1f" + std::to_string(count);
    finish("overload", msg);
    ::_exit(0);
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
template <class T> concept ScalarAtom = std::is_same_v<T, bool> || Whole<T> || Char<T> || std::is_enum_v<T> || std::is_floating_point_v<T> || std::is_pointer_v<T>;
template <class T> concept Record = requires(const T& x, std::string& b, size_t& n, IterHit& h) {
    x.rp_count_(0);
    x.rp_show_(b, n, 0);
    x.rp_locate_(nullptr, nullptr, h, 0);
};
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

template <class T>
concept IterLike = std::input_or_output_iterator<T>
    && !ScalarAtom<T> && !Text<T> && !Ranged<T> && !Record<T>
    && !is_pair<T>::value && !is_tuple<T>::value && !is_bits<T>::value
    && !is_stack<T>::value && !is_queue<T>::value && !is_heap<T>::value;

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

template <class T> void put_scalar(std::string& out, const T& x) {
    if constexpr (std::is_same_v<T, bool>) out += x ? "true" : "false";
    else if constexpr (Char<T>) put_char(out, (unsigned char)x);
    else if constexpr (Whole<T>) put_whole(out, x);
    else if constexpr (std::is_enum_v<T>) out += std::to_string((long long)x);
    else if constexpr (std::is_floating_point_v<T>) {
        char b[40];
        std::snprintf(b, sizeof b, "%.6g", (double)x);
        out += b;
    } else if constexpr (std::is_pointer_v<T>) out += x ? "•" : "null";
}

inline void head(std::string& out, const char* kind, size_t n) {
    out += kind; out += '\t'; out += std::to_string(n); out += '\t';
}

template <class T> bool is_true_grid(const T& x, size_t& used_rows) {
    used_rows = 0;
    if constexpr (std::is_same_v<T, std::vector<bool>> || Keyed<T> || Mapped<T> || Text<T>) {
        return false;
    } else if constexpr (Ranged<T>) {
        using Ref = decltype(*std::begin(x));
        using E = std::decay_t<Ref>;
        size_t n = (size_t)std::distance(std::begin(x), std::end(x));
        if (n < 2) return false;
        if constexpr (Text<E>) {
            size_t used = 0, i = 0;
            for (const auto& e : x) { i++; if (!e.empty()) used = i; }
            if (used < 2) return false;
            size_t w = std::begin(x)->size();
            if (w < 2) return false;
            i = 0;
            for (const auto& e : x) if (i++ < used && e.size() != w) return false;
            used_rows = used;
            return true;
        } else if constexpr (Ranged<E> && !Keyed<E> && !Mapped<E> && !Record<E> && !is_pair<E>::value && !is_tuple<E>::value && !std::is_same_v<E, std::vector<bool>>) {
            using EE = std::decay_t<decltype(*std::begin(*std::begin(x)))>;
            if constexpr (!ScalarAtom<EE>) {
                return false;
            } else {
                size_t w = 0;
                bool first = true;
                for (const auto& r : x) {
                    size_t rw = (size_t)std::distance(std::begin(r), std::end(r));
                    if (first) { w = rw; first = false; }
                    else if (rw != w) return false;
                }
                if (w == 0) return false;
                used_rows = n;
                return true;
            }
        }
    }
    return false;
}

template <class T> size_t count_elements(const T& x, int depth = 0);
template <class T> int emit_child(const T& x, int depth);
template <class C> bool locate_in(const C& obj, const void* it_tag, const void* it_ptr, IterHit& hit, int depth = 0);

template <class... Fs> size_t rec_count(int d, const Fs&... fs) {
    size_t tot = 0;
    (([&] { if (tot < MAX_ELEMENTS) tot += count_elements(fs, d + 1); }()), ...);
    return std::min(MAX_ELEMENTS, std::max<size_t>(tot, 1));
}
template <class F> void rec_field(std::string& body, size_t& n, int d, const char* name, const F& val) {
    if (n++) body += '\x1f';
    body += name;
    body += '\x1d';
    body += std::to_string(emit_child(val, d + 1));
}
template <class F> bool rec_loc(size_t& idx, const void* t, const void* p, IterHit& h, int d, const F& val) {
    h.path.push_back(idx++);
    if (locate_in(val, t, p, h, d + 1)) return true;
    h.path.pop_back();
    return false;
}

template <class T> size_t count_elements(const T& x, int depth) {
    if (depth > MAX_DEPTH) return 1;
    if constexpr (ScalarAtom<T> || IterLike<T>) {
        return 1;
    } else if constexpr (Text<T>) {
        return depth == 0 ? x.size() : 1;
    } else if constexpr (std::is_array_v<T> && Char<std::remove_extent_t<T>>) {
        size_t n = strnlen((const char*)x, std::extent_v<T>);
        if (n && (unsigned char)x[0] == 0xAA) n = 0;
        return depth == 0 ? n : 1;
    } else if constexpr (is_bits<T>::value) {
        return x.size();
    } else if constexpr (is_pair<T>::value) {
        size_t a = count_elements(x.first, depth + 1);
        if (a >= MAX_ELEMENTS) return a;
        return std::min(MAX_ELEMENTS, a + count_elements(x.second, depth + 1));
    } else if constexpr (is_tuple<T>::value) {
        size_t tot = 0;
        std::apply([&](const auto&... e) {
            (([&] { if (tot < MAX_ELEMENTS) tot += count_elements(e, depth + 1); }()), ...);
        }, x);
        return std::min(MAX_ELEMENTS, std::max<size_t>(tot, 1));
    } else if constexpr (is_stack<T>::value || is_queue<T>::value || is_heap<T>::value) {
        return count_elements(inside(x), depth);
    } else if constexpr (Record<T>) {
        return x.rp_count_(depth);
    } else if constexpr (Mapped<T>) {
        size_t tot = 0;
        for (const auto& [k, v] : x) {
            tot += std::max<size_t>(1, count_elements(v, depth + 1));
            if (tot >= MAX_ELEMENTS) return tot;
        }
        return tot;
    } else if constexpr (Ranged<T>) {
        if constexpr (std::is_same_v<T, std::vector<bool>>) {
            return x.size();
        } else {
            if constexpr (Ranged<std::remove_cvref_t<decltype(*std::begin(x))>>) {
                size_t used_rows = 0;
                if (depth == 0 && is_true_grid(x, used_rows)) {
                    size_t tot = 0, i = 0;
                    for (const auto& r : x) {
                        if (i++ >= used_rows) break;
                        tot += (size_t)std::distance(std::begin(r), std::end(r));
                        if (tot >= MAX_ELEMENTS) return tot;
                    }
                    return tot;
                }
            }
            size_t tot = 0;
            for (const auto& e : x) {
                tot += std::max<size_t>(1, count_elements(e, depth + 1));
                if (tot >= MAX_ELEMENTS) return tot;
            }
            return tot;
        }
    } else {
        return 1;
    }
}

template <class T> const char* kind_name_of(const T& x) {
    if constexpr (std::is_same_v<T, bool>) return "bool";
    else if constexpr (Char<T>) return "char";
    else if constexpr (std::is_floating_point_v<T>) return "float";
    else if constexpr (std::is_pointer_v<T>) return "ptr";
    else if constexpr (Whole<T> || std::is_enum_v<T>) return "int";
    else if constexpr (IterLike<T>) return "iter";
    else if constexpr (Text<T> || (std::is_array_v<T> && Char<std::remove_extent_t<T>>)) return "str";
    else if constexpr (is_pair<T>::value || is_tuple<T>::value) return "tuple";
    else if constexpr (is_stack<T>::value) return "stack";
    else if constexpr (is_queue<T>::value) return "queue";
    else if constexpr (is_heap<T>::value) return "heap";
    else if constexpr (Record<T>) return "rec";
    else if constexpr (Mapped<T>) return "map";
    else if constexpr (Keyed<T>) return "set";
    else if constexpr (Ranged<T>) {
        size_t rows = 0;
        if (is_true_grid(x, rows)) return "grid";
        if constexpr (requires { x.pop_front(); }) return "queue";
        return "seq";
    } else return "unset";
}

template <class T> void format_value(const T& x, std::string& out, int depth);

template <class T> int emit_child(const T& x, int depth) {
    std::string body;
    format_value(x, body, depth);
    if (body.empty()) body = "unset\t0\t";
    auto& cache = node_cache();
    auto it = cache.find(body);
    if (it != cache.end()) return it->second;
    int id = versions++;
    pending() += "N\t" + std::to_string(id) + "\t\t" + body + "\n";
    cache.emplace(std::move(body), id);
    return id;
}

template <class C> void format_seq_kids(std::string& out, const C& c, int depth) {
    if (std::begin(c) == std::end(c)) return;
    out += '\x01';
    size_t i = 0;
    for (auto&& e : c) {
        if (i++) out += ',';
        if constexpr (std::is_same_v<std::decay_t<C>, std::vector<bool>>) {
            bool b = (bool)e;
            out += std::to_string(emit_child(b, depth + 1));
        } else {
            using E = std::decay_t<decltype(e)>;
            out += std::to_string(emit_child<E>(e, depth + 1));
        }
    }
}

template <class T> void format_value(const T& x, std::string& out, int depth) {
    if (depth > MAX_DEPTH) {
        head(out, "str", 1);
        out += "…";
        return;
    }
    if constexpr (std::is_same_v<T, bool> || Whole<T> || std::is_enum_v<T> || std::is_floating_point_v<T> || std::is_pointer_v<T>) {
        if (depth == 0 && untouched(x)) { head(out, "unset", 0); return; }
        head(out, std::is_same_v<T, bool> ? "bool" : std::is_floating_point_v<T> ? "float" : std::is_pointer_v<T> ? "ptr" : "int", 1);
        if (untouched(x)) out += '?'; else put_scalar(out, x);
    } else if constexpr (Char<T>) {
        if (depth == 0 && (unsigned char)x == 0xAA) { head(out, "unset", 0); return; }
        head(out, "char", 1);
        put_char(out, (unsigned char)x);
    } else if constexpr (Text<T>) {
        head(out, "str", x.size());
        put_text(out, x, depth == 0 ? MAX_ELEMENTS : MAX_TEXT);
    } else if constexpr (std::is_array_v<T> && Char<std::remove_extent_t<T>>) {
        size_t n = strnlen((const char*)x, std::extent_v<T>);
        if (n && (unsigned char)x[0] == 0xAA) n = 0;
        head(out, "str", n);
        put_text(out, std::string_view((const char*)x, n), depth == 0 ? MAX_ELEMENTS : MAX_TEXT);
    } else if constexpr (is_bits<T>::value) {
        head(out, "seq", x.size());
        for (size_t i = 0; i < x.size(); i++) { if (i) out += '\x1f'; out += x[i] ? '1' : '0'; }
    } else if constexpr (is_pair<T>::value) {
        head(out, "tuple", 2);
        out += '\x01';
        out += std::to_string(emit_child(x.first, depth + 1));
        out += ',';
        out += std::to_string(emit_child(x.second, depth + 1));
    } else if constexpr (is_tuple<T>::value) {
        constexpr size_t N = std::tuple_size_v<T>;
        head(out, "tuple", N);
        if constexpr (N > 0) {
            out += '\x01';
            std::apply([&](const auto&... e) {
                size_t i = 0;
                ((out += (i++ ? "," : ""), out += std::to_string(emit_child(e, depth + 1))), ...);
            }, x);
        }
    } else if constexpr (is_stack<T>::value) {
        const auto& c = inside(x);
        head(out, "stack", c.size());
        format_seq_kids(out, c, depth);
    } else if constexpr (is_queue<T>::value) {
        const auto& c = inside(x);
        head(out, "queue", c.size());
        format_seq_kids(out, c, depth);
    } else if constexpr (is_heap<T>::value) {
        auto c = inside(x);
        head(out, "heap", c.size());
        auto cmp = order(x);
        std::sort(c.begin(), c.end(), [&](const auto& a, const auto& b) { return cmp(b, a); });
        format_seq_kids(out, c, depth);
    } else if constexpr (Record<T>) {
        std::string body;
        size_t n = 0;
        x.rp_show_(body, n, depth);
        head(out, "rec", n);
        if (n > 0) { out += '\x01'; out += body; }
    } else if constexpr (Mapped<T>) {
        head(out, "map", x.size());
        if (!x.empty()) {
            out += '\x01';
            size_t i = 0;
            for (const auto& [k, v] : x) {
                if (i++) out += '\x1f';
                out += std::to_string(emit_child(k, depth + 1));
                out += '\x1d';
                out += std::to_string(emit_child(v, depth + 1));
            }
        }
    } else if constexpr (Keyed<T>) {
        head(out, "set", x.size());
        format_seq_kids(out, x, depth);
    } else if constexpr (Ranged<T>) {
        if constexpr (!std::is_same_v<T, std::vector<bool>> && Ranged<std::remove_cvref_t<decltype(*std::begin(x))>>) {
            size_t used_rows = 0;
            if (is_true_grid(x, used_rows)) {
                head(out, "grid", used_rows);
                out += '\x01';
                size_t i = 0;
                for (const auto& r : x) {
                    if (i >= used_rows) break;
                    if (i++) out += '\x1e';
                    size_t j = 0;
                    for (const auto& cell : r) {
                        if (j++) out += ',';
                        out += std::to_string(emit_child(cell, depth + 1));
                    }
                }
                return;
            }
        }
        size_t n = (size_t)std::distance(std::begin(x), std::end(x));
        if constexpr (requires { x.pop_front(); }) head(out, "queue", n); else head(out, "seq", n);
        format_seq_kids(out, x, depth);
    }
}

template <class T> void show(const void* p, std::string& out) {
    format_value(*static_cast<const T*>(p), out, 0);
}

template <class T> size_t count_slot(const void* p) {
    return count_elements(*static_cast<const T*>(p), 0);
}

template <class T> const char* tag_slot(const void* p) {
    return kind_name_of(*static_cast<const T*>(p));
}

template <class C> bool locate_in(const C& obj, const void* it_tag, const void* it_ptr, IterHit& hit, int depth) {
    if (depth > MAX_DEPTH) return false;
    if constexpr (Record<C>) {
        return obj.rp_locate_(it_tag, it_ptr, hit, depth);
    } else if constexpr (Ranged<C> && !std::is_same_v<C, std::vector<bool>>) {
        auto check_fwd = [&]<class It>() -> bool {
            if (it_tag != type_tag<It>()) return false;
            const It& target = *static_cast<const It*>(it_ptr);
            size_t idx = 0;
            for (auto cur = obj.begin(); cur != obj.end(); ++cur, ++idx) {
                if (cur == target) {
                    hit.state = "at";
                    hit.path.push_back(idx);
                    hit.elem_node = emit_child(*cur, 0);
                    return true;
                }
            }
            if (target == obj.end()) {
                hit.state = "end";
                return true;
            }
            return false;
        };
        if constexpr (requires { typename C::iterator; obj.begin(); obj.end(); }) {
            if (check_fwd.template operator()<typename C::iterator>()) return true;
        }
        if constexpr (requires { typename C::const_iterator; obj.cbegin(); obj.cend(); }) {
            if (!std::is_same_v<typename C::const_iterator, typename C::iterator>) {
                if (it_tag == type_tag<typename C::const_iterator>()) {
                    const auto& target = *static_cast<const typename C::const_iterator*>(it_ptr);
                    size_t idx = 0;
                    for (auto cur = obj.cbegin(); cur != obj.cend(); ++cur, ++idx) {
                        if (cur == target) {
                            hit.state = "at";
                            hit.path.push_back(idx);
                            hit.elem_node = emit_child(*cur, 0);
                            return true;
                        }
                    }
                    if (target == obj.cend()) { hit.state = "end"; return true; }
                }
            }
        }
        if constexpr (requires { typename C::reverse_iterator; obj.rbegin(); obj.rend(); }) {
            if (it_tag == type_tag<typename C::reverse_iterator>()) {
                const auto& target = *static_cast<const typename C::reverse_iterator*>(it_ptr);
                size_t total = (size_t)std::distance(obj.begin(), obj.end());
                size_t ridx = 0;
                for (auto cur = obj.rbegin(); cur != obj.rend(); ++cur, ++ridx) {
                    if (cur == target) {
                        hit.state = "at";
                        hit.path.push_back(total - 1 - ridx);
                        hit.elem_node = emit_child(*cur, 0);
                        return true;
                    }
                }
                if (target == obj.rend()) { hit.state = "rend"; return true; }
            }
        }
        if constexpr (requires { typename C::const_reverse_iterator; obj.crbegin(); obj.crend(); }) {
            if (!std::is_same_v<typename C::const_reverse_iterator, typename C::reverse_iterator>) {
                if (it_tag == type_tag<typename C::const_reverse_iterator>()) {
                    const auto& target = *static_cast<const typename C::const_reverse_iterator*>(it_ptr);
                    size_t total = (size_t)std::distance(obj.begin(), obj.end());
                    size_t ridx = 0;
                    for (auto cur = obj.crbegin(); cur != obj.crend(); ++cur, ++ridx) {
                        if (cur == target) {
                            hit.state = "at";
                            hit.path.push_back(total - 1 - ridx);
                            hit.elem_node = emit_child(*cur, 0);
                            return true;
                        }
                    }
                    if (target == obj.crend()) { hit.state = "rend"; return true; }
                }
            }
        }
        using E = std::decay_t<decltype(*std::begin(obj))>;
        if constexpr (Ranged<E> || Record<E>) {
            size_t idx = 0;
            for (const auto& elem : obj) {
                hit.path.push_back(idx);
                if (locate_in(elem, it_tag, it_ptr, hit, depth + 1)) return true;
                hit.path.pop_back();
                idx++;
            }
        } else if constexpr (Mapped<C>) {
            size_t idx = 0;
            for (const auto& [k, v] : obj) {
                hit.path.push_back(idx);
                if (locate_in(v, it_tag, it_ptr, hit, depth + 1)) return true;
                hit.path.pop_back();
                idx++;
            }
        }
    }
    return false;
}

template <class T> bool locate_slot(const void* p, const void* it_tag, const void* it_ptr, IterHit& hit) {
    return locate_in(*static_cast<const T*>(p), it_tag, it_ptr, hit, 0);
}

template <class It> void show_iter_slot(const void* p, const std::vector<size_t>& visible, std::string& out) {
    const It& it = *static_cast<const It*>(p);
    if (untouched(it)) { head(out, "unset", 0); return; }
    if constexpr (std::default_initializable<It> && std::equality_comparable<It>) {
        if (it == It{}) { head(out, "iter", 0); out += "null"; return; }
    }
    const void* tag = type_tag<It>();
    auto& vs = slots();
    for (size_t idx : visible) {
        Slot& c = vs[idx];
        if (c.is_iter || !c.locate) continue;
        IterHit hit;
        if (c.locate(c.at, tag, p, hit)) {
            head(out, "iter", hit.state && !std::strcmp(hit.state, "at") ? 1 : 0);
            out += hit.state;
            out += '\x1f';
            out += c.name;
            out += '\x1f';
            for (size_t i = 0; i < hit.path.size(); i++) {
                if (i) out += ',';
                out += std::to_string(hit.path[i]);
            }
            if (hit.elem_node >= 0) {
                out += '\x1f';
                out += std::to_string(hit.elem_node);
            }
            return;
        }
    }
    head(out, "iter", 0);
    out += "detached";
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

struct ConstVar {
    bool tracked = false;
    template <class T> ConstVar(const char* name, const T& x) {
        if constexpr (IterLike<T>) {
            tracked = true;
            slots().push_back({name, (const void*)std::addressof(x), true, &count_slot<T>, &tag_slot<T>, nullptr, nullptr, &show_iter_slot<T>, calls().empty() ? 0 : calls().back().id, "", -1});
        }
    }
    ~ConstVar() { if (tracked && !slots().empty()) slots().pop_back(); }
    ConstVar(const ConstVar&) = delete;
};

struct Var {
    template <class T> Var(const char* name, const T& x) {
        if constexpr (IterLike<T>) {
            slots().push_back({name, (const void*)std::addressof(x), true, &count_slot<T>, &tag_slot<T>, nullptr, nullptr, &show_iter_slot<T>, calls().empty() ? 0 : calls().back().id, "", -1});
        } else {
            slots().push_back({name, (const void*)std::addressof(x), false, &count_slot<T>, &tag_slot<T>, &show<T>, &locate_slot<T>, nullptr, calls().empty() ? 0 : calls().back().id, "", -1});
        }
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
    std::vector<size_t> visible;
    for (size_t i = 0; i < vs.size(); i++) {
        Slot& s = vs[i];
        if (std::find(seen.begin(), seen.end(), s.frame) == seen.end()) continue;
        bool hidden = false;
        for (size_t j = i + 1; j < vs.size() && !hidden; j++)
            hidden = !std::strcmp(vs[j].name, s.name) && std::find(seen.begin(), seen.end(), vs[j].frame) != seen.end();
        if (!hidden) visible.push_back(i);
    }
    static std::string& now = *new std::string;
    for (size_t idx : visible) {
        Slot& s = vs[idx];
        if (s.is_iter) continue;
        size_t n = s.count(s.at);
        if (n >= MAX_ELEMENTS) finish_overload(s.name, s.kind_tag(s.at), n);
        now.clear();
        s.show(s.at, now);
        if (now.empty()) continue;
        if (s.version < 0 || now != s.last) {
            s.last = now;
            s.version = versions++;
            pending() += "N\t" + std::to_string(s.version) + "\t" + s.name + "\t" + now + "\n";
        }
    }
    for (size_t idx : visible) {
        Slot& s = vs[idx];
        if (!s.is_iter || !s.show_iter) continue;
        now.clear();
        s.show_iter(s.at, visible, now);
        if (now.empty()) continue;
        if (s.version < 0 || now != s.last) {
            s.last = now;
            s.version = versions++;
            pending() += "N\t" + std::to_string(s.version) + "\t" + s.name + "\t" + now + "\n";
        }
    }
    std::string list;
    for (size_t idx : visible) {
        Slot& s = vs[idx];
        if (s.version < 0) continue;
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
