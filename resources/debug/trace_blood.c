// C runtime for traced Blood programs, linked via package.blood FFI.
// Writes the tab-separated N/S/E wire format parsed by pkg/judge/trace.blood.
#include <errno.h>
#include <fcntl.h>
#include <inttypes.h>
#include <math.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

enum {
    RP_MAX_STEPS = 3000,
    RP_MAX_ELEMENTS = 512,
    RP_RESCAN_BYTES = 128u << 10,
    RP_RESCAN_ITEMS = 2048,
    RP_MAX_FRAMES = 4096,
};

static const size_t RP_MAX_TRACE = (size_t)32u << 20;

typedef struct {
    char *data;
    size_t len;
    size_t cap;
} SBuf;

static void sb_reserve(SBuf *b, size_t extra) {
    if (b->len + extra + 1 <= b->cap) return;
    size_t ncap = b->cap ? b->cap * 2 : 256;
    while (ncap < b->len + extra + 1) ncap *= 2;
    char *p = (char *)realloc(b->data, ncap);
    if (!p) _exit(1);
    b->data = p;
    b->cap = ncap;
}

static void sb_append(SBuf *b, const char *s, size_t n) {
    if (!n) return;
    sb_reserve(b, n);
    memcpy(b->data + b->len, s, n);
    b->len += n;
    b->data[b->len] = '\0';
}

static void sb_cstr(SBuf *b, const char *s) {
    sb_append(b, s, strlen(s));
}

static void sb_char(SBuf *b, char c) {
    sb_reserve(b, 1);
    b->data[b->len++] = c;
    b->data[b->len] = '\0';
}

static void sb_u64(SBuf *b, uint64_t v) {
    char tmp[32];
    int n = snprintf(tmp, sizeof(tmp), "%" PRIu64, v);
    if (n > 0) sb_append(b, tmp, (size_t)n);
}

static void sb_clear(SBuf *b) {
    b->len = 0;
    if (b->data) b->data[0] = '\0';
}

static void sb_free(SBuf *b) {
    free(b->data);
    b->data = NULL;
    b->len = 0;
    b->cap = 0;
}

static uint64_t fnv1a(const void *data, size_t len) {
    const uint8_t *p = (const uint8_t *)data;
    uint64_t h = 14695981039346656037ULL;
    for (size_t i = 0; i < len; i++) {
        h ^= p[i];
        h *= 1099511628211ULL;
    }
    return h ? h : 1;
}

typedef struct {
    char *key;
    size_t key_len;
    uint64_t hash;
    uint64_t id;
} CacheEntry;

typedef struct {
    CacheEntry *entries;
    size_t cap;
    size_t len;
} NodeCache;

typedef struct {
    char name[64];
    uint64_t id;
} Frame;

typedef struct {
    uint64_t frame_id;
    char *name;
    size_t name_len;
    char *last;
    size_t last_len;
    int64_t version;
    uint64_t prev_ptr;
    size_t prev_len;
} VarSlot;

typedef struct {
    uint64_t key;
    size_t len;
    size_t prev_scan_lo;
    bool bulk;
    bool filled;
    bool pending;
    uint64_t synced_epoch;
    uint8_t base_bytes[16];
    size_t elem_size;
    char base_text[64];
    uint64_t active[RP_MAX_ELEMENTS + 2];
    size_t active_len;
    size_t over_count;
} Region;

static int trace_fd = -1;
static bool done = false;
static uint64_t versions = 0;
static uint64_t steps = 0;
static uint64_t step_epoch = 0;
static uint64_t cur_line = 0;
static uint64_t last_line = 0;
static uint64_t fault_line = 0;
static uint64_t next_frame_id = 1;
static size_t written = 0;

static SBuf pending_out = {0};
static SBuf prev_step = {0};
static NodeCache node_cache = {0};

static Frame frames[RP_MAX_FRAMES];
static size_t frame_depth = 0;

static VarSlot *slots = NULL;
static size_t slots_len = 0;
static size_t slots_cap = 0;

static uint64_t *step_ids = NULL;
static size_t *step_slot_idxs = NULL;
static size_t step_ids_len = 0;
static size_t step_ids_cap = 0;

static Region *regions = NULL;
static size_t regions_len = 0;
static size_t regions_cap = 0;

static void write_all(int fd, const char *buf, size_t len) {
    size_t off = 0;
    while (off < len) {
        ssize_t n = write(fd, buf + off, len - off);
        if (n <= 0) {
            if (n < 0 && errno == EINTR) continue;
            break;
        }
        off += (size_t)n;
    }
}

static void flush_trace(void) {
    if (trace_fd < 0 || pending_out.len == 0) return;
    write_all(trace_fd, pending_out.data, pending_out.len);
    written += pending_out.len;
    sb_clear(&pending_out);
}

static uint64_t printed_bytes(void) {
    fflush(stdout);
    off_t n = lseek(1, 0, SEEK_CUR);
    return n < 0 ? 0 : (uint64_t)n;
}

static void finish_record(const char *how, uint64_t line, const char *why, size_t why_len) {
    if (done) return;
    uint64_t out = printed_bytes();
    done = true;
    sb_cstr(&pending_out, "E\t");
    sb_cstr(&pending_out, how);
    sb_char(&pending_out, '\t');
    sb_u64(&pending_out, line);
    sb_char(&pending_out, '\t');
    sb_u64(&pending_out, out);
    sb_char(&pending_out, '\t');
    if (why && why_len) sb_append(&pending_out, why, why_len);
    sb_char(&pending_out, '\n');
    flush_trace();
}

static void on_atexit(void) {
    if (trace_fd >= 0 && !done) {
        finish_record("ok", last_line, "", 0);
    }
}

static void ensure_open(void) {
    if (trace_fd >= 0) return;
    trace_fd = open("trace.txt", O_WRONLY | O_CREAT | O_TRUNC, 0644);
    atexit(on_atexit);
}

static void nc_grow(void) {
    size_t ncap = node_cache.cap ? node_cache.cap * 2 : 1024;
    CacheEntry *ne = (CacheEntry *)calloc(ncap, sizeof(CacheEntry));
    if (!ne) _exit(1);
    for (size_t i = 0; i < node_cache.cap; i++) {
        CacheEntry *e = &node_cache.entries[i];
        if (!e->key) continue;
        size_t mask = ncap - 1;
        size_t idx = (size_t)e->hash & mask;
        while (ne[idx].key) idx = (idx + 1) & mask;
        ne[idx] = *e;
    }
    free(node_cache.entries);
    node_cache.entries = ne;
    node_cache.cap = ncap;
}

static uint64_t intern_child(const char *full, size_t full_len) {
    if ((node_cache.len + 1) * 10 >= node_cache.cap * 7) nc_grow();
    uint64_t h = fnv1a(full, full_len);
    size_t mask = node_cache.cap - 1;
    size_t idx = (size_t)h & mask;
    while (node_cache.entries[idx].key) {
        CacheEntry *e = &node_cache.entries[idx];
        if (e->hash == h && e->key_len == full_len && memcmp(e->key, full, full_len) == 0) {
            return e->id;
        }
        idx = (idx + 1) & mask;
    }
    uint64_t id = versions++;
    sb_cstr(&pending_out, "N\t");
    sb_u64(&pending_out, id);
    sb_cstr(&pending_out, "\t\t");
    sb_append(&pending_out, full, full_len);
    sb_char(&pending_out, '\n');

    char *copy = (char *)malloc(full_len + 1);
    if (!copy) _exit(1);
    memcpy(copy, full, full_len);
    copy[full_len] = '\0';
    node_cache.entries[idx].key = copy;
    node_cache.entries[idx].key_len = full_len;
    node_cache.entries[idx].hash = h;
    node_cache.entries[idx].id = id;
    node_cache.len++;
    return id;
}

static uint64_t cur_frame_id(void) {
    return frame_depth > 0 ? frames[frame_depth - 1].id : 0;
}

static size_t find_or_add_slot(uint64_t fid, const char *name, size_t nlen) {
    for (size_t i = 0; i < slots_len; i++) {
        if (slots[i].frame_id == fid && slots[i].name_len == nlen &&
            memcmp(slots[i].name, name, nlen) == 0) {
            return i;
        }
    }
    if (slots_len == slots_cap) {
        slots_cap = slots_cap ? slots_cap * 2 : 64;
        slots = (VarSlot *)realloc(slots, slots_cap * sizeof(VarSlot));
        if (!slots) _exit(1);
    }
    VarSlot *s = &slots[slots_len];
    memset(s, 0, sizeof(*s));
    s->frame_id = fid;
    s->name = (char *)malloc(nlen + 1);
    if (!s->name) _exit(1);
    memcpy(s->name, name, nlen);
    s->name[nlen] = '\0';
    s->name_len = nlen;
    s->version = -1;
    return slots_len++;
}

static void record_step_slot(size_t slot_idx, uint64_t ver) {
    for (size_t i = 0; i < step_ids_len; i++) {
        if (step_slot_idxs[i] == slot_idx) {
            step_ids[i] = ver;
            return;
        }
    }
    if (step_ids_len == step_ids_cap) {
        step_ids_cap = step_ids_cap ? step_ids_cap * 2 : 32;
        step_ids = (uint64_t *)realloc(step_ids, step_ids_cap * sizeof(uint64_t));
        step_slot_idxs = (size_t *)realloc(step_slot_idxs, step_ids_cap * sizeof(size_t));
        if (!step_ids || !step_slot_idxs) _exit(1);
    }
    step_slot_idxs[step_ids_len] = slot_idx;
    step_ids[step_ids_len] = ver;
    step_ids_len++;
}

static void emit_top_var(size_t slot_idx, const char *full, size_t full_len) {
    VarSlot *s = &slots[slot_idx];
    if (s->version < 0 || s->last_len != full_len || memcmp(s->last, full, full_len) != 0) {
        free(s->last);
        s->last = (char *)malloc(full_len + 1);
        if (!s->last) _exit(1);
        memcpy(s->last, full, full_len);
        s->last[full_len] = '\0';
        s->last_len = full_len;
        s->version = (int64_t)(versions++);

        sb_cstr(&pending_out, "N\t");
        sb_u64(&pending_out, (uint64_t)s->version);
        sb_char(&pending_out, '\t');
        sb_append(&pending_out, s->name, s->name_len);
        sb_char(&pending_out, '\t');
        sb_append(&pending_out, full, full_len);
        sb_char(&pending_out, '\n');
    }
    record_step_slot(slot_idx, (uint64_t)s->version);
}

static Region *find_region(uint64_t key) {
    for (size_t i = 0; i < regions_len; i++) {
        if (regions[i].key == key) return &regions[i];
    }
    return NULL;
}

static Region *find_or_add_region(uint64_t key) {
    Region *r = find_region(key);
    if (r) return r;
    if (regions_len == regions_cap) {
        regions_cap = regions_cap ? regions_cap * 2 : 32;
        regions = (Region *)realloc(regions, regions_cap * sizeof(Region));
        if (!regions) _exit(1);
    }
    r = &regions[regions_len++];
    memset(r, 0, sizeof(*r));
    r->key = key;
    return r;
}

static void erase_region_key(uint64_t key) {
    for (size_t i = 0; i < regions_len; i++) {
        if (regions[i].key == key) {
            regions[i] = regions[regions_len - 1];
            regions_len--;
            return;
        }
    }
}

static bool any_slot_holds_key(uint64_t key) {
    for (size_t i = 0; i < slots_len; i++) {
        if (slots[i].prev_ptr == key) return true;
    }
    return false;
}

static bool region_insert_active(Region *g, uint64_t idx, bool from_scan) {
    size_t lo = 0, hi = g->active_len;
    while (lo < hi) {
        size_t mid = lo + (hi - lo) / 2;
        if (g->active[mid] < idx) lo = mid + 1;
        else hi = mid;
    }
    if (lo < g->active_len && g->active[lo] == idx) return false;
    if (g->active_len <= RP_MAX_ELEMENTS) {
        if (lo < g->active_len) {
            memmove(&g->active[lo + 1], &g->active[lo], (g->active_len - lo) * sizeof(uint64_t));
        }
        g->active[lo] = idx;
        g->active_len++;
        if (g->active_len > g->over_count) g->over_count = g->active_len;
        if (from_scan && g->active_len > RP_MAX_ELEMENTS) g->filled = true;
    } else {
        g->over_count++;
        if (from_scan) g->filled = true;
    }
    return true;
}

static void region_trim_active(Region *g, size_t new_len) {
    while (g->active_len > 0 && g->active[g->active_len - 1] >= new_len) {
        g->active_len--;
    }
}

static void sanitize_hint(const char *src, size_t slen, char *dst, size_t dcap) {
    size_t o = 0;
    for (size_t i = 0; i < slen && o + 1 < dcap; i++) {
        char c = src[i];
        if (c == '\t' || c == '\n' || c == ';' || c == '=' || c == '\r') c = '?';
        dst[o++] = c;
    }
    dst[o] = '\0';
}

static void make_bulk_hint(const Region *g, bool dense, size_t m, SBuf *out) {
    sb_cstr(out, "cap=");
    sb_u64(out, (uint64_t)g->len);
    sb_cstr(out, dense ? ";mode=dense" : ";mode=sparse");
    if (g->base_text[0]) {
        sb_cstr(out, ";base=");
        sb_cstr(out, g->base_text);
    }
    if (dense && g->active_len != m) {
        sb_cstr(out, ";act=");
        size_t emitted = 0;
        for (size_t i = 0; i < g->active_len; i++) {
            if (g->active[i] >= m) break;
            if (emitted++) sb_char(out, ',');
            sb_u64(out, g->active[i]);
        }
    }
}

void rp_overload(const uint8_t *name, size_t name_len, const uint8_t *kind, size_t kind_len,
                 uint64_t count, uint64_t cap, uint8_t cause) {
    ensure_open();
    const char *cause_str = cause == 1 ? "used" : (cause == 2 ? "filled" : "grew");
    SBuf msg = {0};
    sb_append(&msg, (const char *)name, name_len);
    sb_char(&msg, '\x1f');
    sb_append(&msg, (const char *)kind, kind_len);
    sb_char(&msg, '\x1f');
    sb_u64(&msg, count);
    sb_char(&msg, '\x1f');
    sb_u64(&msg, cap);
    sb_char(&msg, '\x1f');
    sb_cstr(&msg, cause_str);
    uint64_t fl = fault_line > 0 ? fault_line : (last_line > 0 ? last_line : cur_line);
    finish_record("overload", fl, msg.data, msg.len);
    sb_free(&msg);
    _exit(0);
}

static size_t frame_overflow = 0;

void rp_frame_enter(const uint8_t *name, size_t name_len) {
    ensure_open();
    if (frame_depth >= RP_MAX_FRAMES) {
        frame_overflow++;
        return;
    }
    Frame *f = &frames[frame_depth++];
    size_t n = name_len < sizeof(f->name) - 1 ? name_len : sizeof(f->name) - 1;
    memcpy(f->name, name, n);
    f->name[n] = '\0';
    f->id = next_frame_id++;
}

void rp_frame_leave(void) {
    if (frame_overflow > 0) {
        frame_overflow--;
        return;
    }
    if (frame_depth == 0) return;
    uint64_t fid = frames[frame_depth - 1].id;
    frame_depth--;

    size_t freed_cap = 64;
    uint64_t *freed_keys = (uint64_t *)malloc(freed_cap * sizeof(uint64_t));
    size_t freed_len = 0;
    size_t write_i = 0;
    for (size_t i = 0; i < slots_len; i++) {
        if (slots[i].frame_id == fid) {
            if (slots[i].prev_ptr != 0 && freed_keys) {
                if (freed_len == freed_cap) {
                    size_t ncap = freed_cap * 2;
                    uint64_t *p = (uint64_t *)realloc(freed_keys, ncap * sizeof(uint64_t));
                    if (p) {
                        freed_keys = p;
                        freed_cap = ncap;
                    }
                }
                if (freed_len < freed_cap) {
                    freed_keys[freed_len++] = slots[i].prev_ptr;
                }
            }
            free(slots[i].name);
            free(slots[i].last);
        } else {
            if (write_i != i) slots[write_i] = slots[i];
            write_i++;
        }
    }
    slots_len = write_i;

    for (size_t i = 0; i < freed_len; i++) {
        if (!any_slot_holds_key(freed_keys[i])) {
            erase_region_key(freed_keys[i]);
        }
    }
    free(freed_keys);
    for (size_t i = 0; i < regions_len;) {
        if ((regions[i].key >> 32) == fid && (regions[i].key & 0xFFFFFFFFULL) < 0x100000ULL) {
            regions[i] = regions[regions_len - 1];
            regions_len--;
        } else {
            i++;
        }
    }
}

void rp_finish_ok(void) {
    if (trace_fd >= 0 && !done) {
        finish_record("ok", last_line, "", 0);
    }
}

void rp_step_begin(uint64_t line) {
    ensure_open();
    if (done) return;
    fault_line = last_line > 0 ? last_line : line;
    cur_line = line;
    step_ids_len = 0;
    step_epoch++;
}

void rp_step_end(void) {
    if (done) return;
    last_line = cur_line;

    SBuf line = {0};
    sb_cstr(&line, "S\t");
    sb_u64(&line, cur_line);
    sb_char(&line, '\t');
    sb_u64(&line, (uint64_t)frame_depth);
    sb_char(&line, '\t');
    sb_u64(&line, printed_bytes());
    sb_char(&line, '\t');
    size_t start = frame_depth > 6 ? frame_depth - 6 : 0;
    for (size_t i = start; i < frame_depth; i++) {
        if (i > start) sb_char(&line, '>');
        sb_cstr(&line, frames[i].name);
    }
    sb_char(&line, '\t');
    for (size_t i = 0; i < step_ids_len; i++) {
        if (i) sb_char(&line, ',');
        sb_u64(&line, step_ids[i]);
    }
    uint64_t fid = frame_depth > 0 ? frames[frame_depth - 1].id : 0;
    sb_char(&line, '\t');
    sb_u64(&line, fid);
    sb_char(&line, '\n');

    if (prev_step.len != line.len || memcmp(prev_step.data, line.data, line.len) != 0) {
        sb_append(&pending_out, line.data, line.len);
        sb_clear(&prev_step);
        sb_append(&prev_step, line.data, line.len);
    }
    sb_free(&line);

    // Flush every step so a Blood runtime trap (_exit(101)) never loses prior steps.
    flush_trace();

    steps++;
    if (steps >= RP_MAX_STEPS || written > RP_MAX_TRACE) {
        finish_record("limit", last_line, "", 0);
        _exit(0);
    }
}

typedef struct {
    const uint8_t *p;
    size_t len;
    size_t pos;
} Reader;

static bool rd_u8(Reader *r, uint8_t *v) {
    if (r->pos + 1 > r->len) return false;
    *v = r->p[r->pos++];
    return true;
}

static bool rd_u16(Reader *r, uint16_t *v) {
    if (r->pos + 2 > r->len) return false;
    *v = (uint16_t)r->p[r->pos] | ((uint16_t)r->p[r->pos + 1] << 8);
    r->pos += 2;
    return true;
}

static bool rd_u32(Reader *r, uint32_t *v) {
    if (r->pos + 4 > r->len) return false;
    *v = (uint32_t)r->p[r->pos] | ((uint32_t)r->p[r->pos + 1] << 8) |
         ((uint32_t)r->p[r->pos + 2] << 16) | ((uint32_t)r->p[r->pos + 3] << 24);
    r->pos += 4;
    return true;
}

static bool rd_u64(Reader *r, uint64_t *v) {
    uint32_t lo = 0, hi = 0;
    if (!rd_u32(r, &lo) || !rd_u32(r, &hi)) return false;
    *v = (uint64_t)lo | ((uint64_t)hi << 32);
    return true;
}

static bool rd_bytes(Reader *r, size_t n, const char **out) {
    if (r->pos + n > r->len) return false;
    *out = (const char *)(r->p + r->pos);
    r->pos += n;
    return true;
}

static uint64_t decode_node(Reader *r, bool is_top, size_t top_slot_idx) {
    uint8_t tag = 0;
    if (!rd_u8(r, &tag)) return 0;

    SBuf full = {0};
    if (tag == 1) {
        uint8_t klen = 0;
        const char *kind = NULL;
        uint64_t sz = 0;
        uint32_t blen = 0;
        const char *body = NULL;
        uint16_t hlen = 0;
        const char *hint = NULL;
        if (!rd_u8(r, &klen) || !rd_bytes(r, klen, &kind) || !rd_u64(r, &sz) ||
            !rd_u32(r, &blen) || !rd_bytes(r, blen, &body) ||
            !rd_u16(r, &hlen) || !rd_bytes(r, hlen, &hint)) {
            sb_free(&full);
            return 0;
        }
        sb_append(&full, kind, klen);
        sb_char(&full, '\t');
        sb_u64(&full, sz);
        sb_char(&full, '\t');
        sb_append(&full, body, blen);
        if (hlen > 0) {
            sb_char(&full, '\t');
            sb_append(&full, hint, hlen);
        }
    } else if (tag == 2) {
        uint8_t klen = 0;
        const char *kind = NULL;
        uint64_t sz = 0;
        uint16_t hlen = 0;
        const char *hint = NULL;
        uint32_t nkids = 0;
        if (!rd_u8(r, &klen) || !rd_bytes(r, klen, &kind) || !rd_u64(r, &sz) ||
            !rd_u16(r, &hlen) || !rd_bytes(r, hlen, &hint) || !rd_u32(r, &nkids)) {
            sb_free(&full);
            return 0;
        }
        uint64_t *kids = nkids ? (uint64_t *)malloc(nkids * sizeof(uint64_t)) : NULL;
        for (uint32_t i = 0; i < nkids; i++) {
            kids[i] = decode_node(r, false, 0);
        }
        sb_append(&full, kind, klen);
        sb_char(&full, '\t');
        sb_u64(&full, sz);
        sb_char(&full, '\t');
        if (nkids > 0) {
            sb_char(&full, '\x01');
            for (uint32_t i = 0; i < nkids; i++) {
                if (i) sb_char(&full, ',');
                sb_u64(&full, kids[i]);
            }
        }
        if (hlen > 0) {
            sb_char(&full, '\t');
            sb_append(&full, hint, hlen);
        }
        free(kids);
    } else if (tag == 3) {
        uint64_t sz = 0;
        uint16_t hlen = 0;
        const char *hint = NULL;
        uint32_t npairs = 0;
        if (!rd_u64(r, &sz) || !rd_u16(r, &hlen) || !rd_bytes(r, hlen, &hint) || !rd_u32(r, &npairs)) {
            sb_free(&full);
            return 0;
        }
        uint64_t *ks = npairs ? (uint64_t *)malloc(npairs * sizeof(uint64_t)) : NULL;
        uint64_t *vs = npairs ? (uint64_t *)malloc(npairs * sizeof(uint64_t)) : NULL;
        for (uint32_t i = 0; i < npairs; i++) {
            ks[i] = decode_node(r, false, 0);
            vs[i] = decode_node(r, false, 0);
        }
        sb_cstr(&full, "map\t");
        sb_u64(&full, sz);
        sb_char(&full, '\t');
        if (npairs > 0) {
            sb_char(&full, '\x01');
            for (uint32_t i = 0; i < npairs; i++) {
                if (i) sb_char(&full, '\x1f');
                sb_u64(&full, ks[i]);
                sb_char(&full, '\x1d');
                sb_u64(&full, vs[i]);
            }
        }
        if (hlen > 0) {
            sb_char(&full, '\t');
            sb_append(&full, hint, hlen);
        }
        free(ks);
        free(vs);
    } else if (tag == 4) {
        uint64_t sz = 0;
        uint16_t hlen = 0;
        const char *hint = NULL;
        uint32_t nf = 0;
        if (!rd_u64(r, &sz) || !rd_u16(r, &hlen) || !rd_bytes(r, hlen, &hint) || !rd_u32(r, &nf)) {
            sb_free(&full);
            return 0;
        }
        const char **fnames = nf ? (const char **)malloc(nf * sizeof(char *)) : NULL;
        uint16_t *flens = nf ? (uint16_t *)malloc(nf * sizeof(uint16_t)) : NULL;
        uint64_t *fvals = nf ? (uint64_t *)malloc(nf * sizeof(uint64_t)) : NULL;
        for (uint32_t i = 0; i < nf; i++) {
            uint16_t fl = 0;
            const char *fn = NULL;
            if (!rd_u16(r, &fl) || !rd_bytes(r, fl, &fn)) {
                fl = 0;
                fn = "";
            }
            fnames[i] = fn;
            flens[i] = fl;
            fvals[i] = decode_node(r, false, 0);
        }
        sb_cstr(&full, "rec\t");
        sb_u64(&full, sz);
        sb_char(&full, '\t');
        if (nf > 0) {
            sb_char(&full, '\x01');
            for (uint32_t i = 0; i < nf; i++) {
                if (i) sb_char(&full, '\x1f');
                sb_append(&full, fnames[i], flens[i]);
                sb_char(&full, '\x1d');
                sb_u64(&full, fvals[i]);
            }
        }
        if (hlen > 0) {
            sb_char(&full, '\t');
            sb_append(&full, hint, hlen);
        }
        free(fnames);
        free(flens);
        free(fvals);
    } else if (tag == 5) {
        uint32_t nr = 0, nc = 0;
        uint16_t hlen = 0;
        const char *hint = NULL;
        if (!rd_u32(r, &nr) || !rd_u32(r, &nc) || !rd_u16(r, &hlen) || !rd_bytes(r, hlen, &hint)) {
            sb_free(&full);
            return 0;
        }
        size_t total = (size_t)nr * (size_t)nc;
        uint64_t *cells = total ? (uint64_t *)malloc(total * sizeof(uint64_t)) : NULL;
        for (size_t i = 0; i < total; i++) {
            cells[i] = decode_node(r, false, 0);
        }
        sb_cstr(&full, "grid\t");
        sb_u64(&full, nr);
        sb_char(&full, '\t');
        if (nr > 0 && nc > 0) {
            sb_char(&full, '\x01');
            for (uint32_t i = 0; i < nr; i++) {
                if (i) sb_char(&full, '\x1e');
                for (uint32_t j = 0; j < nc; j++) {
                    if (j) sb_char(&full, ',');
                    sb_u64(&full, cells[(size_t)i * nc + j]);
                }
            }
        }
        if (hlen > 0) {
            sb_char(&full, '\t');
            sb_append(&full, hint, hlen);
        }
        free(cells);
    }

    uint64_t id = 0;
    if (is_top) {
        emit_top_var(top_slot_idx, full.data ? full.data : "unset\t0\t", full.len ? full.len : 8);
    } else {
        id = intern_child(full.data ? full.data : "unset\t0\t", full.len ? full.len : 8);
    }
    sb_free(&full);
    return id;
}

void rp_emit_tree(const uint8_t *name, size_t name_len, const uint8_t *buf, size_t buf_len) {
    if (done || !buf || !buf_len) return;
    ensure_open();
    size_t sidx = find_or_add_slot(cur_frame_id(), (const char *)name, name_len);
    Reader r = { buf, buf_len, 0 };
    decode_node(&r, true, sidx);
}

typedef enum {
    PT_I8 = 0, PT_I16, PT_I32, PT_I64,
    PT_U8, PT_U16, PT_U32, PT_U64,
    PT_F32, PT_F64, PT_BOOL,
} PrimType;

static size_t prim_size(PrimType t) {
    switch (t) {
        case PT_I8: case PT_U8: case PT_BOOL: return 1;
        case PT_I16: case PT_U16: return 2;
        case PT_I32: case PT_U32: case PT_F32: return 4;
        case PT_I64: case PT_U64: case PT_F64: return 8;
    }
    return 1;
}

static bool prim_is_zero(const void *p, PrimType t) {
    switch (t) {
        case PT_I8: return *(const int8_t *)p == 0;
        case PT_I16: return *(const int16_t *)p == 0;
        case PT_I32: return *(const int32_t *)p == 0;
        case PT_I64: return *(const int64_t *)p == 0;
        case PT_U8: return *(const uint8_t *)p == 0;
        case PT_U16: return *(const uint16_t *)p == 0;
        case PT_U32: return *(const uint32_t *)p == 0;
        case PT_U64: return *(const uint64_t *)p == 0;
        case PT_F32: return *(const float *)p == 0.0f;
        case PT_F64: return *(const double *)p == 0.0;
        case PT_BOOL: return *(const uint8_t *)p == 0;
    }
    return false;
}

static void format_prim_scalar(const void *p, PrimType t, SBuf *out, bool with_head) {
    char tmp[64];
    int n = 0;
    const char *kind = "int";
    switch (t) {
        case PT_I8:  n = snprintf(tmp, sizeof(tmp), "%" PRId8, *(const int8_t *)p); break;
        case PT_I16: n = snprintf(tmp, sizeof(tmp), "%" PRId16, *(const int16_t *)p); break;
        case PT_I32: n = snprintf(tmp, sizeof(tmp), "%" PRId32, *(const int32_t *)p); break;
        case PT_I64: n = snprintf(tmp, sizeof(tmp), "%" PRId64, *(const int64_t *)p); break;
        case PT_U8:  n = snprintf(tmp, sizeof(tmp), "%" PRIu8, *(const uint8_t *)p); break;
        case PT_U16: n = snprintf(tmp, sizeof(tmp), "%" PRIu16, *(const uint16_t *)p); break;
        case PT_U32: n = snprintf(tmp, sizeof(tmp), "%" PRIu32, *(const uint32_t *)p); break;
        case PT_U64: n = snprintf(tmp, sizeof(tmp), "%" PRIu64, *(const uint64_t *)p); break;
        case PT_F32: kind = "float"; n = snprintf(tmp, sizeof(tmp), "%.6g", (double)*(const float *)p); break;
        case PT_F64: kind = "float"; n = snprintf(tmp, sizeof(tmp), "%.6g", *(const double *)p); break;
        case PT_BOOL:
            kind = "bool";
            n = snprintf(tmp, sizeof(tmp), "%s", (*(const uint8_t *)p) ? "true" : "false");
            break;
    }
    if (with_head) {
        sb_cstr(out, kind);
        sb_cstr(out, "\t1\t");
    }
    if (n > 0) sb_append(out, tmp, (size_t)n);
}

static uint64_t intern_prim_elem(const uint8_t *base, size_t idx, PrimType t, size_t esz) {
    SBuf b = {0};
    format_prim_scalar(base + idx * esz, t, &b, true);
    uint64_t id = intern_child(b.data, b.len);
    sb_free(&b);
    return id;
}

static uint64_t intern_u64_key(uint64_t idx) {
    char tmp[48];
    int n = snprintf(tmp, sizeof(tmp), "int\t1\t%" PRIu64, idx);
    return intern_child(tmp, (size_t)n);
}

static void scan_raw(const uint8_t *data, size_t lo, size_t hi, size_t esz, Region *g, bool mark_filled) {
    if (lo >= hi || g->active_len > RP_MAX_ELEMENTS) return;
    bool exact_cap = (hi <= 4096);
    const size_t BLK = 4096;
    for (size_t i = lo; i < hi && (exact_cap || g->active_len <= RP_MAX_ELEMENTS);) {
        size_t k = hi - i < BLK ? hi - i : BLK;
        if (k >= 2 && memcmp(data + i * esz, g->base_bytes, esz) == 0 &&
            memcmp(data + i * esz, data + (i + 1) * esz, (k - 1) * esz) == 0) {
            i += k;
            continue;
        }
        for (size_t j = 0; j < k && (exact_cap || g->active_len <= RP_MAX_ELEMENTS); j++) {
            if (memcmp(data + (i + j) * esz, g->base_bytes, esz) != 0) {
                region_insert_active(g, i + j, mark_filled);
            }
        }
        i += k;
    }
}

static void init_prim_base(Region *g, const uint8_t *data, size_t len, PrimType t, size_t esz) {
    const uint8_t *last = data + (len - 1) * esz;
    memcpy(g->base_bytes, last, esz);
    g->elem_size = esz;
    if (prim_is_zero(last, t)) {
        g->base_text[0] = '\0';
    } else {
        SBuf bt = {0};
        format_prim_scalar(last, t, &bt, false);
        sanitize_hint(bt.data ? bt.data : "", bt.len, g->base_text, sizeof(g->base_text));
        sb_free(&bt);
    }
}

static uint64_t touch_prim_impl(const void *ptr, size_t len, uint64_t idx, PrimType t) {
    if (done || !ptr || idx >= len) return idx;
    ensure_open();
    uint64_t key = (uint64_t)(uintptr_t)ptr;
    Region *g = find_region(key);
    if (g) {
        if (g->bulk && idx < g->len) {
            region_insert_active(g, idx, false);
        }
        return idx;
    }
    if (len >= RP_MAX_ELEMENTS) {
        size_t esz = prim_size(t);
        g = find_or_add_region(key);
        g->len = len;
        g->bulk = true;
        g->pending = true;
        init_prim_base(g, (const uint8_t *)ptr, len, t, esz);
        region_insert_active(g, idx, false);
    }
    return idx;
}

static void rec_prim_impl(const uint8_t *name, size_t nlen, const void *ptr, size_t len, PrimType t) {
    if (done) return;
    ensure_open();
    size_t sidx = find_or_add_slot(cur_frame_id(), (const char *)name, nlen);
    size_t esz = prim_size(t);
    const uint8_t *data = (const uint8_t *)ptr;

    if (len == 0 || !ptr) {
        uint64_t old_ptr = slots[sidx].prev_ptr;
        slots[sidx].prev_ptr = 0;
        slots[sidx].prev_len = 0;
        if (old_ptr && !any_slot_holds_key(old_ptr)) erase_region_key(old_ptr);
        emit_top_var(sidx, "seq\t0\t", 6);
        return;
    }

    uint64_t key = (uint64_t)(uintptr_t)ptr;
    uint64_t prev_ptr = slots[sidx].prev_ptr;
    size_t prev_len = slots[sidx].prev_len;

    // Migrate or carry previous length across Vec reallocation so 1-by-1 growth never looks bulk.
    if (prev_ptr != 0 && prev_ptr != key) {
        Region *old_r = find_region(prev_ptr);
        if (old_r && old_r->bulk) {
            Region copy = *old_r;
            copy.key = key;
            if (!any_slot_holds_key(prev_ptr)) erase_region_key(prev_ptr);
            Region *nr = find_or_add_region(key);
            *nr = copy;
        } else if (old_r && !any_slot_holds_key(prev_ptr)) {
            erase_region_key(prev_ptr);
        }
    }

    Region *g = find_region(key);
    if (!g) {
        g = find_or_add_region(key);
        g->len = (prev_ptr != 0 && prev_ptr != key) ? prev_len : 0;
    } else if (prev_ptr == 0 && !any_slot_holds_key(key) && len < RP_MAX_ELEMENTS) {
        // Reused heap address for a brand-new small allocation.
        memset(g, 0, sizeof(*g));
        g->key = key;
    }

    slots[sidx].prev_ptr = key;
    slots[sidx].prev_len = len;

    if (g->synced_epoch != step_epoch || g->len != len) {
        if (len < g->len) {
            region_trim_active(g, len);
        }
        if (!g->bulk) {
            if (len >= g->len && len - g->len >= RP_MAX_ELEMENTS) {
                size_t old_len = g->len;
                g->bulk = true;
                for (size_t i = 0; i < old_len && g->active_len <= RP_MAX_ELEMENTS; i++) {
                    region_insert_active(g, i, false);
                }
                init_prim_base(g, data, len, t, esz);
                scan_raw(data, old_len, len, esz, g, true);
            }
        } else if (len > g->len) {
            if (len - g->len >= RP_MAX_ELEMENTS) {
                uint8_t saved_base[16];
                memcpy(saved_base, g->base_bytes, esz);
                memcpy(g->base_bytes, data + (len - 1) * esz, esz);
                scan_raw(data, g->len, len, esz, g, true);
                memcpy(g->base_bytes, saved_base, esz);
            } else {
                for (size_t i = g->len; i < len && g->active_len <= RP_MAX_ELEMENTS; i++) {
                    region_insert_active(g, i, false);
                }
            }
        }
        g->len = len;
        if (g->bulk && g->pending) {
            g->pending = false;
            scan_raw(data, 0, len, esz, g, true);
        } else if (g->bulk) {
            size_t budget = RP_RESCAN_BYTES / (esz ? esz : 1);
            if (budget < 1) budget = 1;
            size_t hi = len < budget ? len : budget;
            scan_raw(data, 0, hi, esz, g, true);
        }
        g->synced_epoch = step_epoch;
    }

    if (g->bulk) {
        if (g->active_len >= RP_MAX_ELEMENTS) {
            size_t cnt = g->over_count > g->active_len ? g->over_count : g->active_len;
            rp_overload(name, nlen, (const uint8_t *)"seq", 3, cnt, len, g->filled ? 2 : 1);
        }
        size_t m = g->active_len == 0 ? 0 : (size_t)g->active[g->active_len - 1] + 1;
        bool dense = m < RP_MAX_ELEMENTS;
        SBuf hint = {0};
        make_bulk_hint(g, dense, m, &hint);

        SBuf full = {0};
        if (!dense) {
            sb_cstr(&full, "map\t");
            sb_u64(&full, (uint64_t)g->active_len);
            sb_char(&full, '\t');
            if (g->active_len > 0) {
                sb_char(&full, '\x01');
                for (size_t i = 0; i < g->active_len; i++) {
                    if (i) sb_char(&full, '\x1f');
                    uint64_t idx = g->active[i];
                    uint64_t kid = intern_u64_key(idx);
                    uint64_t vid = intern_prim_elem(data, (size_t)idx, t, esz);
                    sb_u64(&full, kid);
                    sb_char(&full, '\x1d');
                    sb_u64(&full, vid);
                }
            }
        } else {
            sb_cstr(&full, "seq\t");
            sb_u64(&full, (uint64_t)m);
            sb_char(&full, '\t');
            if (m > 0) {
                sb_char(&full, '\x01');
                for (size_t i = 0; i < m; i++) {
                    if (i) sb_char(&full, ',');
                    sb_u64(&full, intern_prim_elem(data, i, t, esz));
                }
            }
        }
        sb_char(&full, '\t');
        sb_append(&full, hint.data, hint.len);
        emit_top_var(sidx, full.data, full.len);
        sb_free(&full);
        sb_free(&hint);
        return;
    }

    if (len >= RP_MAX_ELEMENTS) {
        rp_overload(name, nlen, (const uint8_t *)"seq", 3, len, len, 0);
    }
    SBuf full = {0};
    sb_cstr(&full, "seq\t");
    sb_u64(&full, (uint64_t)len);
    sb_char(&full, '\t');
    sb_char(&full, '\x01');
    for (size_t i = 0; i < len; i++) {
        if (i) sb_char(&full, ',');
        sb_u64(&full, intern_prim_elem(data, i, t, esz));
    }
    emit_top_var(sidx, full.data, full.len);
    sb_free(&full);
}

#define DEF_PRIM(SUFFIX, CTYPE, PTYPE)                                                     \
    void rp_rec_##SUFFIX(const uint8_t *name, size_t nlen, const CTYPE *p, size_t len) {   \
        rec_prim_impl(name, nlen, p, len, PTYPE);                                          \
    }                                                                                      \
    uint64_t rp_touch_##SUFFIX(const CTYPE *p, size_t len, uint64_t idx) {                 \
        return touch_prim_impl(p, len, idx, PTYPE);                                        \
    }

DEF_PRIM(i8, int8_t, PT_I8)
DEF_PRIM(i16, int16_t, PT_I16)
DEF_PRIM(i32, int32_t, PT_I32)
DEF_PRIM(i64, int64_t, PT_I64)
DEF_PRIM(u8, uint8_t, PT_U8)
DEF_PRIM(u16, uint16_t, PT_U16)
DEF_PRIM(u32, uint32_t, PT_U32)
DEF_PRIM(u64, uint64_t, PT_U64)
DEF_PRIM(f32, float, PT_F32)
DEF_PRIM(f64, double, PT_F64)
DEF_PRIM(bool, bool, PT_BOOL)

static uint64_t scoped_reg_key(uint64_t reg) {
    if (reg < 0x100000ULL) return (cur_frame_id() << 32) | reg;
    return reg;
}

uint64_t rp_touch(uint64_t reg, uint64_t idx) {
    if (done || reg == 0) return idx;
    ensure_open();
    uint64_t key = scoped_reg_key(reg);
    Region *g = find_region(key);
    if (g && g->bulk) {
        if (g->len == 0 || idx < g->len) {
            region_insert_active(g, idx, false);
        }
    } else if (!g) {
        g = find_or_add_region(key);
        g->pending = true;
        region_insert_active(g, idx, false);
    }
    return idx;
}

// Returns: 0 = not bulk, 1 = newly bulk (scan old_len..len), 2 = pending full scan, 3 = rescan prefix.
uint8_t rp_lin_sync(const uint8_t *name, size_t nlen, uint64_t reg, uint64_t len) {
    if (done || reg == 0) return 0;
    ensure_open();
    size_t sidx = find_or_add_slot(cur_frame_id(), (const char *)name, nlen);
    uint64_t key = scoped_reg_key(reg);
    Region *g = find_or_add_region(key);
    slots[sidx].prev_ptr = key;
    slots[sidx].prev_len = (size_t)len;

    if (len == 0) {
        memset(g, 0, sizeof(*g));
        g->key = key;
        g->synced_epoch = step_epoch;
        return 0;
    }
    if (len < g->len) {
        region_trim_active(g, (size_t)len);
    }
    if (!g->bulk) {
        if (len >= g->len && len - g->len >= RP_MAX_ELEMENTS) {
            size_t old_len = g->len;
            g->prev_scan_lo = old_len;
            g->bulk = true;
            for (size_t i = 0; i < old_len && g->active_len <= RP_MAX_ELEMENTS; i++) {
                region_insert_active(g, i, false);
            }
            g->len = (size_t)len;
            g->synced_epoch = step_epoch;
            if (g->pending) {
                g->pending = false;
                return 2;
            }
            return 1;
        }
        g->len = (size_t)len;
        g->synced_epoch = step_epoch;
        return 0;
    }
    if (len > g->len) {
        if (len - g->len >= RP_MAX_ELEMENTS) {
            g->prev_scan_lo = g->len;
            g->len = (size_t)len;
            g->synced_epoch = step_epoch;
            return 1;
        }
        for (size_t i = g->len; i < len && g->active_len <= RP_MAX_ELEMENTS; i++) {
            region_insert_active(g, i, false);
        }
    }
    g->len = (size_t)len;
    g->synced_epoch = step_epoch;
    if (g->pending) {
        g->pending = false;
        return 2;
    }
    return 3;
}

uint64_t rp_lin_old_len(uint64_t reg) {
    Region *g = find_region(scoped_reg_key(reg));
    return g ? (uint64_t)g->prev_scan_lo : 0;
}

uint64_t rp_lin_mark_active(uint64_t reg, uint64_t idx, uint8_t from_scan) {
    Region *g = find_region(scoped_reg_key(reg));
    if (!g) return 0;
    region_insert_active(g, idx, from_scan != 0);
    return (uint64_t)g->active_len;
}

void rp_lin_set_base(uint64_t reg, const uint8_t *text, size_t len) {
    Region *g = find_region(scoped_reg_key(reg));
    if (!g) return;
    if (len == 0 || (len == 1 && text[0] == '0') ||
        (len == 5 && memcmp(text, "false", 5) == 0)) {
        g->base_text[0] = '\0';
        return;
    }
    sanitize_hint((const char *)text, len, g->base_text, sizeof(g->base_text));
}

uint64_t rp_lin_active_len(uint64_t reg) {
    Region *g = find_region(scoped_reg_key(reg));
    return g ? (uint64_t)g->active_len : 0;
}

uint64_t rp_lin_active_at(uint64_t reg, uint64_t pos) {
    Region *g = find_region(scoped_reg_key(reg));
    if (!g || pos >= g->active_len) return 0;
    return g->active[pos];
}

uint64_t rp_lin_over_count(uint64_t reg) {
    Region *g = find_region(scoped_reg_key(reg));
    if (!g) return 0;
    return (uint64_t)(g->over_count > g->active_len ? g->over_count : g->active_len);
}

uint8_t rp_lin_is_filled(uint64_t reg) {
    Region *g = find_region(scoped_reg_key(reg));
    return (g && g->filled) ? 1 : 0;
}

uint64_t rp_lin_hint(uint64_t reg, uint8_t dense, uint64_t m, uint8_t *out, size_t out_cap) {
    Region *g = find_region(scoped_reg_key(reg));
    if (!g || !out || out_cap == 0) return 0;
    SBuf h = {0};
    make_bulk_hint(g, dense != 0, (size_t)m, &h);
    size_t n = h.len < out_cap ? h.len : out_cap;
    memcpy(out, h.data, n);
    sb_free(&h);
    return (uint64_t)n;
}
