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
constexpr size_t RESCAN_BYTES = 128u << 10;
constexpr size_t RESCAN_ITEMS = 2048;

struct IterHit {
    const char* state = nullptr;
    std::vector<size_t> path;
    int elem_node = -1;
};

struct Region {
    size_t len = 0;
    bool bulk = false;
    bool filled = false;
    bool pending = false;
    std::set<size_t> active;
    const char* data = nullptr;
    size_t stride = 0;
    std::shared_ptr<void> base;
    std::string base_text;
    std::string snapshot;
    int synced = -1;
    size_t over_count = 0;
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
    size_t span_bytes;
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
inline std::unordered_map<const void*, Region>& regions() { static auto* m = new std::unordered_map<const void*, Region>; return *m; }
inline std::vector<const void*>& bulk_keys() { static auto* v = new std::vector<const void*>; return *v; }
inline int trace_fd = -1, steps = 0, versions = 0, last_line = 0, no_region = 0;
inline size_t written = 0;
inline bool done = false;

struct NoRegionGuard {
    NoRegionGuard() { no_region++; }
    ~NoRegionGuard() { no_region--; }
    NoRegionGuard(const NoRegionGuard&) = delete;
};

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

inline void finish_overload(const char* name, const char* kind, size_t count, size_t cap, const char* cause) {
    std::string msg = std::string(name) + "\x1f" + std::string(kind) + "\x1f" + std::to_string(count) + "\x1f" + std::to_string(cap) + "\x1f" + std::string(cause);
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
template <class T> concept CharArray = std::is_array_v<std::remove_cvref_t<T>> && Char<std::remove_extent_t<std::remove_cvref_t<T>>>;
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
template <class T> struct is_std_array : std::false_type {};
template <class T, size_t N> struct is_std_array<std::array<T, N>> : std::true_type {};
template <class T> struct is_vector : std::false_type {};
template <class T, class A> struct is_vector<std::vector<T, A>> : std::true_type {};
template <class T> struct is_stack : std::false_type {};
template <class T, class C> struct is_stack<std::stack<T, C>> : std::true_type {};
template <class T> struct is_queue : std::false_type {};
template <class T, class C> struct is_queue<std::queue<T, C>> : std::true_type {};
template <class T> struct is_heap : std::false_type {};
template <class T, class C, class L> struct is_heap<std::priority_queue<T, C, L>> : std::true_type {};

template <class T>
concept Linear = (std::is_array_v<std::remove_cvref_t<T>> && !CharArray<T>)
    || is_std_array<std::remove_cvref_t<T>>::value
    || is_vector<std::remove_cvref_t<T>>::value
    || is_bits<std::remove_cvref_t<T>>::value;

template <class T>
concept IterLike = std::input_or_output_iterator<T>
    && !ScalarAtom<T> && !Text<T> && !Ranged<T> && !Record<T>
    && !is_pair<T>::value && !is_tuple<T>::value && !is_bits<T>::value
    && !is_stack<T>::value && !is_queue<T>::value && !is_heap<T>::value;

template <class R> size_t linear_len(const R& r) {
    using Base = std::remove_cvref_t<R>;
    if constexpr (std::is_array_v<Base>) return std::extent_v<Base>;
    else return r.size();
}

template <class R> decltype(auto) linear_elem(const R& r, size_t i) {
    using Base = std::remove_cvref_t<R>;
    if constexpr (is_bits<Base>::value || std::is_same_v<Base, std::vector<bool>>) {
        return static_cast<bool>(r[i]);
    } else {
        return r[i];
    }
}

template <class T> bool same(const T& a, const T& b);

template <class T> struct elem_type_of {
    using type = bool;
};
template <class T, size_t N> struct elem_type_of<T[N]> { using type = std::remove_cvref_t<T>; };
template <class T, size_t N> struct elem_type_of<std::array<T, N>> { using type = std::remove_cvref_t<T>; };
template <class T, class A> struct elem_type_of<std::vector<T, A>> { using type = std::remove_cvref_t<T>; };
template <class A> struct elem_type_of<std::vector<bool, A>> { using type = bool; };
template <size_t N> struct elem_type_of<std::bitset<N>> { using type = bool; };

template <class E>
concept ByteWise = ScalarAtom<E> || std::has_unique_object_representations_v<E>;

template <class R> struct is_contiguous_linear : std::false_type {};
template <class T> struct is_unique_ptr : std::false_type {};
template <class T, class D> struct is_unique_ptr<std::unique_ptr<T, D>> : std::true_type {};
template <class T> struct is_shared_ptr : std::false_type {};
template <class T> struct is_shared_ptr<std::shared_ptr<T>> : std::true_type {};
template <class T> struct is_optional : std::false_type {};
template <class T> struct is_optional<std::optional<T>> : std::true_type {};
template <class T, size_t N> struct is_contiguous_linear<T[N]> : std::bool_constant<!Char<std::remove_cvref_t<T>>> {};
template <class T, size_t N> struct is_contiguous_linear<std::array<T, N>> : std::true_type {};
template <class T, class A> struct is_contiguous_linear<std::vector<T, A>> : std::bool_constant<!std::is_same_v<T, bool>> {};

template <class R> const char* linear_data(const R& r) {
    using Base = std::remove_cvref_t<R>;
    if constexpr (std::is_array_v<Base>) return reinterpret_cast<const char*>(r);
    else if constexpr (is_std_array<Base>::value || (is_vector<Base>::value && !std::is_same_v<Base, std::vector<bool>>)) {
        return reinterpret_cast<const char*>(r.data());
    } else return nullptr;
}

template <class R> size_t linear_stride() {
    using Base = std::remove_cvref_t<R>;
    if constexpr (is_contiguous_linear<Base>::value) return sizeof(typename elem_type_of<Base>::type);
    else return 0;
}

template <class T> inline bool same_bytes(const T& a, const T& b) {
    return std::memcmp(std::addressof(a), std::addressof(b), sizeof(T)) == 0;
}

template <class T> bool same(const T& a, const T& b) {
    using Base = std::remove_cvref_t<T>;
    if constexpr (ScalarAtom<Base> || std::is_floating_point_v<Base> || std::is_pointer_v<Base> || std::is_enum_v<Base> || std::has_unique_object_representations_v<Base>) {
        return same_bytes(a, b);
    } else if constexpr (Text<Base> || is_bits<Base>::value) {
        return a == b;
    } else if constexpr (is_pair<Base>::value) {
        return same(a.first, b.first) && same(a.second, b.second);
    } else if constexpr (is_tuple<Base>::value) {
        bool ok = true;
        std::apply([&](const auto&... ea) {
            std::apply([&](const auto&... eb) {
                (([&] { if (ok && !same(ea, eb)) ok = false; }()), ...);
            }, b);
        }, a);
        return ok;
    } else if constexpr (Record<Base>) {
        if constexpr (requires(const Base& x, const Base& y) { x.rp_same_(y); }) {
            return a.rp_same_(b);
        } else {
            return false;
        }
    } else if constexpr (is_unique_ptr<Base>::value || is_shared_ptr<Base>::value) {
        return a.get() == b.get();
    } else if constexpr (is_optional<Base>::value) {
        if (a.has_value() != b.has_value()) return false;
        return !a.has_value() || same(*a, *b);
    } else if constexpr (is_stack<Base>::value || is_queue<Base>::value || is_heap<Base>::value) {
        return same(inside(a), inside(b));
    } else if constexpr (Ranged<Base>) {
        size_t na = (size_t)std::distance(std::begin(a), std::end(a));
        size_t nb = (size_t)std::distance(std::begin(b), std::end(b));
        if (na != nb) return false;
        auto ia = std::begin(a);
        auto ib = std::begin(b);
        for (; ia != std::end(a); ++ia, ++ib) {
            if constexpr (std::is_same_v<Base, std::vector<bool>>) {
                if ((bool)*ia != (bool)*ib) return false;
            } else {
                if (!same(*ia, *ib)) return false;
            }
        }
        return true;
    } else if constexpr (std::is_trivially_copyable_v<Base>) {
        return same_bytes(a, b);
    } else {
        return false;
    }
}

inline void add_bulk_key(const void* key) {
    auto& bk = bulk_keys();
    if (std::find(bk.begin(), bk.end(), key) == bk.end()) bk.push_back(key);
}

inline void remove_bulk_key(const void* key) {
    auto& bk = bulk_keys();
    bk.erase(std::remove(bk.begin(), bk.end(), key), bk.end());
}

inline bool slot_holds(const void* key) {
    for (const Slot& s : slots()) {
        if (s.at == key) return true;
        if (s.span_bytes > 0) {
            std::less<const char*> lt;
            const char* k = static_cast<const char*>(key);
            const char* lo = static_cast<const char*>(s.at);
            const char* hi = lo + s.span_bytes;
            if (!lt(k, lo) && lt(k, hi)) return true;
        }
    }
    return false;
}

inline void erase_region(const void* addr, size_t span_bytes) {
    if (!addr) return;
    auto& regs = regions();
    if (span_bytes == 0) {
        if (!slot_holds(addr)) {
            regs.erase(addr);
            remove_bulk_key(addr);
        }
        return;
    }
    std::less<const char*> lt;
    const char* lo = static_cast<const char*>(addr);
    const char* hi = lo + span_bytes;
    for (auto it = regs.begin(); it != regs.end();) {
        const char* k = static_cast<const char*>(it->first);
        if (!lt(k, lo) && lt(k, hi) && !slot_holds(it->first)) {
            remove_bulk_key(it->first);
            it = regs.erase(it);
        } else {
            ++it;
        }
    }
}

template <class E> bool is_zero_bytes(const void* ptr, size_t sz) {
    const unsigned char* p = static_cast<const unsigned char*>(ptr);
    static const unsigned char z[4096] = {};
    while (sz > 0) {
        size_t chunk = std::min(sz, sizeof(z));
        if (std::memcmp(p, z, chunk) != 0) return false;
        p += chunk;
        sz -= chunk;
    }
    return true;
}

template <class E> bool is_untouched_bytes(const void* ptr, size_t sz) {
    unsigned char want = std::is_floating_point_v<E> ? 0xFF : 0xAA;
    const unsigned char* p = static_cast<const unsigned char*>(ptr);
    size_t chk = std::min(sz, (size_t)8);
    for (size_t i = 0; i < chk; i++) if (p[i] != want) return false;
    return sz > 1 || std::is_same_v<E, bool>;
}

inline std::string sanitize_hint_text(std::string s) {
    for (char& c : s) {
        if (c == '\t' || c == '\n' || c == ';' || c == '=' || c == '\r') c = '?';
    }
    return s;
}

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

inline void put_single_char(std::string& out, unsigned char c) {
    if (c >= 127) out += '?';
    else put_char(out, c);
}

inline size_t valid_utf8_len(std::string_view s, size_t i, size_t n) {
    unsigned char c0 = (unsigned char)s[i];
    if (c0 < 0x80) return 1;
    if (c0 >= 0xC2 && c0 <= 0xDF && i + 1 < n) {
        unsigned char c1 = (unsigned char)s[i + 1];
        if ((c1 & 0xC0) == 0x80) return 2;
    } else if (c0 >= 0xE0 && c0 <= 0xEF && i + 2 < n) {
        unsigned char c1 = (unsigned char)s[i + 1], c2 = (unsigned char)s[i + 2];
        if ((c1 & 0xC0) == 0x80 && (c2 & 0xC0) == 0x80 && !(c0 == 0xE0 && c1 < 0xA0) && !(c0 == 0xED && c1 >= 0xA0)) return 3;
    } else if (c0 >= 0xF0 && c0 <= 0xF4 && i + 3 < n) {
        unsigned char c1 = (unsigned char)s[i + 1], c2 = (unsigned char)s[i + 2], c3 = (unsigned char)s[i + 3];
        if ((c1 & 0xC0) == 0x80 && (c2 & 0xC0) == 0x80 && (c3 & 0xC0) == 0x80 && !(c0 == 0xF0 && c1 < 0x90) && !(c0 == 0xF4 && c1 >= 0x90)) return 4;
    }
    return 0;
}

inline void put_text(std::string& out, std::string_view s, size_t most) {
    size_t n = std::min(s.size(), most);
    while (n > 0 && n < s.size() && ((unsigned char)s[n] & 0xC0) == 0x80) n--;
    for (size_t i = 0; i < n;) {
        unsigned char c = (unsigned char)s[i];
        if (c < 0x80) {
            put_char(out, c);
            i++;
        } else {
            size_t len = valid_utf8_len(s, i, n);
            if (len > 0) {
                out.append(s.data() + i, len);
                i += len;
            } else {
                out += '?';
                i++;
            }
        }
    }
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
    else if constexpr (Char<T>) put_single_char(out, (unsigned char)x);
    else if constexpr (Whole<T>) put_whole(out, x);
    else if constexpr (std::is_enum_v<T>) out += std::to_string((long long)x);
    else if constexpr (std::is_floating_point_v<T>) {
        char b[40];
        std::snprintf(b, sizeof b, "%.6g", (double)x);
        out += b;
    } else if constexpr (std::is_pointer_v<T>) out += x ? "•" : "null";
}

template <class E> std::shared_ptr<void> copy_base(const E& x) {
    if constexpr (std::is_trivially_copyable_v<E>) {
        void* raw = std::malloc(sizeof(E));
        if (!raw) return nullptr;
        std::memcpy(raw, std::addressof(x), sizeof(E));
        return std::shared_ptr<void>(raw, std::free);
    } else {
        return std::make_shared<E>(x);
    }
}

template <class E> std::string compute_base_text(const E& b) {
    if constexpr (ScalarAtom<E>) {
        if (untouched(b)) return "";
        if constexpr (std::is_default_constructible_v<E>) {
            E z{};
            if (same(b, z)) return "";
        }
        std::string s;
        put_scalar(s, b);
        return sanitize_hint_text(std::move(s));
    } else if constexpr (Linear<E>) {
        if constexpr (is_contiguous_linear<E>::value && ByteWise<typename elem_type_of<E>::type>) {
            if (is_zero_bytes<E>(linear_data(b), linear_len(b) * linear_stride<E>())) return "";
            if (is_untouched_bytes<E>(linear_data(b), linear_len(b) * linear_stride<E>())) return "";
        } else {
            if (linear_len(b) == 0) return "";
        }
        return "…";
    } else if constexpr (std::is_default_constructible_v<E> && sizeof(E) <= 256) {
        if constexpr (std::is_trivially_copyable_v<E>) {
            if (is_zero_bytes<E>(std::addressof(b), sizeof(E)) || is_untouched_bytes<E>(std::addressof(b), sizeof(E))) return "";
        }
        E z{};
        if (same(b, z)) return "";
        return "…";
    } else {
        if constexpr (std::is_trivially_copyable_v<E>) {
            if (is_zero_bytes<E>(std::addressof(b), sizeof(E)) || is_untouched_bytes<E>(std::addressof(b), sizeof(E))) return "";
        }
        return "…";
    }
}

template <class R>
void scan_range(const R& r, Region& g, size_t lo, size_t hi, const typename elem_type_of<R>::type& b, bool mark_filled) {
    using Base = std::remove_cvref_t<R>;
    using E = typename elem_type_of<Base>::type;
    if (lo >= hi || g.active.size() > MAX_ELEMENTS) return;
    size_t counted = g.active.size();
    bool exact_cap = (hi <= 4096);
    if constexpr (is_contiguous_linear<Base>::value && ByteWise<E>) {
        const E* data = reinterpret_cast<const E*>(linear_data(r));
        constexpr size_t BLK = 4096;
        for (size_t i = lo; i < hi && (exact_cap || g.active.size() <= MAX_ELEMENTS);) {
            size_t k = std::min(BLK, hi - i);
            if (k >= 2 && same(data[i], b) && std::memcmp(data + i, data + i + 1, (k - 1) * sizeof(E)) == 0) {
                i += k;
                continue;
            }
            for (size_t j = 0; j < k && (exact_cap || g.active.size() <= MAX_ELEMENTS); j++) {
                if (!same(data[i + j], b)) {
                    if (g.active.size() <= MAX_ELEMENTS) {
                        if (g.active.insert(i + j).second) counted++;
                    } else if (g.active.find(i + j) == g.active.end()) {
                        counted++;
                    }
                }
            }
            i += k;
        }
    } else {
        for (size_t i = lo; i < hi && (exact_cap || g.active.size() <= MAX_ELEMENTS); i++) {
            if (!same(linear_elem(r, i), b)) {
                if (g.active.size() <= MAX_ELEMENTS) {
                    if (g.active.insert(i).second) counted++;
                } else if (g.active.find(i) == g.active.end()) {
                    counted++;
                }
            }
        }
    }
    if (counted > g.over_count && counted > MAX_ELEMENTS) g.over_count = counted;
    if (mark_filled && g.active.size() > MAX_ELEMENTS) {
        g.filled = true;
    }
}

template <class R>
void rescan_bitset(const R& r, Region& g) {
    size_t n = linear_len(r);
    if (n == 0) return;
    if constexpr (std::is_trivially_copyable_v<std::remove_cvref_t<R>>) {
        const char* raw = reinterpret_cast<const char*>(std::addressof(r));
        constexpr size_t sz = sizeof(std::remove_cvref_t<R>);
        if (g.snapshot.size() == sz && std::memcmp(raw, g.snapshot.data(), sz) == 0) {
            return;
        }
        bool base_bit = g.base ? *static_cast<const bool*>(g.base.get()) : false;
        size_t counted = g.active.size();
        if (n <= RESCAN_ITEMS || g.snapshot.size() != sz) {
            size_t hi = (n <= RESCAN_ITEMS) ? n : std::min(n, RESCAN_ITEMS);
            bool exact_cap = (n <= RESCAN_ITEMS);
            for (size_t i = 0; i < hi && (exact_cap || g.active.size() <= MAX_ELEMENTS); i++) {
                if (static_cast<bool>(r[i]) != base_bit) {
                    if (g.active.size() <= MAX_ELEMENTS) {
                        if (g.active.insert(i).second) counted++;
                    } else if (g.active.find(i) == g.active.end()) {
                        counted++;
                    }
                }
            }
        } else {
#if defined(__BYTE_ORDER__) && __BYTE_ORDER__ == __ORDER_LITTLE_ENDIAN__
            for (size_t off = 0; off < sz && g.active.size() <= MAX_ELEMENTS; off += 8) {
                size_t chk = std::min((size_t)8, sz - off);
                if (std::memcmp(raw + off, g.snapshot.data() + off, chk) != 0) {
                    size_t bit_lo = off * 8;
                    size_t bit_hi = std::min(n, (off + chk) * 8);
                    for (size_t i = bit_lo; i < bit_hi && g.active.size() <= MAX_ELEMENTS; i++) {
                        if (static_cast<bool>(r[i]) != base_bit) {
                            if (g.active.insert(i).second) counted++;
                        }
                    }
                }
            }
#else
            for (size_t i = 0; i < std::min(n, RESCAN_ITEMS) && g.active.size() <= MAX_ELEMENTS; i++) {
                if (static_cast<bool>(r[i]) != base_bit) {
                    if (g.active.insert(i).second) counted++;
                }
            }
#endif
        }
        if (counted > g.over_count && counted > MAX_ELEMENTS) g.over_count = counted;
        if (g.active.size() > MAX_ELEMENTS) g.filled = true;
        g.snapshot.assign(raw, sz);
    } else {
        bool base_bit = g.base ? *static_cast<const bool*>(g.base.get()) : false;
        for (size_t i = 0; i < std::min(n, RESCAN_ITEMS) && g.active.size() <= MAX_ELEMENTS; i++) {
            if (static_cast<bool>(r[i]) != base_bit) g.active.insert(i);
        }
        if (g.active.size() > MAX_ELEMENTS) g.filled = true;
    }
}

template <class R>
Region* sync_region(const R& r) {
    if (no_region > 0) return nullptr;
    using Base = std::remove_cvref_t<R>;
    using E = typename elem_type_of<Base>::type;
    const void* key = static_cast<const void*>(std::addressof(r));
    auto& regs = regions();
    Region& g = regs[key];
    size_t n = linear_len(r);
    if (g.synced == steps && g.len == n) {
        if constexpr (is_contiguous_linear<Base>::value) {
            g.data = linear_data(r);
            g.stride = linear_stride<Base>();
        }
        return &g;
    }
    if constexpr (is_contiguous_linear<Base>::value) {
        g.data = linear_data(r);
        g.stride = linear_stride<Base>();
    } else {
        g.data = nullptr;
        g.stride = 0;
    }
    if (n < g.len) {
        auto it = g.active.lower_bound(n);
        g.active.erase(it, g.active.end());
        if (n == 0) {
            bool was_bulk = g.bulk;
            g = Region{};
            g.synced = steps;
            if (was_bulk) remove_bulk_key(key);
            return &g;
        }
    }
    if (!g.bulk) {
        if (n >= g.len && n - g.len >= MAX_ELEMENTS) {
            size_t old_len = g.len;
            g.bulk = true;
            for (size_t i = 0; i < old_len && g.active.size() <= MAX_ELEMENTS; i++) g.active.insert(i);
            if constexpr (is_bits<Base>::value || std::is_same_v<Base, std::vector<bool>>) {
                bool last_val = linear_elem(r, n - 1);
                g.base = copy_base(last_val);
                g.base_text = compute_base_text(last_val);
            } else {
                const auto& last_val = linear_elem(r, n - 1);
                g.base = copy_base(last_val);
                g.base_text = compute_base_text(last_val);
            }
            if constexpr (is_bits<Base>::value) {
                g.snapshot.clear();
                g.len = n;
                rescan_bitset(r, g);
            } else {
                const E& b = *static_cast<const E*>(g.base.get());
                scan_range(r, g, old_len, n, b, true);
            }
            add_bulk_key(key);
        }
    } else if (n > g.len) {
        if (n - g.len >= MAX_ELEMENTS) {
            if constexpr (is_bits<Base>::value) {
                g.len = n;
                rescan_bitset(r, g);
            } else if constexpr (std::is_same_v<Base, std::vector<bool>>) {
                bool tail_val = linear_elem(r, n - 1);
                scan_range(r, g, g.len, n, tail_val, true);
            } else {
                const auto& tail_val = linear_elem(r, n - 1);
                scan_range(r, g, g.len, n, tail_val, true);
            }
        } else {
            for (size_t i = g.len; i < n && g.active.size() <= MAX_ELEMENTS; i++) g.active.insert(i);
        }
    }
    g.len = n;
    if (g.bulk && g.pending && g.base) {
        g.pending = false;
        const E& b = *static_cast<const E*>(g.base.get());
        if constexpr (is_bits<Base>::value) {
            g.snapshot.clear();
            rescan_bitset(r, g);
        } else {
            scan_range(r, g, 0, n, b, true);
        }
    } else if (g.bulk && g.base) {
        if constexpr (is_bits<Base>::value) {
            rescan_bitset(r, g);
        } else {
            size_t budget = 0;
            if constexpr (is_contiguous_linear<Base>::value && ByteWise<E>) {
                budget = std::max<size_t>(1, RESCAN_BYTES / std::max<size_t>(1, sizeof(E)));
            } else if constexpr (Linear<E>) {
                size_t elen = n > 0 ? linear_len(linear_elem(r, 0)) : 0;
                budget = std::max<size_t>(1, RESCAN_ITEMS / std::max<size_t>(1, elen));
            } else {
                budget = RESCAN_ITEMS;
            }
            size_t hi = std::min(n, budget);
            const E& b = *static_cast<const E*>(g.base.get());
            scan_range(r, g, 0, hi, b, true);
        }
    }
    g.synced = steps;
    return &g;
}

template <class R, class I>
void touch_linear(const R& r, I idx) {
    if (no_region > 0) return;
    if constexpr (!std::is_integral_v<I>) return;
    if constexpr (std::is_signed_v<I>) {
        if (idx < 0) return;
    }
    size_t i = static_cast<size_t>(idx);
    size_t n = linear_len(r);
    if (i >= n) return;
    using Base = std::remove_cvref_t<R>;
    using E = typename elem_type_of<Base>::type;
    const void* key = static_cast<const void*>(std::addressof(r));
    auto& regs = regions();
    auto it = regs.find(key);
    if (it != regs.end()) {
        Region& g = it->second;
        if (g.bulk && i < g.len && g.active.size() <= MAX_ELEMENTS) {
            g.active.insert(i);
        }
        return;
    }
    if (n >= MAX_ELEMENTS) {
        Region& g = regs[key];
        g.len = n;
        g.bulk = true;
        g.pending = true;
        if constexpr (is_contiguous_linear<Base>::value) {
            g.data = linear_data(r);
            g.stride = linear_stride<Base>();
        }
        if constexpr (is_bits<Base>::value || std::is_same_v<Base, std::vector<bool>>) {
            bool last_val = linear_elem(r, n - 1);
            g.base = copy_base(last_val);
            g.base_text = compute_base_text(last_val);
        } else {
            const auto& last_val = linear_elem(r, n - 1);
            g.base = copy_base(last_val);
            g.base_text = compute_base_text(last_val);
        }
        g.active.insert(i);
        add_bulk_key(key);
    }
}

template <class P, class I>
void touch_ptr(const P* p, I idx) {
    if (no_region > 0 || !p) return;
    if constexpr (!std::is_integral_v<I>) return;
    if constexpr (std::is_signed_v<I>) {
        if (idx < 0) return;
    }
    if constexpr (!std::is_void_v<P>) {
        const char* addr = reinterpret_cast<const char*>(p);
        auto& keys = bulk_keys();
        auto& regs = regions();
        std::less<const char*> lt;
        for (const void* k : keys) {
            auto it = regs.find(k);
            if (it == regs.end()) continue;
            Region& g = it->second;
            if (!g.bulk || !g.data || g.stride != sizeof(P) || g.len == 0) continue;
            const char* end = g.data + g.len * g.stride;
            if (!lt(addr, g.data) && lt(addr, end)) {
                size_t diff = static_cast<size_t>(addr - g.data);
                if (diff % g.stride == 0) {
                    size_t pos = diff / g.stride + static_cast<size_t>(idx);
                    if (pos < g.len && g.active.size() <= MAX_ELEMENTS) {
                        g.active.insert(pos);
                    }
                    return;
                }
            }
        }
    }
}

template <class C, class I>
void touch(const C& c, const I& i) {
    using Base = std::remove_cvref_t<C>;
    if constexpr (!std::is_integral_v<std::remove_cvref_t<I>>) {
        return;
    } else if constexpr (Linear<Base>) {
        touch_linear(c, i);
    } else if constexpr (std::is_pointer_v<Base>) {
        touch_ptr(c, i);
    }
}

template <class C, class I>
constexpr decltype(auto) sub(C&& c, I&& i) {
    if (!std::is_constant_evaluated()) {
        touch(c, i);
    }
    return std::forward<C>(c)[std::forward<I>(i)];
}

inline void head(std::string& out, const char* kind, size_t n) {
    out += kind; out += '\t'; out += std::to_string(n); out += '\t';
}

template <class T> bool is_true_grid(const T& x, size_t& used_rows) {
    used_rows = 0;
    if constexpr (std::is_same_v<std::remove_cvref_t<T>, std::vector<bool>> || Keyed<T> || Mapped<T> || Text<T> || CharArray<T>) {
        return false;
    } else if constexpr (Ranged<T>) {
        using E = std::remove_cvref_t<decltype(*std::begin(x))>;
        size_t n = (size_t)std::distance(std::begin(x), std::end(x));
        if (n < 2 || n >= MAX_ELEMENTS) return false;
        if constexpr (Text<E>) {
            size_t used = 0, i = 0;
            for (const auto& e : x) { i++; if (!e.empty()) used = i; }
            if (used < 2) return false;
            size_t w = std::begin(x)->size();
            if (w < 2 || w >= MAX_ELEMENTS) return false;
            i = 0;
            for (const auto& e : x) if (i++ < used && e.size() != w) return false;
            used_rows = used;
            return true;
        } else if constexpr (Ranged<E> && !CharArray<E> && !Keyed<E> && !Mapped<E> && !Record<E> && !is_pair<E>::value && !is_tuple<E>::value && !std::is_same_v<E, std::vector<bool>>) {
            using EE = std::remove_cvref_t<decltype(*std::begin(*std::begin(x)))>;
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
                if (w == 0 || w >= MAX_ELEMENTS) return false;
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
    return std::max<size_t>(tot, 1);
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
    } else if constexpr (CharArray<T>) {
        size_t n = strnlen((const char*)x, std::extent_v<std::remove_cvref_t<T>>);
        if (n && (unsigned char)x[0] == 0xAA) n = 0;
        return depth == 0 ? n : 1;
    } else if constexpr (is_bits<T>::value) {
        if (Region* g = sync_region(x); g && g->bulk) {
            return std::max(g->active.size(), g->over_count);
        }
        return x.size();
    } else if constexpr (is_pair<T>::value) {
        size_t a = count_elements(x.first, depth + 1);
        if (a >= MAX_ELEMENTS) return a;
        return a + count_elements(x.second, depth + 1);
    } else if constexpr (is_tuple<T>::value) {
        size_t tot = 0;
        std::apply([&](const auto&... e) {
            (([&] { if (tot < MAX_ELEMENTS) tot += count_elements(e, depth + 1); }()), ...);
        }, x);
        return std::max<size_t>(tot, 1);
    } else if constexpr (is_stack<T>::value || is_queue<T>::value || is_heap<T>::value) {
        return count_elements(inside(x), depth);
    } else if constexpr (is_unique_ptr<T>::value || is_shared_ptr<T>::value) {
        using P = std::remove_cv_t<typename std::remove_cvref_t<T>::element_type>;
        if constexpr (Record<P>) return 1;
        else return x ? count_elements(*x, depth + 1) : 1;
    } else if constexpr (is_optional<T>::value) {
        return x.has_value() ? count_elements(*x, depth + 1) : 1;
    } else if constexpr (Record<T>) {
        return x.rp_count_(depth);
    } else if constexpr (Mapped<T>) {
        size_t base_n = x.size();
        if (base_n >= MAX_ELEMENTS) return base_n;
        size_t tot = 0;
        for (const auto& [k, v] : x) {
            size_t ek = 1;
            {
                NoRegionGuard nr;
                ek = std::max<size_t>(1, count_elements(k, depth + 1));
            }
            size_t ev = std::max<size_t>(1, count_elements(v, depth + 1));
            tot += ek + ev - 1;
            if (tot >= MAX_ELEMENTS) return std::max(tot, base_n);
        }
        return tot;
    } else if constexpr (Ranged<T>) {
        if constexpr (Linear<T>) {
            if (Region* g = sync_region(x); g && g->bulk) {
                if (g->active.size() >= MAX_ELEMENTS) return std::max(g->active.size(), g->over_count);
                size_t tot = 0;
                for (size_t idx : g->active) {
                    tot += std::max<size_t>(1, count_elements(linear_elem(x, idx), depth + 1));
                    if (tot >= MAX_ELEMENTS) return tot;
                }
                return tot;
            }
        }
        if constexpr (std::is_same_v<std::remove_cvref_t<T>, std::vector<bool>>) {
            return x.size();
        } else {
            if constexpr (Ranged<std::remove_cvref_t<decltype(*std::begin(x))>>) {
                size_t used_rows = 0;
                if (is_true_grid(x, used_rows)) {
                    size_t tot = 0, i = 0;
                    for (const auto& r : x) {
                        if (i++ >= used_rows) break;
                        tot += (size_t)std::distance(std::begin(r), std::end(r));
                    }
                    return tot;
                }
            }
            size_t base_n = (size_t)std::distance(std::begin(x), std::end(x));
            using E = std::remove_cvref_t<decltype(*std::begin(x))>;
            if constexpr (ScalarAtom<E>) {
                return base_n;
            } else {
                if (base_n >= MAX_ELEMENTS) return base_n;
                size_t tot = 0;
                for (const auto& e : x) {
                    if constexpr (Keyed<T>) {
                        NoRegionGuard nr;
                        tot += std::max<size_t>(1, count_elements(e, depth + 1));
                    } else {
                        tot += std::max<size_t>(1, count_elements(e, depth + 1));
                    }
                    if (tot >= MAX_ELEMENTS) return std::max(tot, base_n);
                }
                return tot;
            }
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
    else if constexpr (Text<T> || CharArray<T>) return "str";
    else if constexpr (is_bits<T>::value) return "seq";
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

struct HeapJob {
    const void* ptr;
    uint64_t oid;
    void (*emit)(const void*, std::string&, uint64_t);
};

inline std::unordered_map<const void*, uint64_t>& heap_oids() {
    static auto* m = new std::unordered_map<const void*, uint64_t>();
    return *m;
}

inline uint64_t& next_heap_oid() {
    static uint64_t n = 1;
    return n;
}

inline std::vector<HeapJob>& step_heap_queue() {
    static auto* q = new std::vector<HeapJob>();
    return *q;
}

inline std::unordered_set<const void*>& step_heap_seen() {
    static auto* s = new std::unordered_set<const void*>();
    return *s;
}

inline std::vector<int>& step_heap_ids() {
    static auto* v = new std::vector<int>();
    return *v;
}

inline uint64_t oid_of_ptr(const void* p) {
    auto& m = heap_oids();
    auto it = m.find(p);
    if (it != m.end()) return it->second;
    uint64_t id = next_heap_oid()++;
    m.emplace(p, id);
    return id;
}

inline int intern_body(std::string body) {
    if (body.empty()) body = "unset\t0\t";
    auto& cache = node_cache();
    auto it = cache.find(body);
    if (it != cache.end()) return it->second;
    int id = versions++;
    pending() += "N\t" + std::to_string(id) + "\t\t" + body + "\n";
    cache.emplace(std::move(body), id);
    return id;
}

template <class R> void emit_heap_record(const void* p, std::string& out, uint64_t oid) {
    std::string body;
    size_t n = 0;
    static_cast<const R*>(p)->rp_show_(body, n, 0);
    head(out, "rec", n);
    if (n > 0) { out += '\x01'; out += body; }
    out += "\toid=";
    out += std::to_string(oid);
}

template <class R> uint64_t enqueue_heap_record(const R* p) {
    const void* raw = static_cast<const void*>(p);
    uint64_t oid = oid_of_ptr(raw);
    auto& seen = step_heap_seen();
    if (seen.size() < 64 && seen.insert(raw).second) {
        step_heap_queue().push_back({raw, oid, &emit_heap_record<R>});
    }
    return oid;
}

template <class T> void format_value(const T& x, std::string& out, int depth);

template <class T> int emit_child(const T& x, int depth) {
    std::string body;
    format_value(x, body, depth);
    return intern_body(std::move(body));
}

template <class C> void format_seq_kids(std::string& out, const C& c, int depth) {
    if (std::begin(c) == std::end(c)) return;
    out += '\x01';
    size_t i = 0;
    for (auto&& e : c) {
        if (i++) out += ',';
        if constexpr (std::is_same_v<std::remove_cvref_t<C>, std::vector<bool>>) {
            bool b = (bool)e;
            out += std::to_string(emit_child(b, depth + 1));
        } else {
            out += std::to_string(emit_child(e, depth + 1));
        }
    }
}

inline std::string make_bulk_hint(const Region& g, bool dense, size_t m) {
    std::string h = "cap=" + std::to_string(g.len) + ";mode=" + (dense ? "dense" : "sparse");
    if (!g.base_text.empty()) {
        h += ";base=" + g.base_text;
    }
    if (dense && g.active.size() != m) {
        h += ";act=";
        size_t i = 0;
        for (size_t idx : g.active) {
            if (idx >= m) break;
            if (i++) h += ',';
            h += std::to_string(idx);
        }
    }
    return h;
}

template <class R> void format_bulk(const R& x, const Region& g, std::string& out, int depth) {
    size_t m = g.active.empty() ? 0 : *g.active.rbegin() + 1;
    bool dense = m < MAX_ELEMENTS;
    std::string hint = make_bulk_hint(g, dense, m);
    if (!dense) {
        head(out, "map", g.active.size());
        if (!g.active.empty()) {
            out += '\x01';
            size_t i = 0;
            for (size_t idx : g.active) {
                if (i++) out += '\x1f';
                out += std::to_string(emit_child(idx, depth + 1));
                out += '\x1d';
                out += std::to_string(emit_child(linear_elem(x, idx), depth + 1));
            }
        }
        out += '\t';
        out += hint;
        return;
    }
    using Base = std::remove_cvref_t<R>;
    using E = typename elem_type_of<Base>::type;
    if constexpr (Linear<E>) {
        using EE = typename elem_type_of<E>::type;
        if constexpr (ScalarAtom<EE>) {
            if (m > 0) {
                size_t C = 0;
                bool ok = true;
                for (size_t i = 0; i < m; i++) {
                    const auto& row = linear_elem(x, i);
                    Region* rg = sync_region(row);
                    size_t rw = (rg && rg->bulk) ? (rg->active.empty() ? 0 : *rg->active.rbegin() + 1) : linear_len(row);
                    if (rw > C) C = rw;
                }
                if (C == 0 || m * C >= MAX_ELEMENTS) ok = false;
                if (ok) {
                    for (size_t i = 0; i < m; i++) {
                        if (linear_len(linear_elem(x, i)) < C) { ok = false; break; }
                    }
                }
                if (ok) {
                    head(out, "grid", m);
                    out += '\x01';
                    for (size_t i = 0; i < m; i++) {
                        if (i) out += '\x1e';
                        const auto& row = linear_elem(x, i);
                        for (size_t j = 0; j < C; j++) {
                            if (j) out += ',';
                            out += std::to_string(emit_child(linear_elem(row, j), depth + 1));
                        }
                    }
                    out += '\t';
                    out += hint;
                    return;
                }
            }
        }
    }
    head(out, "seq", m);
    if (m > 0) {
        out += '\x01';
        for (size_t i = 0; i < m; i++) {
            if (i) out += ',';
            out += std::to_string(emit_child(linear_elem(x, i), depth + 1));
        }
    }
    out += '\t';
    out += hint;
}

template <class T> void format_value(const T& x, std::string& out, int depth) {
    if (depth > MAX_DEPTH) {
        head(out, "str", 1);
        out += "…";
        return;
    }
    if constexpr (std::is_pointer_v<T>) {
        if (depth == 0 && untouched(x)) { head(out, "unset", 0); return; }
        head(out, "ptr", 1);
        if (untouched(x)) {
            out += '?';
            return;
        }
        using P = std::remove_cv_t<std::remove_pointer_t<T>>;
        if constexpr (Record<P>) {
            if (!x) {
                out += "null";
            } else {
                out += '@';
                out += std::to_string(enqueue_heap_record<P>(x));
            }
        } else {
            put_scalar(out, x);
        }
    } else if constexpr (std::is_same_v<T, bool> || Whole<T> || std::is_enum_v<T> || std::is_floating_point_v<T>) {
        if (depth == 0 && untouched(x)) { head(out, "unset", 0); return; }
        head(out, std::is_same_v<T, bool> ? "bool" : std::is_floating_point_v<T> ? "float" : "int", 1);
        if (untouched(x)) out += '?'; else put_scalar(out, x);
    } else if constexpr (Char<T>) {
        if (depth == 0 && (unsigned char)x == 0xAA) { head(out, "unset", 0); return; }
        head(out, "char", 1);
        put_single_char(out, (unsigned char)x);
    } else if constexpr (Text<T>) {
        head(out, "str", x.size());
        put_text(out, x, depth == 0 ? MAX_ELEMENTS : MAX_TEXT);
    } else if constexpr (CharArray<T>) {
        size_t n = strnlen((const char*)x, std::extent_v<std::remove_cvref_t<T>>);
        if (n && (unsigned char)x[0] == 0xAA) n = 0;
        head(out, "str", n);
        put_text(out, std::string_view((const char*)x, n), depth == 0 ? MAX_ELEMENTS : MAX_TEXT);
    } else if constexpr (is_bits<T>::value) {
        if (Region* g = sync_region(x); g && g->bulk) {
            format_bulk(x, *g, out, depth);
            return;
        }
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
        const auto& c = inside(x);
        head(out, "heap", c.size());
        format_seq_kids(out, c, depth);
    } else if constexpr (is_unique_ptr<T>::value || is_shared_ptr<T>::value) {
        using P = std::remove_cv_t<typename std::remove_cvref_t<T>::element_type>;
        if (!x) {
            head(out, "ptr", 1);
            out += "null";
        } else if constexpr (Record<P>) {
            head(out, "ptr", 1);
            out += '@';
            out += std::to_string(enqueue_heap_record<P>(x.get()));
        } else {
            format_value(*x, out, depth);
        }
    } else if constexpr (is_optional<T>::value) {
        if (!x.has_value()) {
            head(out, "ptr", 1);
            out += "null";
        } else {
            format_value(*x, out, depth);
        }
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
                int kid = 0;
                {
                    NoRegionGuard nr;
                    kid = emit_child(k, depth + 1);
                }
                out += std::to_string(kid);
                out += '\x1d';
                out += std::to_string(emit_child(v, depth + 1));
            }
        }
    } else if constexpr (Keyed<T>) {
        head(out, "set", x.size());
        NoRegionGuard nr;
        format_seq_kids(out, x, depth);
    } else if constexpr (Ranged<T>) {
        if constexpr (Linear<T>) {
            if (Region* g = sync_region(x); g && g->bulk) {
                format_bulk(x, *g, out, depth);
                return;
            }
        }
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
    using Base = std::remove_cvref_t<C>;
    if constexpr (Record<Base>) {
        return obj.rp_locate_(it_tag, it_ptr, hit, depth);
    } else if constexpr (is_pair<Base>::value) {
        hit.path.push_back(0);
        if (locate_in(obj.first, it_tag, it_ptr, hit, depth + 1)) return true;
        hit.path.back() = 1;
        if (locate_in(obj.second, it_tag, it_ptr, hit, depth + 1)) return true;
        hit.path.pop_back();
        return false;
    } else if constexpr (is_tuple<Base>::value) {
        bool found = false;
        size_t idx = 0;
        std::apply([&](const auto&... e) {
            (([&] {
                if (!found) {
                    hit.path.push_back(idx);
                    if (locate_in(e, it_tag, it_ptr, hit, depth + 1)) found = true;
                    else hit.path.pop_back();
                }
                idx++;
            }()), ...);
        }, obj);
        return found;
    } else if constexpr (Ranged<Base> && !Text<Base> && !CharArray<Base>) {
        if constexpr (!std::is_array_v<Base>) {
            auto emit_elem = [&](auto&& val) -> int {
                if constexpr (std::is_same_v<Base, std::vector<bool>>) {
                    bool b = (bool)val;
                    return emit_child(b, 0);
                } else {
                    return emit_child(val, 0);
                }
            };
            auto check_fwd = [&]<class It>(auto begin_it, auto end_it) -> bool {
                if (it_tag != type_tag<It>()) return false;
                const It& target = *static_cast<const It*>(it_ptr);
                if constexpr (std::contiguous_iterator<It>) {
                    size_t n = static_cast<size_t>(end_it - begin_it);
                    auto p_begin = std::to_address(begin_it);
                    auto p_end = p_begin + n;
                    auto p_tgt = std::to_address(target);
                    using Ptr = decltype(p_begin);
                    std::less<Ptr> lt;
                    if (!lt(p_tgt, p_begin) && lt(p_tgt, p_end)) {
                        size_t idx = static_cast<size_t>(p_tgt - p_begin);
                        hit.state = "at";
                        hit.path.push_back(idx);
                        hit.elem_node = emit_elem(*(begin_it + idx));
                        return true;
                    }
                    if (p_tgt == p_end) {
                        hit.state = "end";
                        return true;
                    }
                    return false;
                } else if constexpr (std::random_access_iterator<It>) {
                    size_t n = static_cast<size_t>(end_it - begin_it);
                    auto diff = target - begin_it;
                    if (diff >= 0 && static_cast<size_t>(diff) < n && begin_it + diff == target) {
                        size_t idx = static_cast<size_t>(diff);
                        hit.state = "at";
                        hit.path.push_back(idx);
                        hit.elem_node = emit_elem(*(begin_it + idx));
                        return true;
                    }
                    if (diff >= 0 && static_cast<size_t>(diff) == n && target == end_it) {
                        hit.state = "end";
                        return true;
                    }
                    return false;
                } else {
                    size_t idx = 0;
                    for (auto cur = begin_it; cur != end_it; ++cur, ++idx) {
                        if (cur == target) {
                            hit.state = "at";
                            hit.path.push_back(idx);
                            hit.elem_node = emit_elem(*cur);
                            return true;
                        }
                    }
                    if (target == end_it) {
                        hit.state = "end";
                        return true;
                    }
                    return false;
                }
            };
            if constexpr (requires { typename Base::iterator; obj.begin(); obj.end(); }) {
                if (check_fwd.template operator()<typename Base::iterator>(obj.begin(), obj.end())) return true;
            }
            if constexpr (requires { typename Base::const_iterator; obj.cbegin(); obj.cend(); }) {
                if (!std::is_same_v<typename Base::const_iterator, typename Base::iterator>) {
                    if (check_fwd.template operator()<typename Base::const_iterator>(obj.cbegin(), obj.cend())) return true;
                }
            }
            if constexpr (requires { typename Base::reverse_iterator; obj.rbegin(); obj.rend(); }) {
                if (it_tag == type_tag<typename Base::reverse_iterator>()) {
                    const auto& target = *static_cast<const typename Base::reverse_iterator*>(it_ptr);
                    size_t total = (size_t)std::distance(obj.begin(), obj.end());
                    size_t ridx = 0;
                    for (auto cur = obj.rbegin(); cur != obj.rend(); ++cur, ++ridx) {
                        if (cur == target) {
                            hit.state = "at";
                            hit.path.push_back(total - 1 - ridx);
                            hit.elem_node = emit_elem(*cur);
                            return true;
                        }
                    }
                    if (target == obj.rend()) { hit.state = "rend"; return true; }
                }
            }
            if constexpr (requires { typename Base::const_reverse_iterator; obj.crbegin(); obj.crend(); }) {
                if (!std::is_same_v<typename Base::const_reverse_iterator, typename Base::reverse_iterator>) {
                    if (it_tag == type_tag<typename Base::const_reverse_iterator>()) {
                        const auto& target = *static_cast<const typename Base::const_reverse_iterator*>(it_ptr);
                        size_t total = (size_t)std::distance(obj.begin(), obj.end());
                        size_t ridx = 0;
                        for (auto cur = obj.crbegin(); cur != obj.crend(); ++cur, ++ridx) {
                            if (cur == target) {
                                hit.state = "at";
                                hit.path.push_back(total - 1 - ridx);
                                hit.elem_node = emit_elem(*cur);
                                return true;
                            }
                        }
                        if (target == obj.crend()) { hit.state = "rend"; return true; }
                    }
                }
            }
        }
        if constexpr (!std::is_same_v<Base, std::vector<bool>>) {
            if constexpr (Mapped<Base>) {
                size_t idx = 0;
                for (const auto& [k, v] : obj) {
                    hit.path.push_back(idx);
                    if (locate_in(v, it_tag, it_ptr, hit, depth + 1)) return true;
                    hit.path.pop_back();
                    idx++;
                }
            } else {
                using E = std::remove_cvref_t<decltype(*std::begin(obj))>;
                if constexpr ((Ranged<E> && !Text<E> && !CharArray<E>) || Record<E> || is_pair<E>::value || is_tuple<E>::value) {
                    if constexpr (Linear<Base>) {
                        if (Region* g = sync_region(obj); g && g->bulk) {
                            for (size_t idx : g->active) {
                                hit.path.push_back(idx);
                                if (locate_in(linear_elem(obj, idx), it_tag, it_ptr, hit, depth + 1)) return true;
                                hit.path.pop_back();
                            }
                            return false;
                        }
                    }
                    if constexpr (Keyed<Base>) {
                        NoRegionGuard nr;
                        size_t idx = 0;
                        for (const auto& elem : obj) {
                            hit.path.push_back(idx);
                            if (locate_in(elem, it_tag, it_ptr, hit, depth + 1)) return true;
                            hit.path.pop_back();
                            idx++;
                        }
                    } else {
                        size_t idx = 0;
                        for (const auto& elem : obj) {
                            hit.path.push_back(idx);
                            if (locate_in(elem, it_tag, it_ptr, hit, depth + 1)) return true;
                            hit.path.pop_back();
                            idx++;
                        }
                    }
                }
            }
        }
    }
    return false;
}

template <class T> bool locate_slot(const void* p, const void* it_tag, const void* it_ptr, IterHit& hit) {
    return locate_in(*static_cast<const T*>(p), it_tag, it_ptr, hit, 0);
}

inline void write_iter_hit(const char* target_name, const IterHit& hit, std::string& out) {
    head(out, "iter", hit.state && !std::strcmp(hit.state, "at") ? 1 : 0);
    out += hit.state;
    out += '\x1f';
    out += target_name;
    out += '\x1f';
    for (size_t i = 0; i < hit.path.size(); i++) {
        if (i) out += ',';
        out += std::to_string(hit.path[i]);
    }
    if (hit.elem_node >= 0) {
        out += '\x1f';
        out += std::to_string(hit.elem_node);
    }
}

template <class It> void show_iter_slot(const void* p, const std::vector<size_t>& visible, std::string& out) {
    const It& it = *static_cast<const It*>(p);
    if (untouched(it)) { head(out, "unset", 0); return; }
    const void* tag = type_tag<It>();
    auto& vs = slots();
    for (size_t idx : visible) {
        Slot& c = vs[idx];
        if (c.is_iter || !c.locate) continue;
        IterHit hit;
        if (c.locate(c.at, tag, p, hit)) {
            write_iter_hit(c.name, hit, out);
            return;
        }
    }
    for (size_t idx = vs.size(); idx-- > 0;) {
        Slot& c = vs[idx];
        if (c.is_iter || !c.locate || std::find(visible.begin(), visible.end(), idx) != visible.end()) continue;
        IterHit hit;
        if (c.locate(c.at, tag, p, hit)) {
            write_iter_hit(c.name, hit, out);
            return;
        }
    }
    if constexpr (std::default_initializable<It> && std::equality_comparable<It>) {
        if (it == It{}) { head(out, "iter", 0); out += "null"; return; }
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
        constexpr size_t span = std::is_array_v<std::remove_cvref_t<T>> ? sizeof(std::remove_cvref_t<T>) : 0;
        const void* addr = static_cast<const void*>(std::addressof(x));
        if constexpr (IterLike<T>) {
            tracked = true;
            slots().push_back({name, addr, true, &count_slot<T>, &tag_slot<T>, nullptr, nullptr, &show_iter_slot<T>, span, calls().empty() ? 0 : calls().back().id, "", -1});
        } else if constexpr (!ScalarAtom<T>) {
            tracked = true;
            erase_region(addr, span);
            slots().push_back({name, addr, false, &count_slot<T>, &tag_slot<T>, &show<T>, &locate_slot<T>, nullptr, span, calls().empty() ? 0 : calls().back().id, "", -1});
        }
    }
    ~ConstVar() {
        if (tracked && !slots().empty()) {
            const void* addr = slots().back().at;
            size_t span = slots().back().span_bytes;
            slots().pop_back();
            erase_region(addr, span);
        }
    }
    ConstVar(const ConstVar&) = delete;
};

struct Var {
    template <class T> Var(const char* name, const T& x) {
        constexpr size_t span = std::is_array_v<std::remove_cvref_t<T>> ? sizeof(std::remove_cvref_t<T>) : 0;
        const void* addr = static_cast<const void*>(std::addressof(x));
        if constexpr (IterLike<T>) {
            slots().push_back({name, addr, true, &count_slot<T>, &tag_slot<T>, nullptr, nullptr, &show_iter_slot<T>, span, calls().empty() ? 0 : calls().back().id, "", -1});
        } else {
            erase_region(addr, span);
            slots().push_back({name, addr, false, &count_slot<T>, &tag_slot<T>, &show<T>, &locate_slot<T>, nullptr, span, calls().empty() ? 0 : calls().back().id, "", -1});
        }
    }
    ~Var() {
        if (!slots().empty()) {
            const void* addr = slots().back().at;
            size_t span = slots().back().span_bytes;
            slots().pop_back();
            erase_region(addr, span);
        }
    }
    Var(const Var&) = delete;
};

// Records the state just before `line` runs. Always true, so it can lead a condition.
inline bool at(int line) {
    if (done) return true;
    int fault_line = last_line > 0 ? last_line : line;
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
    step_heap_queue().clear();
    step_heap_seen().clear();
    step_heap_ids().clear();
    for (size_t idx : visible) {
        Slot& s = vs[idx];
        if (s.is_iter) continue;
        size_t n = s.count(s.at);
        if (n >= MAX_ELEMENTS) {
            last_line = fault_line;
            auto rit = regions().find(s.at);
            const char* cause = "grew";
            size_t cap = n;
            if (rit != regions().end() && rit->second.bulk) {
                cause = rit->second.filled ? "filled" : "used";
                cap = rit->second.len;
            } else if (rit != regions().end()) {
                cap = rit->second.len;
            }
            finish_overload(s.name, s.kind_tag(s.at), n, cap, cause);
        }
        now.clear();
        s.show(s.at, now);
        if (now.empty()) continue;
        if (s.version < 0 || now != s.last) {
            s.last = now;
            s.version = versions++;
            pending() += "N\t" + std::to_string(s.version) + "\t" + s.name + "\t" + now + "\n";
        }
    }
    last_line = line;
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
    for (size_t qi = 0; qi < step_heap_queue().size() && step_heap_ids().size() < 64; ++qi) {
        HeapJob job = step_heap_queue()[qi];
        std::string hbody;
        job.emit(job.ptr, hbody, job.oid);
        int hid = intern_body(std::move(hbody));
        step_heap_ids().push_back(hid);
    }
    std::string heap_list;
    for (size_t i = 0; i < step_heap_ids().size(); ++i) {
        if (i) heap_list += ',';
        heap_list += std::to_string(step_heap_ids()[i]);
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
    uint64_t fid = cs.empty() ? 0 : cs.back().id;
    // Two checks of the same line with nothing in between look like one step.
    static std::string& before = *new std::string;
    std::string step = "S\t" + std::to_string(line) + "\t" + std::to_string(cs.size()) + "\t" + std::to_string(printed()) + "\t" + path + "\t" + list + "\t" + std::to_string(fid);
    if (!heap_list.empty()) {
        step += "\t";
        step += heap_list;
    }
    step += "\n";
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
