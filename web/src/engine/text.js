// Measures, shapes and rasterizes text, by the same rules as `pkg/render/host_mac.m`. A canvas gives whole strings
// rather than single glyphs, so the atlas keeps one picture for each run of text.
import { ICONS } from './icons.js';

export const ATLAS = 4096;
const PAD = 2;
const FACE_DISPLAY = 19;
const UNCLIPPED = [-1e6, -1e6, 1e6, 1e6];
const utf8 = new TextDecoder();

const SYSTEM = 'system-ui, sans-serif';
const MONO = 'ui-monospace, Menlo, Consolas, monospace';
const WEIGHTS = { 1: 500, 2: 600, 3: 700, 5: 300 };
const FILES = { 16: 'FiraCode', 17: 'STIXTwoMath', 18: 'STIXTwoTextItalic', 19: 'Grenze', 20: 'FiraCodePlain', 21: 'GrenzeMedium', 22: 'GrenzeMediumItalic' };

export async function loadFonts() {
    await Promise.all(Object.values(FILES).map(async (name) => {
        const face = new FontFace(`rp ${name}`, `url(fonts/${name}.woff2)`);
        document.fonts.add(await face.load());
    }));
}

function fontOf(face, pt) {
    if (FILES[face]) return `${pt}px "rp ${FILES[face]}", ${face === 16 || face === 20 ? MONO : SYSTEM}`;
    return `${WEIGHTS[face] ?? 400} ${pt}px ${face === 4 ? MONO : SYSTEM}`;
}

function context() {
    return new OffscreenCanvas(64, 64).getContext('2d', { willReadFrequently: true });
}
const ruler = context();
const brush = context();

// Forgets everything once it has grown past `most`.
class Memo extends Map {
    constructor(most) { super(); this.most = most; }
    get(key, make) {
        let v = super.get(key);
        if (v === undefined) {
            if (this.size >= this.most) this.clear();
            v = make();
            this.set(key, v);
        }
        return v;
    }
}

const metrics = new Map();
// Ascent, descent and cap height for a size of 1.
export function metricsOf(face) {
    let m = metrics.get(face);
    if (!m) {
        ruler.font = fontOf(face, 1000);
        const h = ruler.measureText('H');
        m = { ascent: h.fontBoundingBoxAscent / 1000, descent: h.fontBoundingBoxDescent / 1000, cap: h.actualBoundingBoxAscent / 1000 };
        metrics.set(face, m);
    }
    return m;
}

const widths = new Memo(20000);
export function widthOf(text, face, pt) {
    return widths.get(`${face} ${pt} ${text}`, () => {
        ruler.font = fontOf(face, pt);
        ruler.textRendering = 'geometricPrecision';
        return ruler.measureText(text).width;
    });
}

const cuts = new Memo(4000);
// `text`, or as much of it as fits in `room` with an ellipsis after it.
function fitted(text, face, pt, room) {
    if (!(room > 20) || widthOf(text, face, pt) <= room + 1) return text;
    return cuts.get(`${face} ${pt} ${room} ${text}`, () => {
        const all = [...text];
        let low = 0;
        let high = all.length;
        while (low < high) {
            const mid = (low + high + 1) >> 1;
            if (widthOf(`${all.slice(0, mid).join('')}…`, face, pt) <= room) low = mid;
            else high = mid - 1;
        }
        return `${all.slice(0, low).join('').trimEnd()}…`;
    });
}

const wraps = new Memo(2000);
function wrapped(text, face, pt, room) {
    return wraps.get(`${face} ${pt} ${room} ${text}`, () => {
        const lines = [];
        for (const paragraph of text.split('\n')) {
            let line = '';
            for (const word of paragraph.match(/\S+\s*|\s+/g) ?? ['']) {
                if (line && widthOf((line + word).trimEnd(), face, pt) > room) {
                    lines.push(line.trimEnd());
                    line = '';
                }
                line += word;
            }
            lines.push(line.trimEnd());
        }
        return lines;
    });
}

export class Text {
    constructor() {
        this.atlas = new Uint8Array(ATLAS * ATLAS);
        this.glyphs = new ArrayBuffer(48 * 1024);
        this.reset();
    }

    reset() {
        this.cells = new Map();
        this.atlas.fill(0);
        this.x = this.y = this.high = 0;
        this.dirty = [0, ATLAS];
        this.full = false;
    }

    // Room for w by h pixels with a clear margin around them, or nothing when the atlas is full.
    place(w, h) {
        if (this.x + w + PAD * 2 > ATLAS) {
            this.x = 0;
            this.y += this.high;
            this.high = 0;
        }
        if (this.y + h + PAD * 2 > ATLAS) {
            this.full = true;
            return null;
        }
        const at = { x: this.x + PAD, y: this.y + PAD, w, h };
        this.x += w + PAD * 2;
        this.high = Math.max(this.high, h + PAD * 2);
        return at;
    }

    // Draws a new cell with `paint` and keeps how much it covers of each pixel.
    raster(key, w, h, extra, paint) {
        const at = this.place(w, h);
        if (!at) return null;
        const { canvas } = brush;
        if (canvas.width < w || canvas.height < h) {
            canvas.width = Math.max(canvas.width, w);
            canvas.height = Math.max(canvas.height, h);
        }
        brush.save();
        brush.clearRect(0, 0, w, h);
        brush.fillStyle = brush.strokeStyle = '#fff';
        paint(brush);
        brush.restore();
        const { data } = brush.getImageData(0, 0, w, h);
        for (let row = 0; row < h; row++) {
            const to = (at.y + row) * ATLAS + at.x;
            for (let i = 0; i < w; i++) this.atlas[to + i] = data[(row * w + i) * 4 + 3];
        }
        this.dirty = [Math.min(this.dirty[0], at.y), Math.max(this.dirty[1], at.y + h)];
        const cell = { ...at, ...extra };
        this.cells.set(key, cell);
        return cell;
    }

    // `text` with its origin `bin` quarters of a pixel right of the grid.
    line(text, face, pt, bin) {
        const key = `${face} ${pt} ${bin} ${text}`;
        const had = this.cells.get(key);
        if (had) return had;
        const { scale } = this;
        ruler.font = fontOf(face, pt);
        ruler.textRendering = 'geometricPrecision';
        const m = ruler.measureText(text);
        const sub = bin / 4;
        const left = Math.floor(-m.actualBoundingBoxLeft * scale + sub) - 1;
        const right = Math.min(Math.ceil(m.actualBoundingBoxRight * scale + sub) + 1, left + ATLAS - PAD * 2);
        const top = Math.ceil(m.actualBoundingBoxAscent * scale) + 1;
        const bottom = Math.ceil(m.actualBoundingBoxDescent * scale) + 1;
        if (right - left < 3 || top + bottom < 3) {
            const none = { w: 0 };
            this.cells.set(key, none);
            return none;
        }
        return this.raster(key, right - left, top + bottom, { left, top }, (c) => {
            c.setTransform(scale, 0, 0, scale, sub - left, top);
            c.font = fontOf(face, pt);
            c.textRendering = 'geometricPrecision';
            c.fillText(text, 0, 0);
        });
    }

    icon(name, pt, w, h) {
        const key = `icon ${name} ${pt} ${w} ${h}`;
        const had = this.cells.get(key);
        if (had) return had;
        const draw = ICONS[name];
        if (!draw) return { w: 0 };
        // A symbol is a little larger than the letters it goes with.
        const side = Math.min((pt || (h / this.scale) * 0.82) * 1.22 * this.scale, w, h);
        return this.raster(key, w, h, {}, (c) => {
            c.setTransform(side / 24, 0, 0, side / 24, (w - side) / 2, (h - side) / 2);
            draw(c);
        });
    }

    put(x, y, cell, like) {
        if (!cell || cell.w === 0) return;
        const at = this.count * 48;
        if (at + 48 > this.glyphs.byteLength) {
            const more = new ArrayBuffer(this.glyphs.byteLength * 2);
            new Uint8Array(more).set(new Uint8Array(this.glyphs));
            this.glyphs = more;
            this.floats = new Float32Array(more);
            this.words = new Uint32Array(more);
        }
        this.floats.set([x, y, cell.w, cell.h, ...like.clip], at / 4);
        this.words[at / 4 + 8] = cell.x | (cell.y << 16);
        this.words[at / 4 + 9] = like.ink;
        this.floats[at / 4 + 10] = like.fade;
        this.words[at / 4 + 11] = like.flags;
        this.count++;
    }

    putLine(text, face, pt, x, base, like, shift) {
        // The line rests on a whole pixel, and its start on a quarter of one.
        const gx = Math.round((x + shift[0]) * this.scale * 4) / 4;
        const whole = Math.floor(gx);
        const cell = this.line(text, face, pt, (gx - whole) * 4);
        if (cell?.w) this.put(whole + cell.left, Math.round(base * this.scale) + shift[1] * this.scale - cell.top, cell, like);
    }

    // Shapes a frame. `memory` is the app's, and the rest are where its lists start and how long they are.
    shape(memory, runs, runCount, icons, iconCount, text, textLength, clips, clipCount, scale) {
        if (this.scale !== scale) {
            this.scale = scale;
            this.reset();
        }
        const all = () => {
            this.count = 0;
            this.floats = new Float32Array(this.glyphs);
            this.words = new Uint32Array(this.glyphs);
            const v = new DataView(memory.buffer);
            const read = (at, n) => utf8.decode(new Uint8Array(memory.buffer, text + at, n));
            const floats = (at) => [0, 4, 8, 12].map((i) => v.getFloat32(at + i, true));
            // The clip of a run or an icon, or nothing if none of it can show.
            const clipOf = (at, indexed, banded) => {
                let c = null;
                if (indexed) {
                    const ix = v.getUint32(at, true);
                    if (ix === 0xffffffff && banded) return UNCLIPPED;
                    if (ix >= clipCount) return null;
                    c = floats(clips + ix * 32);
                } else {
                    c = floats(at);
                }
                if (c.every((x) => x === 0)) return UNCLIPPED;
                return c[2] > 0 && c[3] > 0 ? [c[0], c[1], c[0] + c[2], c[1] + c[3]] : null;
            };
            for (let i = 0; i < iconCount; i++) {
                const at = icons + i * 48;
                const [off, n] = [v.getUint32(at + 32, true), v.getUint32(at + 36, true)];
                const [size, kind, weight] = [v.getUint16(at + 40, true), v.getUint8(at + 42), v.getUint8(at + 43)];
                const rect = floats(at);
                if ((kind & 3) !== 0 || v.getUint8(at + 47) === 0 || !(rect[2] > 0.5) || !(rect[3] > 0.5) || off + n > textLength) continue;
                const clip = clipOf(at + 16, kind & 64, false);
                if (!clip) continue;
                const [w, h] = [Math.max(8, Math.round(rect[2] * scale)), Math.max(8, Math.round(rect[3] * scale))];
                const flags = (weight & 0xf0) | ((kind & 0x3c) >> 2) | (kind & 128 ? 256 : 0);
                this.put(Math.round(rect[0] * scale), Math.round(rect[1] * scale), this.icon(read(off, n), size / 16, w, h), { clip, ink: v.getUint32(at + 44, true), fade: 0, flags });
            }
            for (let i = 0; i < runCount; i++) {
                const at = runs + i * 64;
                const [off, n] = [v.getUint32(at + 32, true), v.getUint32(at + 36, true)];
                const [size, face, align] = [v.getUint16(at + 40, true), v.getUint8(at + 42), v.getUint8(at + 43)];
                if (size === 0 || n === 0 || v.getUint8(at + 47) === 0 || off + n > textLength) continue;
                const [rx, ry, rw, rh] = floats(at);
                if (!(rw > 1) || !(rh > 1) || !Number.isFinite(rx) || !Number.isFinite(ry)) continue;
                const banded = (align & 72) === 72;
                const clip = clipOf(at + 16, align & 64, banded);
                if (!clip) continue;
                const shift = [v.getFloat32(at + 48, true), v.getFloat32(at + 52, true)];
                const [x, y] = [rx + shift[0], ry + shift[1]];
                if (x > clip[2] || y > clip[3] || x + rw < clip[0] || y + rh < clip[1]) continue;
                const band = banded ? v.getUint32(at + 20, true) & 255 : 0;
                const like = { clip, ink: v.getUint32(at + 44, true), fade: v.getFloat32(at + 60, true), flags: band | (align & 128 ? 256 : 0) | (face === FACE_DISPLAY && size >= 18 * 16 ? 512 : 0) };
                const pt = Math.max(size / 16, 6);
                const m = metricsOf(face);
                const string = read(off, n);
                const trim = align & 4;
                const aligned = (wide) => rx + (wide < rw ? (rw - wide) * [0, 0.5, 1, 0][align & 3] : 0);
                if (!trim && rh > pt * 2.2) {
                    // A paragraph: `ui` made the box from this same line height.
                    const high = (m.ascent + m.descent) * pt;
                    wrapped(string, face, pt, rw).forEach((line, row) => {
                        if ((row + 1) * high <= rh + 1) this.putLine(line, face, pt, aligned(widthOf(line, face, pt)), ry + row * high + m.ascent * pt, like, shift);
                    });
                    continue;
                }
                const line = fitted(string, face, pt, shift[0] < 0 ? 0 : rw);
                const drop = (trim && m.cap > 0 ? m.cap : m.ascent - m.descent) * pt;
                this.putLine(line, face, pt, aligned(widthOf(line, face, pt)), ry + (rh + drop) * 0.5, like, shift);
            }
        };
        all();
        if (this.full) {
            // Start over with what this frame needs.
            this.reset();
            all();
        }
        return this.count;
    }

    // The rows that changed since the last call, or nothing.
    takeDirty() {
        const [from, to] = this.dirty;
        this.dirty = [ATLAS, 0];
        return to > from ? { y: from, rows: this.atlas.subarray(from * ATLAS, to * ATLAS) } : null;
    }
}
