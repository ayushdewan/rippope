// The browser's side of rippope. The app is `rippope.wasm`, built from `app/web`; this gives it a window, input,
// storage and a clock, and turns its loop.
import { Mixer } from './audio.js';
import { Judge } from './judge.js';
import { Renderer } from './renderer.js';
import { loadFonts, metricsOf, Text, widthOf } from './text.js';

// The smallest window the layout is made for. A smaller page shows it reduced.
const MIN_W = 960;
const MIN_H = 600;
// Everything kept in the browser's storage starts with this.
const SHELF = 'rippope/';
const NOTHING_KEPT = 0xffffffffn;
const CAN_DRAW = 1n | 2n | 512n; // CAP_TRIS, CAP_ICONS, CAP_LAYER_OVERLAY
const EV = { resize: 2, move: 3, down: 4, up: 5, scroll: 6, key: 7, text: 8, blur: 12, focus: 13 };
const PRECISE = 0x400000;
const REPEAT = 16;
const KEYS = {
    Tab: 9, Enter: 13, Escape: 27, Backspace: 127, Delete: 63272,
    ArrowUp: 63232, ArrowDown: 63233, ArrowLeft: 63234, ArrowRight: 63235,
    F3: 63238,
    Home: 63273, End: 63275, PageUp: 63276, PageDown: 63277,
};

const canvas = document.getElementById('stage');
const keys = document.getElementById('keys');
const word = document.getElementById('word');
const utf8 = new TextDecoder();
const bytesOf = (text) => new TextEncoder().encode(text);

function say(text) {
    word.textContent = text;
    word.hidden = !text;
}

let app; // the exports of the module
let session = 0n;
let renderer;
let events = [];
let due = 0;
let mustDraw = true;
let stopped = false;
let size = { w: 0, h: 0, scale: 1, zoom: 1 };
const text = new Text();
const mixer = new Mixer();

const now = () => BigInt(Math.round(performance.now() * 1e6)) + 1n;
const bytes = (at, n) => new Uint8Array(app.memory.buffer, at >>> 0, n >>> 0);
const read = (at, n) => utf8.decode(bytes(at, n));
const words = (at, n) => new Uint32Array(app.memory.buffer, at >>> 0, n >>> 0);

// Calls an export that takes the session and some text.
function send(name, string) {
    const from = bytesOf(string);
    const at = app.blood_alloc(from.length || 1, 16) >>> 0;
    if (!at) throw new Error('out of memory');
    bytes(at, from.length).set(from);
    app[name](session, at, from.length);
    app.blood_free(at, from.length || 1);
    due = 0;
}

const keptKeys = () => Object.keys(localStorage).filter((key) => key.startsWith(SHELF)).map((key) => key.slice(SHELF.length));

const judge = new Judge({
    judged: (answer) => send('rippope_web_judged', JSON.stringify(answer)),
    traced: (answer) => send('rippope_web_traced', JSON.stringify(answer)),
    note: (string) => send('rippope_web_note', string),
});

// Hands over the events that wait, 24 bytes each.
function poll(_, wait, out, room) {
    const taken = events.splice(0, room);
    const v = new DataView(app.memory.buffer, out >>> 0, taken.length * 24);
    taken.forEach((e, i) => {
        v.setUint32(i * 24, e.kind, true);
        v.setUint32(i * 24 + 4, e.mods, true);
        v.setInt32(i * 24 + 8, e.a, true);
        v.setInt32(i * 24 + 12, e.b, true);
        v.setBigUint64(i * 24 + 16, e.at, true);
    });
    return BigInt(taken.length);
}

const hosts = {
    // `ui.WindowHost`
    blood_ui_capabilities: () => CAN_DRAW,
    blood_ui_open: () => 1n,
    blood_ui_measure_text: (_, at, n, pt, face) => widthOf(read(at, n), Number(face), pt),
    blood_ui_font_metrics: (_, pt, face, out) => {
        const m = metricsOf(Number(face));
        new Float32Array(app.memory.buffer, out >>> 0, 4).set([m.ascent * pt, m.descent * pt, 0, m.cap * pt]);
        return 4n;
    },
    blood_ui_clipboard_write: (_, at, n) => {
        navigator.clipboard?.writeText(read(at, n)).catch(() => {});
        return 1n;
    },
    blood_ui_poll: poll,
    // The rest of its arguments are for frames drawn while a window is dragged larger.
    blood_ui_poll_live: poll,

    // `sfx.AudioHost`
    rippope_audio_init: () => 1,
    rippope_audio_upload_stereo: (slot, at, n) => {
        mixer.upload(slot, new Float32Array(app.memory.buffer, at >>> 0, n >>> 0));
        return 1;
    },
    rippope_audio_play: (slot, gain, pitch, pan) => mixer.play(slot, gain, pitch, pan),
    rippope_audio_set_muted: (muted) => { mixer.muted = muted !== 0; },

    // `web.Page`
    rippope_web_shaders: (...at) => renderer.setShaders(...[0, 2, 4, 6].map((i) => read(at[i], at[i + 1]))),
    rippope_web_art: (id, at, n) => renderer.nameArt(id, read(at, n)),
    rippope_web_load: (at, n, out, room) => {
        const key = read(at, n);
        let kept = null;
        try { kept = key ? localStorage.getItem(SHELF + key) : keptKeys().join('\n'); } catch { /* storage is blocked */ }
        if (kept === null) return NOTHING_KEPT;
        const from = bytesOf(kept);
        if (from.length <= room) bytes(out, from.length).set(from);
        return BigInt(from.length);
    },
    rippope_web_save: (at, n, from, length) => {
        try {
            localStorage.setItem(SHELF + read(at, n), read(from, length));
            return 1;
        } catch (e) {
            return e.name === 'QuotaExceededError' || e.name === 'NS_ERROR_DOM_QUOTA_REACHED' ? 2 : 0;
        }
    },
    rippope_web_run: (at, n) => { judge.run(JSON.parse(read(at, n))); },
    rippope_web_stop: (which) => judge.stop(which),
    rippope_web_open_url: (at, n) => { open(read(at, n), '_blank', 'noopener'); },
    rippope_web_ask_paste: () => {
        navigator.clipboard?.readText().then(
            (string) => send('rippope_web_paste', string),
            () => send('rippope_web_note', 'The browser did not allow reading the clipboard'),
        );
    },
    rippope_web_shape: (runs, runCount, icons, iconCount, from, length, clips, clipCount) => {
        const n = text.shape(app.memory, runs >>> 0, runCount, icons >>> 0, iconCount, from >>> 0, length, clips >>> 0, clipCount, size.scale);
        const dirty = text.takeDirty();
        if (dirty) renderer.putLetters(dirty.rows, dirty.y);
        return n;
    },
    rippope_web_glyph_flags: (out, n) => {
        const to = words(out, n);
        for (let i = 0; i < n; i++) to[i] = text.words[i * 12 + 11];
    },
    rippope_web_draw: (quads, nq, tris, nt, strokes, ns, images, ni, clips, nc, order, no, batches, nb, lights, nl, t) => {
        const glyphs = new Uint8Array(text.glyphs, 0, text.count * 48);
        const data = [bytes(quads, nq * 80), bytes(tris, nt * 64), bytes(strokes, ns * 64), bytes(images, ni * 64), glyphs, bytes(clips, nc * 32), bytes(order, no * 4)];
        renderer.resize(canvas.pixels.w, canvas.pixels.h);
        renderer.draw(data, words(batches, nb), new Float32Array(app.memory.buffer, lights >>> 0, nl), [size.w, size.h, size.scale, t]);
    },
};

function measure() {
    const zoom = Math.min(1, innerWidth / MIN_W, innerHeight / MIN_H);
    const scale = devicePixelRatio * zoom;
    canvas.pixels = { w: Math.max(1, Math.round(innerWidth * devicePixelRatio)), h: Math.max(1, Math.round(innerHeight * devicePixelRatio)) };
    size = { w: canvas.pixels.w / scale, h: canvas.pixels.h / scale, scale, zoom };
}

function push(kind, a = 0, b = 0, mods = 0) {
    // Only the last place the pointer was matters.
    if (kind === EV.move && events.at(-1)?.kind === EV.move) events.pop();
    events.push({ kind, mods, a: Math.round(a), b: Math.round(b), at: now() });
}

// Cmd on a Mac and Ctrl elsewhere are the same key to the app.
const modsOf = (e) => (e.metaKey || e.ctrlKey ? 1 : 0) | (e.shiftKey ? 2 : 0) | (e.altKey ? 4 : 0) | (e.repeat ? REPEAT : 0);
const place = (e) => [(e.clientX / size.zoom) * 16, (e.clientY / size.zoom) * 16];
const type = (string) => { for (const c of string) push(EV.text, 0, c.codePointAt(0)); };

function listen() {
    canvas.addEventListener('pointermove', (e) => push(EV.move, ...place(e), modsOf(e)));
    canvas.addEventListener('pointerdown', (e) => {
        e.preventDefault();
        keys.focus({ preventScroll: true });
        if (e.button !== 0) return;
        canvas.setPointerCapture(e.pointerId);
        push(EV.move, ...place(e), modsOf(e));
        push(EV.down, ...place(e), modsOf(e));
    });
    canvas.addEventListener('pointerup', (e) => { if (e.button === 0) push(EV.up, ...place(e), modsOf(e)); });
    canvas.addEventListener('pointercancel', (e) => push(EV.up, ...place(e), modsOf(e)));
    canvas.addEventListener('pointerleave', () => push(EV.move, -16, -16));
    canvas.addEventListener('contextmenu', (e) => e.preventDefault());
    canvas.addEventListener('wheel', (e) => {
        e.preventDefault();
        const step = [1, 20, size.h][e.deltaMode] / (e.deltaMode ? 1 : size.zoom);
        push(EV.scroll, -e.deltaX * step * 16, -e.deltaY * step * 16, (modsOf(e) & ~REPEAT) | PRECISE);
    }, { passive: false });

    addEventListener('keydown', (e) => {
        if (e.isComposing || e.key === 'Process' || e.key === 'Dead') return;
        const mods = modsOf(e);
        const letter = [...e.key].length === 1;
        // AltGr types characters on many layouts, and Option does on a Mac.
        if (letter && (!(mods & 1) || e.getModifierState('AltGraph'))) {
            e.preventDefault();
            push(EV.text, 0, e.key.codePointAt(0), mods & (2 | REPEAT));
        } else if (letter) {
            const key = e.key.toLowerCase();
            // The browser keeps these. Pasting comes back as a `paste` event.
            if ('vqwtnrl'.includes(key) || (key === 'i' && e.altKey)) return;
            e.preventDefault();
            push(EV.key, key.codePointAt(0), 0, mods);
        } else if (KEYS[e.key]) {
            e.preventDefault();
            push(EV.key, KEYS[e.key], 0, mods);
        }
    });
    addEventListener('compositionend', (e) => { type(e.data); keys.value = ''; });
    keys.addEventListener('input', (e) => {
        // On-screen keyboards only say what they typed.
        if (!e.isComposing && e.inputType === 'insertText' && e.data) type(e.data);
        if (!e.isComposing) keys.value = '';
    });
    addEventListener('paste', (e) => {
        e.preventDefault();
        send('rippope_web_paste', e.clipboardData.getData('text/plain').replaceAll('\r\n', '\n'));
    });
    addEventListener('blur', () => push(EV.blur));
    addEventListener('focus', () => push(EV.focus));
    // Pages are often closed without another chance to save.
    const leave = () => {
        if (stopped) return;
        // Keys that were pressed since the last turn count too.
        app.rippope_web_frame(session, size.w, now(), 0);
        app.rippope_web_leave(session);
    };
    document.addEventListener('visibilitychange', () => { if (document.hidden) leave(); });
    addEventListener('pagehide', leave);
    addEventListener('resize', () => {
        measure();
        push(EV.resize, size.w * 16, size.h * 16);
        mustDraw = true;
    });
}

function turn() {
    try {
        if (mustDraw || events.length || performance.now() >= due) {
            const wait = app.rippope_web_frame(session, size.w, now(), mustDraw ? 1 : 0);
            mustDraw = false;
            due = performance.now() + wait - 4;
        }
        requestAnimationFrame(turn);
    } catch (e) {
        stopped = true;
        console.error(e);
        say('rippope stopped because of an error. Your code was saved a moment ago; reload the page to go on.');
    }
}

async function loadArt() {
    const names = await (await fetch('art/index.json')).json();
    await Promise.all(names.map(async (name) => {
        const picture = await (await fetch(`art/${name}.webp`)).blob();
        renderer.addArt(name, await createImageBitmap(picture, { premultiplyAlpha: 'none', colorSpaceConversion: 'none' }));
    }));
}

async function start() {
    renderer = await Renderer.open(canvas);
    renderer.device.lost.then(() => say('The graphics device was lost. Reload the page to go on.'));
    renderer.device.addEventListener('uncapturederror', (e) => console.error(e.error.message));
    const code = WebAssembly.compileStreaming(fetch('rippope.wasm'));
    await Promise.all([loadArt(), loadFonts()]);
    const module = await code;
    const env = {};
    // What is not here belongs to windows that a page does not have, and answers 0.
    for (const { name } of WebAssembly.Module.imports(module)) env[name] = hosts[name] ?? (() => 0n);
    app = (await WebAssembly.instantiate(module, { env })).exports;
    app.__wasm_call_ctors?.();
    measure();
    session = app.rippope_web_open(size.w, size.h, now());
    listen();
    keys.focus({ preventScroll: true });
    say('');
    requestAnimationFrame(turn);
}

start().catch((e) => {
    console.error(e);
    say(e.message);
});
