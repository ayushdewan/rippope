// What bgpu cannot do on macOS by itself: a layer to draw on, and letters.
//
// Text is shaped and rasterized by CoreText with the same fonts and placement rules as Blood's own
// `ui` renderer, because `ui` measures and lays it out. Glyphs land in one R8 atlas that bgpu samples.
// Everything here runs on the main thread.
#import <AppKit/AppKit.h>
#import <CoreText/CoreText.h>
#import <ImageIO/ImageIO.h>
#import <QuartzCore/CAMetalLayer.h>
#import <UniformTypeIdentifiers/UniformTypeIdentifiers.h>
#include <math.h>
#include <stdlib.h>
#include <string.h>

// The layouts of `ui.engine` (`gpu/abi.blood`), checked below.
typedef struct {
    float rect[4], clip[4];
    uint32_t off, len;
    uint16_t size;
    uint8_t face, align, rgba[4];
    float shift[2], loose, fade_y;
} Run;
typedef struct {
    float rect[4], clip[4];
    uint32_t off, len;
    uint16_t size;
    uint8_t kind, weight, rgba[4];
} Icon;
typedef struct { float rect[4], radii[4]; } Clip;
_Static_assert(sizeof(Run) == 64 && sizeof(Icon) == 48 && sizeof(Clip) == 32, "ui layouts");

// One textured quad, as `shader.blood` reads it.
typedef struct {
    float rect[4]; // pixels
    float clip[4]; // points: x0, y0, x1, y1
    uint32_t atlas, ink;
    float fade;
    uint32_t flags; // bits 0..7 band, 8 overlay, 9 display lettering
} Glyph;
_Static_assert(sizeof(Glyph) == 48, "Glyph");

enum { FACES = 32, FACE_USER = 16, FACE_DISPLAY = 19, ATLAS = 4096, PAD = 2 };

static CTFontDescriptorRef face_desc[FACES];
static CFArrayRef face_features[FACES];

// MARK: fonts

static CTFontRef with_attribute(CTFontRef base, CGFloat pt, CFStringRef key, CFTypeRef value) {
    NSDictionary *attrs = @{ (__bridge NSString *)key : (__bridge id)value };
    CTFontDescriptorRef desc = CTFontDescriptorCreateWithAttributes((__bridge CFDictionaryRef)attrs);
    CTFontRef out = CTFontCreateCopyWithAttributes(base, pt, NULL, desc);
    CFRelease(desc);
    if (!out) return base;
    CFRelease(base);
    return out;
}

static CGFloat weight_trait(unsigned w) {
    switch (w) {
        case 0: return 0.0;
        case 1: return 0.23;
        case 2: return 0.30;
        case 5: return -0.40;
        default: return 0.40;
    }
}

static CTFontRef with_optical_size(CTFontRef base, CGFloat pt) {
    CTFontDescriptorRef from = CTFontCopyFontDescriptor(base);
    NSDictionary *attrs = @{ (__bridge NSString *)kCTFontOpticalSizeAttribute : @(pt) };
    CTFontDescriptorRef desc = CTFontDescriptorCreateCopyWithAttributes(from, (__bridge CFDictionaryRef)attrs);
    CTFontRef out = CTFontCreateWithFontDescriptor(desc, pt, NULL);
    CFRelease(from);
    CFRelease(desc);
    if (!out) return base;
    CFRelease(base);
    return out;
}

typedef struct { CTFontRef font; uint16_t size; uint8_t face; } Sized;
static Sized *sized;
static uint32_t sized_n, sized_cap;

static CTFontRef font_for(uint16_t size, uint8_t face) {
    for (uint32_t i = 0; i < sized_n; i++) {
        if (sized[i].size == size && sized[i].face == face) return sized[i].font;
    }
    CGFloat pt = fmax(size / 16.0, 6.0);
    CTFontRef font = NULL;
    if (face < FACES && face_desc[face]) {
        font = CTFontCreateWithFontDescriptor(face_desc[face], pt, NULL);
    } else if (face == 4) {
        font = with_optical_size(CTFontCreateUIFontForLanguage(kCTFontUIFontUserFixedPitch, pt, NULL), pt);
    } else {
        font = CTFontCreateUIFontForLanguage(kCTFontUIFontSystem, pt, NULL);
        unsigned w = face < 4 || face == 5 ? face : 0;
        if (w) font = with_attribute(font, pt, kCTFontTraitsAttribute, (__bridge CFTypeRef) @{ (__bridge NSString *)kCTFontWeightTrait : @(weight_trait(w)) });
        font = with_optical_size(font, pt);
    }
    if (face < FACES && face_features[face]) font = with_attribute(font, pt, kCTFontFeatureSettingsAttribute, face_features[face]);
    if (sized_n == sized_cap) {
        sized_cap = sized_cap ? sized_cap * 2 : 64;
        sized = realloc(sized, sized_cap * sizeof *sized);
    }
    sized[sized_n++] = (Sized){ font, size, face };
    return font;
}

// `spec` is a font file if it has a slash, and otherwise the name of an installed face.
uint32_t rippope_render_face(uint32_t face, const uint8_t *spec, size_t n) {
    if (face < FACE_USER || face >= FACES) return 0;
    @autoreleasepool {
        NSString *name = [[NSString alloc] initWithBytes:spec length:n encoding:NSUTF8StringEncoding];
        CTFontDescriptorRef found = NULL;
        if ([name containsString:@"/"]) {
            CFArrayRef all = CTFontManagerCreateFontDescriptorsFromURL((__bridge CFURLRef)[NSURL fileURLWithPath:name]);
            if (all) {
                if (CFArrayGetCount(all) > 0) found = CFRetain(CFArrayGetValueAtIndex(all, 0));
                CFRelease(all);
            }
        } else {
            NSString *key = (__bridge NSString *)kCTFontNameAttribute;
            CTFontDescriptorRef want = CTFontDescriptorCreateWithAttributes((__bridge CFDictionaryRef) @{ key : name });
            found = CTFontDescriptorCreateMatchingFontDescriptor(want, (__bridge CFSetRef)[NSSet setWithObject:key]);
            CFRelease(want);
        }
        if (found) face_desc[face] = found;
        return found != NULL;
    }
}

// OpenType features such as `lnum=1` or `-calt,-liga`.
void rippope_render_features(uint32_t face, const uint8_t *spec, size_t n) {
    if (face >= FACES) return;
    @autoreleasepool {
        NSString *all = [[NSString alloc] initWithBytes:spec length:n encoding:NSUTF8StringEncoding];
        NSMutableArray *out = [NSMutableArray array];
        for (NSString *raw in [all componentsSeparatedByString:@","]) {
            NSString *tag = raw;
            int value = 1;
            if ([tag hasPrefix:@"-"] || [tag hasPrefix:@"+"]) {
                value = [tag hasPrefix:@"+"];
                tag = [tag substringFromIndex:1];
            }
            NSArray<NSString *> *parts = [tag componentsSeparatedByString:@"="];
            if (parts.count == 2) value = parts[1].intValue;
            [out addObject:@{ (__bridge NSString *)kCTFontOpenTypeFeatureTag : parts[0], (__bridge NSString *)kCTFontOpenTypeFeatureValue : @(value) }];
        }
        face_features[face] = CFBridgingRetain(out);
    }
}

// MARK: atlas

typedef struct { uint64_t key; uint16_t x, y, w, h; int16_t left, top; bool used; } Cell;
enum { CELLS = 1 << 15 };
static Cell cells[CELLS];
static uint32_t cell_n;
static uint8_t *atlas;
static uint32_t shelf_x, shelf_y, shelf_h, dirty_y0 = ATLAS, dirty_y1;
static bool atlas_full;

static uint64_t mix(uint64_t h, uint64_t v) {
    h = (h ^ v) * 0x9E3779B97F4A7C15ull;
    return h ^ (h >> 29);
}

static uint64_t hash_bytes(uint64_t h, const uint8_t *p, size_t n) {
    for (size_t i = 0; i < n; i++) h = (h ^ p[i]) * 1099511628211ull;
    return mix(h, n);
}

static void atlas_reset(void) {
    memset(cells, 0, sizeof cells);
    if (atlas) memset(atlas, 0, ATLAS * ATLAS);
    cell_n = shelf_x = shelf_y = shelf_h = 0;
    dirty_y0 = 0;
    dirty_y1 = ATLAS;
    atlas_full = false;
}

static Cell *cell_find(uint64_t key, bool *hit) {
    uint32_t i = (uint32_t)(key ^ (key >> 32)) & (CELLS - 1);
    while (cells[i].used && cells[i].key != key) i = (i + 1) & (CELLS - 1);
    *hit = cells[i].used;
    return &cells[i];
}

// Gives `c` room for w by h pixels with a clear margin around them, or says the atlas is full.
static bool cell_place(Cell *c, uint64_t key, uint32_t w, uint32_t h) {
    if (cell_n > CELLS * 3 / 4) atlas_full = true;
    if (shelf_x + w + PAD * 2 > ATLAS) {
        shelf_x = 0;
        shelf_y += shelf_h;
        shelf_h = 0;
    }
    if (atlas_full || w + PAD * 2 > ATLAS || shelf_y + h + PAD * 2 > ATLAS) {
        atlas_full = true;
        return false;
    }
    *c = (Cell){ .key = key, .x = (uint16_t)(shelf_x + PAD), .y = (uint16_t)(shelf_y + PAD), .w = (uint16_t)w, .h = (uint16_t)h, .used = true };
    cell_n++;
    shelf_x += w + PAD * 2;
    if (h + PAD * 2 > shelf_h) shelf_h = h + PAD * 2;
    if (c->y < dirty_y0) dirty_y0 = c->y;
    if (c->y + h > dirty_y1) dirty_y1 = c->y + h;
    return true;
}

static CGContextRef gray_context(uint8_t *at, uint32_t w, uint32_t h) {
    CGColorSpaceRef gray = CGColorSpaceCreateDeviceGray();
    CGContextRef ctx = CGBitmapContextCreate(at, w, h, 8, ATLAS, gray, (CGBitmapInfo)kCGImageAlphaNone);
    CGColorSpaceRelease(gray);
    return ctx;
}

// A glyph whose origin sits `bin` quarters of a pixel right of the grid.
static const Cell *glyph_cell(CTFontRef font, uint64_t font_key, CGGlyph glyph, uint32_t bin, CGFloat scale) {
    bool hit;
    uint64_t key = mix(mix(font_key, glyph), bin + 1) | 1;
    Cell *c = cell_find(key, &hit);
    if (hit) return c;
    CGRect box = CTFontGetBoundingRectsForGlyphs(font, kCTFontOrientationHorizontal, &glyph, NULL, 1);
    if (CGRectIsEmpty(box)) {
        *c = (Cell){ .key = key, .used = true };
        cell_n++;
        return c;
    }
    CGFloat sub = bin * 0.25;
    int x0 = (int)floor(box.origin.x * scale + sub) - 1, x1 = (int)ceil(CGRectGetMaxX(box) * scale + sub) + 1;
    int y0 = (int)floor(box.origin.y * scale) - 1, y1 = (int)ceil(CGRectGetMaxY(box) * scale) + 1;
    if (!cell_place(c, key, (uint32_t)(x1 - x0), (uint32_t)(y1 - y0))) return NULL;
    c->left = (int16_t)x0;
    c->top = (int16_t)y1;
    CGContextRef ctx = gray_context(atlas + (size_t)c->y * ATLAS + c->x, c->w, c->h);
    CGContextSetAllowsFontSmoothing(ctx, false);
    CGContextSetShouldSubpixelPositionFonts(ctx, true);
    CGContextSetAllowsFontSubpixelPositioning(ctx, true);
    CGContextSetGrayFillColor(ctx, 1.0, 1.0);
    CGContextScaleCTM(ctx, scale, scale);
    CGPoint at = CGPointMake((sub - x0) / scale, -y0 / scale);
    CTFontDrawGlyphs(font, &glyph, &at, 1, ctx);
    CGContextRelease(ctx);
    return c;
}

// The alpha of an SF Symbol centered in w by h pixels.
static const Cell *symbol_cell(const Icon *ic, const uint8_t *name, uint32_t w, uint32_t h, CGFloat scale) {
    bool hit;
    uint64_t key = mix(mix(mix(hash_bytes(77, name, ic->len), ic->size), ic->weight & 7), ((uint64_t)w << 32) | h) | 1;
    Cell *c = cell_find(key, &hit);
    if (hit) return c;
    NSString *str = [[NSString alloc] initWithBytes:name length:ic->len encoding:NSUTF8StringEncoding];
    NSImage *img = str ? [NSImage imageWithSystemSymbolName:str accessibilityDescription:nil] : nil;
    if (!img) {
        *c = (Cell){ .key = key, .used = true };
        cell_n++;
        return c;
    }
    if (!cell_place(c, key, w, h)) return NULL;
    static const CGFloat weights[4] = { 0.0, 0.23, 0.3, 0.4 };
    CGFloat pt = ic->size ? ic->size / 16.0 : h / scale * 0.82;
    img = [img imageWithSymbolConfiguration:[NSImageSymbolConfiguration configurationWithPointSize:pt weight:weights[MIN(ic->weight & 7, 3)]]] ?: img;
    uint8_t *rgba = calloc((size_t)w * h, 4);
    CGColorSpaceRef cs = CGColorSpaceCreateDeviceRGB();
    CGContextRef ctx = CGBitmapContextCreate(rgba, w, h, 8, w * 4, cs, (CGBitmapInfo)kCGImageAlphaPremultipliedLast);
    CGColorSpaceRelease(cs);
    CGContextSetInterpolationQuality(ctx, kCGInterpolationHigh);
    NSGraphicsContext *prev = NSGraphicsContext.currentContext;
    NSGraphicsContext.currentContext = [NSGraphicsContext graphicsContextWithCGContext:ctx flipped:NO];
    CGFloat k = fmin(fmin(w * 0.92 / img.size.width, h * 0.92 / img.size.height), scale);
    CGFloat dw = img.size.width * k, dh = img.size.height * k;
    [img drawInRect:NSMakeRect((w - dw) / 2, (h - dh) / 2, dw, dh) fromRect:NSZeroRect operation:NSCompositingOperationSourceOver fraction:1.0];
    NSGraphicsContext.currentContext = prev;
    CGContextRelease(ctx);
    for (uint32_t y = 0; y < h; y++) {
        for (uint32_t x = 0; x < w; x++) atlas[(size_t)(c->y + y) * ATLAS + c->x + x] = rgba[((size_t)y * w + x) * 4 + 3];
    }
    free(rgba);
    return c;
}

// MARK: lines

typedef struct { CTLineRef line; double width; uint64_t key; uint32_t age; } Line;
enum { LINES = 1 << 12 };
static Line lines[LINES];
static uint32_t frame_no;

// `text` on one line, cut with an ellipsis if it is wider than `room`. `room` 0 never cuts.
static CTLineRef line_for(const uint8_t *text, uint32_t len, CTFontRef font, uint16_t size, uint8_t face, float room, double *width) {
    uint64_t key = mix(mix(hash_bytes(5, text, len), ((uint64_t)size << 8) | face), (uint64_t)(room * 16.0f)) | 1;
    Line *set = &lines[(key >> 7) & (LINES - 4)];
    Line *slot = set;
    for (int i = 0; i < 4; i++) {
        if (set[i].key == key) {
            set[i].age = frame_no;
            *width = set[i].width;
            return set[i].line;
        }
        if (set[i].age < slot->age) slot = &set[i];
    }
    NSString *str = [[NSString alloc] initWithBytes:text length:len encoding:NSUTF8StringEncoding];
    if (!str) return NULL;
    NSDictionary *attrs = @{ (__bridge NSString *)kCTFontAttributeName : (__bridge id)font };
    CTLineRef line = CTLineCreateWithAttributedString((__bridge CFAttributedStringRef)[[NSAttributedString alloc] initWithString:str attributes:attrs]);
    double wide = CTLineGetTypographicBounds(line, NULL, NULL, NULL);
    if (room > 20.0f && wide > room + 1.0) {
        CTLineRef dots = CTLineCreateWithAttributedString((__bridge CFAttributedStringRef)[[NSAttributedString alloc] initWithString:@"…" attributes:attrs]);
        CTLineRef cut = CTLineCreateTruncatedLine(line, room, kCTLineTruncationEnd, dots);
        CFRelease(dots);
        if (cut) {
            CFRelease(line);
            line = cut;
            wide = CTLineGetTypographicBounds(line, NULL, NULL, NULL);
        }
    }
    if (slot->line) CFRelease(slot->line);
    *slot = (Line){ line, wide, key, frame_no };
    *width = wide;
    return line;
}

typedef struct { Glyph *out; uint64_t n, cap; float scale; Glyph like; float shift[2]; } Pen;

static void put_line(Pen *p, CTLineRef line, float x, float base) {
    for (id each in (__bridge NSArray *)CTLineGetGlyphRuns(line)) {
        CTRunRef run = (__bridge CTRunRef)each;
        CTFontRef font = CFDictionaryGetValue(CTRunGetAttributes(run), kCTFontAttributeName);
        uint64_t font_key = mix(CFHash(font), (uint64_t)(CTFontGetSize(font) * p->scale * 64.0));
        CFIndex n = CTRunGetGlyphCount(run);
        for (CFIndex i = 0; i < n; i++) {
            CGGlyph glyph;
            CGPoint at;
            CTRunGetGlyphs(run, CFRangeMake(i, 1), &glyph);
            CTRunGetPositions(run, CFRangeMake(i, 1), &at);
            // The line rests on a whole pixel; each glyph on a quarter of one.
            float gx = (x + (float)at.x + p->shift[0]) * p->scale;
            float gy = roundf((base - (float)at.y) * p->scale) + p->shift[1] * p->scale;
            float q = roundf(gx * 4.0f) / 4.0f;
            float whole = floorf(q);
            const Cell *c = glyph_cell(font, font_key, glyph, (uint32_t)((q - whole) * 4.0f), p->scale);
            if (!c || c->w == 0 || p->n == p->cap) continue;
            Glyph g = p->like;
            g.rect[0] = whole + c->left;
            g.rect[1] = gy - c->top;
            g.rect[2] = c->w;
            g.rect[3] = c->h;
            g.atlas = c->x | (uint32_t)c->y << 16;
            p->out[p->n++] = g;
        }
    }
}

// The clip of a run or an icon in points, or false if nothing of it can show.
static bool clip_box(const float inline_clip[4], bool indexed, bool banded, const Clip *clips, size_t clip_n, float out[4]) {
    const float *c = inline_clip;
    out[0] = out[1] = -1e6f;
    out[2] = out[3] = 1e6f;
    if (indexed) {
        uint32_t ix;
        memcpy(&ix, inline_clip, 4);
        if (ix == UINT32_MAX && banded) return true;
        if (ix >= clip_n) return false;
        c = clips[ix].rect;
    }
    if (c[0] == 0 && c[1] == 0 && c[2] == 0 && c[3] == 0) return true;
    out[0] = c[0];
    out[1] = c[1];
    out[2] = c[0] + c[2];
    out[3] = c[1] + c[3];
    return c[2] > 0 && c[3] > 0;
}

static uint32_t packed(const uint8_t c[4]) { return c[0] | (uint32_t)c[1] << 8 | (uint32_t)c[2] << 16 | (uint32_t)c[3] << 24; }

static uint64_t shape_all(const Run *runs, size_t run_n, const Icon *icons, size_t icon_n, const uint8_t *text, size_t text_n, const Clip *clips, size_t clip_n, float scale, Glyph *out, size_t cap) {
    Pen p = { .out = out, .cap = cap, .scale = scale };
    for (size_t i = 0; i < icon_n; i++) {
        const Icon *ic = &icons[i];
        if ((ic->kind & 3) != 0 || ic->rgba[3] == 0 || !(ic->rect[2] > 0.5f) || !(ic->rect[3] > 0.5f) || (size_t)ic->off + ic->len > text_n) continue;
        Glyph g = { 0 };
        if (!clip_box(ic->clip, ic->kind & 64, false, clips, clip_n, g.clip)) continue;
        uint32_t w = (uint32_t)fmaxf(8, roundf(ic->rect[2] * scale)), h = (uint32_t)fmaxf(8, roundf(ic->rect[3] * scale));
        const Cell *c = symbol_cell(ic, text + ic->off, w, h, scale);
        if (!c || c->w == 0 || p.n == p.cap) continue;
        g.rect[0] = roundf(ic->rect[0] * scale);
        g.rect[1] = roundf(ic->rect[1] * scale);
        g.rect[2] = c->w;
        g.rect[3] = c->h;
        g.atlas = c->x | (uint32_t)c->y << 16;
        g.ink = packed(ic->rgba);
        g.flags = (ic->weight & 0xF0) | (ic->kind & 0x3C) >> 2 | (ic->kind & 128 ? 256 : 0);
        p.out[p.n++] = g;
    }
    for (size_t i = 0; i < run_n; i++) {
        const Run *r = &runs[i];
        if (r->size == 0 || r->len == 0 || r->rgba[3] == 0 || (size_t)r->off + r->len > text_n) continue;
        if (!(r->rect[2] > 1.0f) || !(r->rect[3] > 1.0f) || !isfinite(r->rect[0]) || !isfinite(r->rect[1])) continue;
        bool banded = (r->align & (8 | 64)) == (8 | 64);
        Glyph g = { 0 };
        if (!clip_box(r->clip, r->align & 64, banded, clips, clip_n, g.clip)) continue;
        float x = r->rect[0] + r->shift[0], y = r->rect[1] + r->shift[1];
        if (x > g.clip[2] || y > g.clip[3] || x + r->rect[2] < g.clip[0] || y + r->rect[3] < g.clip[1]) continue;
        uint32_t band = 0;
        if (banded) memcpy(&band, &r->clip[1], 4);
        g.ink = packed(r->rgba);
        g.fade = r->fade_y;
        g.flags = (band & 255) | (r->align & 128 ? 256 : 0) | (r->face == FACE_DISPLAY && r->size >= 18 * 16 ? 512 : 0);
        p.like = g;
        p.shift[0] = r->shift[0];
        p.shift[1] = r->shift[1];

        CTFontRef font = font_for(r->size, r->face);
        const uint8_t *bytes = text + r->off;
        float asc = (float)CTFontGetAscent(font), desc = (float)CTFontGetDescent(font);
        bool trim = r->align & 4;
        unsigned al = r->align & 3;
        if (!trim && r->rect[3] > r->size / 16.0f * 2.2f) {
            // A paragraph: `ui` made the box from this same line height.
            float line_h = asc + desc + (float)CTFontGetLeading(font);
            NSString *str = [[NSString alloc] initWithBytes:bytes length:r->len encoding:NSUTF8StringEncoding];
            if (!str) continue;
            NSDictionary *attrs = @{ (__bridge NSString *)kCTFontAttributeName : (__bridge id)font };
            CTTypesetterRef set = CTTypesetterCreateWithAttributedString((__bridge CFAttributedStringRef)[[NSAttributedString alloc] initWithString:str attributes:attrs]);
            CFIndex from = 0, total = (CFIndex)str.length;
            for (int row = 0; from < total && (row + 1) * line_h <= r->rect[3] + 1.0f; row++) {
                CFIndex n = CTTypesetterSuggestLineBreak(set, from, r->rect[2]);
                if (n <= 0) break;
                NSString *piece = [str substringWithRange:NSMakeRange((NSUInteger)from, (NSUInteger)n)];
                const char *utf8 = piece.UTF8String;
                double wide;
                CTLineRef line = line_for((const uint8_t *)utf8, (uint32_t)strlen(utf8), font, r->size, r->face, 0, &wide);
                wide -= CTLineGetTrailingWhitespaceWidth(line);
                float lx = r->rect[0] + (al == 1 ? (float)(r->rect[2] - wide) / 2 : al == 2 ? (float)(r->rect[2] - wide) : 0);
                put_line(&p, line, lx, r->rect[1] + row * line_h + asc);
                from += n;
            }
            CFRelease(set);
            continue;
        }
        double wide;
        CTLineRef line = line_for(bytes, r->len, font, r->size, r->face, r->shift[0] < 0 ? 0 : r->rect[2], &wide);
        if (!line) continue;
        float ox = r->rect[0];
        if (al && wide < r->rect[2]) ox += (float)(r->rect[2] - wide) * (al == 1 ? 0.5f : 1.0f);
        float cap_h = trim ? (float)CTFontGetCapHeight(font) : 0;
        put_line(&p, line, ox, r->rect[1] + (r->rect[3] + (cap_h > 0 ? cap_h : asc - desc)) * 0.5f);
    }
    return p.n;
}

// Shapes a frame's icons and text into `out`, 48 bytes each, and returns how many there are.
uint64_t rippope_render_shape(const Run *runs, size_t run_n, const Icon *icons, size_t icon_n, const uint8_t *text, size_t text_n, const Clip *clips, size_t clip_n, float scale, uint8_t *out, size_t out_n) {
    @autoreleasepool {
        if (!atlas) atlas = calloc(ATLAS, ATLAS);
        frame_no++;
        size_t cap = out_n / sizeof(Glyph);
        uint64_t n = shape_all(runs, run_n, icons, icon_n, text, text_n, clips, clip_n, scale, (Glyph *)(void *)out, cap);
        if (atlas_full) {
            // Start over with what this frame needs.
            atlas_reset();
            n = shape_all(runs, run_n, icons, icon_n, text, text_n, clips, clip_n, scale, (Glyph *)(void *)out, cap);
        }
        return n;
    }
}

// Copies the rows of the atlas that changed. Returns the first one in the low half and how many above.
uint64_t rippope_render_atlas(uint8_t *out, size_t n) {
    if (dirty_y1 <= dirty_y0) return 0;
    uint32_t y = dirty_y0, rows = dirty_y1 - dirty_y0;
    if ((size_t)rows * ATLAS > n) rows = (uint32_t)(n / ATLAS);
    memcpy(out, atlas + (size_t)y * ATLAS, (size_t)rows * ATLAS);
    dirty_y0 += rows;
    if (dirty_y0 >= dirty_y1) {
        dirty_y0 = ATLAS;
        dirty_y1 = 0;
    }
    return y | (uint64_t)rows << 32;
}

#define COPY(name, size) \
    void name(const void *from, size_t n, uint8_t *to, size_t room) { memcpy(to, from, n * size < room ? n * size : room); }
COPY(rippope_render_copy_quads, 80)
COPY(rippope_render_copy_tris, 64)
COPY(rippope_render_copy_strokes, 64)
COPY(rippope_render_copy_images, 64)
COPY(rippope_render_copy_clips, 32)

// MARK: the window

// Lies over the view `ui` made and leaves every event to it.
@interface RippopeStage : NSView
@end
@implementation RippopeStage
- (CALayer *)makeBackingLayer { return [CAMetalLayer layer]; }
- (NSView *)hitTest:(NSPoint)point { return nil; }
- (BOOL)isFlipped { return YES; }
@end

static RippopeStage *stage;

// Puts the layer over the app's window and returns it, or 0 if there is no window.
uint64_t rippope_render_attach(void) {
    @autoreleasepool {
        for (NSWindow *w in NSApp.windows) {
            NSView *under = w.contentView;
            if (!under || NSWidth(under.bounds) < 1) continue;
            stage = [[RippopeStage alloc] initWithFrame:under.bounds];
            stage.autoresizingMask = NSViewWidthSizable | NSViewHeightSizable;
            stage.layerContentsRedrawPolicy = NSViewLayerContentsRedrawNever;
            // While the window is dragged to a new size `ui` holds the main loop, so the last frame stretches.
            stage.layerContentsPlacement = NSViewLayerContentsPlacementScaleAxesIndependently;
            stage.wantsLayer = YES;
            CAMetalLayer *layer = (CAMetalLayer *)stage.layer;
            layer.opaque = YES;
            CGColorSpaceRef srgb = CGColorSpaceCreateWithName(kCGColorSpaceSRGB);
            layer.colorspace = srgb;
            CGColorSpaceRelease(srgb);
            layer.contentsScale = w.backingScaleFactor;
            [under addSubview:stage positioned:NSWindowAbove relativeTo:nil];
            return (uint64_t)(uintptr_t)(__bridge void *)layer;
        }
        return 0;
    }
}

// Width and height in points, pixels per point, then the pointer's place and 1 if it is over the window.
void rippope_render_measure(float *out, size_t n) {
    if (!stage || n < 6) return;
    NSWindow *w = stage.window;
    CAMetalLayer *layer = (CAMetalLayer *)stage.layer;
    CGFloat scale = w ? w.backingScaleFactor : 2.0;
    if (layer.contentsScale != scale) layer.contentsScale = scale;
    NSPoint at = w ? [stage convertPoint:w.mouseLocationOutsideOfEventStream fromView:nil] : NSZeroPoint;
    out[0] = (float)NSWidth(stage.bounds);
    out[1] = (float)NSHeight(stage.bounds);
    out[2] = (float)scale;
    out[3] = (float)at.x;
    out[4] = (float)at.y;
    out[5] = w && NSPointInRect(at, stage.bounds) ? 1.0f : 0.0f;
}

// MoltenVK prints everything it supports unless told not to. A value set outside wins.
void rippope_render_hush(void) { setenv("MVK_CONFIG_LOG_LEVEL", "1", 0); }

// Writes opaque sRGB pixels as a PNG.
uint32_t rippope_render_png(const uint8_t *path, size_t path_n, const uint8_t *rgba, size_t n, uint32_t w, uint32_t h) {
    if (n < (size_t)w * h * 4) return 0;
    @autoreleasepool {
        NSString *name = [[NSString alloc] initWithBytes:path length:path_n encoding:NSUTF8StringEncoding];
        CGColorSpaceRef cs = CGColorSpaceCreateWithName(kCGColorSpaceSRGB);
        CGContextRef ctx = CGBitmapContextCreate((void *)rgba, w, h, 8, (size_t)w * 4, cs, (CGBitmapInfo)kCGImageAlphaNoneSkipLast);
        CGColorSpaceRelease(cs);
        CGImageRef img = CGBitmapContextCreateImage(ctx);
        CGContextRelease(ctx);
        CGImageDestinationRef to = CGImageDestinationCreateWithURL((__bridge CFURLRef)[NSURL fileURLWithPath:name], (__bridge CFStringRef)UTTypePNG.identifier, 1, NULL);
        bool ok = false;
        if (to) {
            CGImageDestinationAddImage(to, img, NULL);
            ok = CGImageDestinationFinalize(to);
            CFRelease(to);
        }
        CGImageRelease(img);
        return ok;
    }
}
