import { Mixer } from './audio.js';
import { Renderer } from './renderer.js';
import { loadFonts, metricsOf, Text, widthOf } from './text.js';

const MIN_W = 960;
const MIN_H = 600;
const NOTHING_KEPT = 0xffffffffn;
const CAP_TRIS = 1n;
const CAP_ICONS = 2n;
const CAP_LAYER_OVERLAY = 512n;
const CAN_DRAW = CAP_TRIS | CAP_ICONS | CAP_LAYER_OVERLAY;
const EV = { resize: 2, move: 3, down: 4, up: 5, scroll: 6, key: 7, text: 8, blur: 12, focus: 13 };
const PRECISE = 0x400000;
const REPEAT = 16;
const KEYS = {
    Tab: 9, Enter: 13, Escape: 27, Backspace: 127, Delete: 63272,
    ArrowUp: 63232, ArrowDown: 63233, ArrowLeft: 63234, ArrowRight: 63235,
    F3: 63238,
    Home: 63273, End: 63275, PageUp: 63276, PageDown: 63277,
};

const utf8 = new TextDecoder();
const encoder = new TextEncoder();
const bytesOf = (value) => encoder.encode(value);

export function mountRippopeHost({ canvas, keys, word, bridge, isOverlayOpen, onNight }) {
    let app = null;
    let session = 0n;
    let renderer = null;
    let events = [];
    let due = 0;
    let mustDraw = true;
    let stopped = false;
    let unmounted = false;
    let inWasm = false;
    let rafId = 0;
    // Pictures that come by day and by night, and the fetches of those that the app asked for.
    let pairs = new Set();
    // The files that the heroes' and creatures' pictures were made from. The app fetches those pictures when it needs them.
    let sprites = '';
    const fetching = new Set();
    let size = { w: 0, h: 0, scale: 1, zoom: 1 };
    const text = new Text();
    const mixer = new Mixer();
    const abort = new AbortController();

    const say = (msg) => {
        if (!word) return;
        word.textContent = msg;
        word.hidden = !msg;
    };

    const now = () => BigInt(Math.round(performance.now() * 1e6)) + 1n;
    const bytes = (at, n) => new Uint8Array(app.memory.buffer, at >>> 0, n >>> 0);
    const read = (at, n) => utf8.decode(bytes(at, n));
    // Copies `value` out if there is room for it, and returns how long it is.
    const give = (value, out, room) => {
        const from = bytesOf(value);
        if (from.length <= room) bytes(out, from.length).set(from);
        return BigInt(from.length);
    };
    const words = (at, n) => new Uint32Array(app.memory.buffer, at >>> 0, n >>> 0);

    function withWasm(fn) {
        inWasm = true;
        try {
            return fn();
        } finally {
            inWasm = false;
        }
    }

    function send(name, string) {
        if (stopped || unmounted || !app || !session) return;
        if (inWasm) {
            queueMicrotask(() => send(name, string));
            return;
        }
        const from = bytesOf(string);
        const at = app.blood_alloc(from.length || 1, 16) >>> 0;
        if (!at) throw new Error('out of memory');
        bytes(at, from.length).set(from);
        withWasm(() => app[name](session, at, from.length));
        app.blood_free(at, from.length || 1);
        due = 0;
    }

    function poll(_, _wait, out, room) {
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
        blood_ui_poll_live: poll,

        rippope_audio_init: () => 1,
        rippope_audio_upload_stereo: (slot, at, n) => {
            mixer.upload(slot, new Float32Array(app.memory.buffer, at >>> 0, n >>> 0));
            return 1;
        },
        rippope_audio_play: (slot, gain, pitch, pan) => mixer.play(slot, gain, pitch, pan),
        rippope_audio_set_muted: (muted) => { mixer.muted = muted !== 0; },

        rippope_web_shaders: (...at) => renderer.setShaders(...[0, 2, 4, 6].map((i) => read(at[i], at[i + 1]))),
        rippope_web_art: (id, at, n) => renderer.nameArt(id, read(at, n)),
        rippope_web_comes_by_night: (at, n) => (pairs.has(read(at, n)) ? 1 : 0),
        rippope_web_sprites: (out, room) => give(sprites, out, room),
        rippope_web_fetch_art: (id, at, n) => {
            const job = fetchArt(id, read(at, n)).finally(() => fetching.delete(job));
            fetching.add(job);
        },
        rippope_web_blend_art: (day, night) => renderer.blendArt(day, night),
        rippope_web_forget_art: (id) => renderer.forgetArt(id),
        rippope_web_show_night: (night) => onNight(pairs.has('cutaway_arena') ? night : 0),
        rippope_web_local_second: () => {
            const now = new Date();
            return now.getHours() * 3600 + now.getMinutes() * 60 + now.getSeconds();
        },
        rippope_web_load: (at, n, out, room) => {
            const key = read(at, n);
            const kept = bridge.load(key);
            if (kept === null) return NOTHING_KEPT;
            return give(kept, out, room);
        },
        rippope_web_save: (at, n, from, length, rev) => {
            bridge.save(read(at, n), read(from, length), Number(rev));
        },
        rippope_web_run: (at, n) => {
            bridge.run(JSON.parse(read(at, n)));
        },
        rippope_web_stop: (which) => {
            bridge.stop(which);
        },
        rippope_web_open_url: (at, n) => {
            window.open(read(at, n), '_blank', 'noopener');
        },
        rippope_web_open_arena: () => {
            bridge.openArena();
        },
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
        rippope_web_draw: (quads, nq, tris, nt, strokes, ns, images, ni, clips, nc, order, no, batches, nb, lights, nl, t, turned) => {
            const glyphs = new Uint8Array(text.glyphs, 0, text.count * 48);
            const data = [bytes(quads, nq * 80), bytes(tris, nt * 64), bytes(strokes, ns * 64), bytes(images, ni * 64), glyphs, bytes(clips, nc * 32), bytes(order, no * 4)];
            renderer.resize(canvas.pixels.w, canvas.pixels.h);
            renderer.draw(data, words(batches, nb), new Float32Array(app.memory.buffer, lights >>> 0, nl), [size.w, size.h, size.scale, t], turned);
        },
    };

    function measure() {
        const rect = canvas.getBoundingClientRect();
        const cssW = Math.max(1, rect.width || innerWidth);
        const cssH = Math.max(1, rect.height || Math.max(1, innerHeight - 28));
        const zoom = Math.min(1, cssW / MIN_W, cssH / MIN_H);
        const scale = devicePixelRatio * zoom;
        canvas.pixels = { w: Math.max(1, Math.round(cssW * devicePixelRatio)), h: Math.max(1, Math.round(cssH * devicePixelRatio)) };
        size = { w: canvas.pixels.w / scale, h: canvas.pixels.h / scale, scale, zoom };
    }

    function push(kind, a = 0, b = 0, mods = 0) {
        if (kind === EV.move && events.at(-1)?.kind === EV.move) events.pop();
        events.push({ kind, mods, a: Math.round(a), b: Math.round(b), at: now() });
    }

    const modsOf = (e) => (e.metaKey || e.ctrlKey ? 1 : 0) | (e.shiftKey ? 2 : 0) | (e.altKey ? 4 : 0) | (e.repeat ? REPEAT : 0);
    const place = (e) => {
        const rect = canvas.getBoundingClientRect();
        return [((e.clientX - rect.left) / size.zoom) * 16, ((e.clientY - rect.top) / size.zoom) * 16];
    };
    const type = (string) => { for (const c of string) push(EV.text, 0, c.codePointAt(0)); };

    const leave = () => {
        if (stopped || !app || !session) return;
        bridge.beginLeaveFlush();
        try {
            withWasm(() => {
                app.rippope_web_frame(session, size.w, now(), 0);
                app.rippope_web_leave(session);
            });
        } finally {
            bridge.endLeaveFlush();
        }
    };

    function listen() {
        const sig = { signal: abort.signal };
        canvas.addEventListener('pointermove', (e) => {
            if (isOverlayOpen()) return;
            push(EV.move, ...place(e), modsOf(e));
        }, sig);
        canvas.addEventListener('pointerdown', (e) => {
            if (isOverlayOpen()) return;
            e.preventDefault();
            keys.focus({ preventScroll: true });
            if (e.button !== 0) return;
            canvas.setPointerCapture(e.pointerId);
            push(EV.move, ...place(e), modsOf(e));
            push(EV.down, ...place(e), modsOf(e));
        }, sig);
        canvas.addEventListener('pointerup', (e) => {
            if (isOverlayOpen()) return;
            if (e.button === 0) push(EV.up, ...place(e), modsOf(e));
        }, sig);
        canvas.addEventListener('pointercancel', (e) => push(EV.up, ...place(e), modsOf(e)), sig);
        canvas.addEventListener('pointerleave', () => push(EV.move, -16, -16), sig);
        canvas.addEventListener('contextmenu', (e) => e.preventDefault(), sig);
        canvas.addEventListener('wheel', (e) => {
            if (isOverlayOpen()) return;
            e.preventDefault();
            const step = [1, 20, size.h][e.deltaMode] / (e.deltaMode ? 1 : size.zoom);
            push(EV.scroll, -e.deltaX * step * 16, -e.deltaY * step * 16, (modsOf(e) & ~REPEAT) | PRECISE);
        }, { passive: false, signal: abort.signal });

        addEventListener('keydown', (e) => {
            if (isOverlayOpen()) return;
            if (e.isComposing || e.key === 'Process' || e.key === 'Dead') return;
            const mods = modsOf(e);
            const letter = [...e.key].length === 1;
            if (letter && (!(mods & 1) || e.getModifierState('AltGraph'))) {
                e.preventDefault();
                push(EV.text, 0, e.key.codePointAt(0), mods & (2 | REPEAT));
            } else if (letter) {
                const key = e.key.toLowerCase();
                if ('vqwtnrl'.includes(key) || (key === 'i' && e.altKey)) return;
                e.preventDefault();
                push(EV.key, key.codePointAt(0), 0, mods);
            } else if (KEYS[e.key]) {
                e.preventDefault();
                push(EV.key, KEYS[e.key], 0, mods);
            }
        }, sig);
        addEventListener('compositionend', (e) => {
            if (isOverlayOpen()) return;
            type(e.data);
            keys.value = '';
        }, sig);
        keys.addEventListener('input', (e) => {
            if (isOverlayOpen()) return;
            if (!e.isComposing && e.inputType === 'insertText' && e.data) type(e.data);
            if (!e.isComposing) keys.value = '';
        }, sig);
        addEventListener('paste', (e) => {
            if (isOverlayOpen()) return;
            e.preventDefault();
            send('rippope_web_paste', e.clipboardData.getData('text/plain').replaceAll('\r\n', '\n'));
        }, sig);
        addEventListener('blur', () => push(EV.blur), sig);
        addEventListener('focus', () => push(EV.focus), sig);
        document.addEventListener('visibilitychange', () => { if (document.hidden) leave(); }, sig);
        addEventListener('pagehide', leave, sig);
        addEventListener('resize', () => {
            measure();
            push(EV.resize, size.w * 16, size.h * 16);
            mustDraw = true;
        }, sig);
    }

    function turn() {
        if (unmounted || stopped) return;
        try {
            if (mustDraw || events.length || performance.now() >= due) {
                const wait = withWasm(() => app.rippope_web_frame(session, size.w, now(), mustDraw ? 1 : 0));
                mustDraw = false;
                due = performance.now() + wait - 4;
            }
            rafId = requestAnimationFrame(turn);
        } catch (e) {
            stopped = true;
            console.error(e);
            say('rippope stopped because of an error. Your code was saved a moment ago; reload the page to go on.');
        }
    }

    const unpack = (picture) => createImageBitmap(picture, { premultiplyAlpha: 'none', colorSpaceConversion: 'none' });

    // Fetches picture `file` for the app, which knows it as `id` from then on, and tells it how that went.
    async function fetchArt(id, file, tries = 1) {
        const answer = await fetch(`art/${file}.webp`).catch(() => null);
        const picture = answer?.ok ? await answer.blob().catch(() => null) : null;
        if (unmounted) return;
        if (!picture && !(answer?.status < 500 && !answer.ok)) {
            // A laptop that wakes up may take a while to find its network.
            setTimeout(() => !unmounted && fetchArt(id, file, tries + 1), Math.min(tries, 6) * 5000);
            return;
        }
        const bitmap = picture && (await unpack(picture).catch(() => null));
        if (unmounted || !renderer) {
            bitmap?.close();
            return;
        }
        if (bitmap) renderer.putArt(id, renderer.upload(bitmap));
        send('rippope_web_fetched', JSON.stringify({ file, id: bitmap ? id : 0 }));
    }

    async function loadArt() {
        const index = await (await fetch('art/index.json')).json();
        sprites = index.sprites.join('\n');
        const names = index.props;
        const nights = names.filter((name) => name.endsWith('_night'));
        pairs = new Set(nights.map((name) => name.slice(0, -'_night'.length)));
        // The app fetches those itself, once it knows the hour and what the player prefers.
        const plain = names.filter((name) => !pairs.has(name) && !nights.includes(name));
        await Promise.all(plain.map(async (name) => {
            const picture = await (await fetch(`art/${name}.webp`)).blob();
            if (unmounted) return;
            const bitmap = await unpack(picture);
            if (unmounted || !renderer) {
                bitmap.close();
                return;
            }
            renderer.addArt(name, bitmap);
        }));
    }

    const boot = (async () => {
        say('Lighting the torches…');
        renderer = await Renderer.open(canvas, () => unmounted);
        if (!renderer || unmounted) {
            renderer?.device?.destroy?.();
            return;
        }
        renderer.device.lost.then(() => {
            if (!unmounted) say('The graphics device was lost. Reload the page to go on.');
        });
        renderer.device.addEventListener('uncapturederror', (e) => console.error(e.error.message));

        const wasmUrl = import.meta.env?.DEV ? `rippope.wasm?t=${Date.now()}` : 'rippope.wasm';
        const code = WebAssembly.compileStreaming(fetch(wasmUrl));
        await Promise.all([loadArt(), loadFonts(), bridge.hydrate()]);
        const module = await code;
        if (unmounted) {
            renderer.device?.destroy?.();
            return;
        }

        const env = {};
        for (const { name } of WebAssembly.Module.imports(module)) env[name] = hosts[name] ?? (() => 0n);
        app = (await WebAssembly.instantiate(module, { env })).exports;
        app.__wasm_call_ctors?.();
        measure();
        session = withWasm(() => app.rippope_web_open(size.w, size.h, now()));
        await Promise.all(fetching);
        if (unmounted) return;
        bridge.attach({
            onKept: (ack) => send('rippope_web_kept', JSON.stringify(ack)),
            onJudged: (answer) => send('rippope_web_judged', JSON.stringify(answer)),
            onTraced: (answer) => send('rippope_web_traced', JSON.stringify(answer)),
            onNote: (msg) => send('rippope_web_note', msg),
            onDuel: (duel) => send('rippope_web_duel', JSON.stringify(duel)),
        });
        listen();
        if (!isOverlayOpen()) keys.focus({ preventScroll: true });
        say('');
        rafId = requestAnimationFrame(turn);
    })().catch((e) => {
        if (!unmounted) {
            console.error(e);
            say(e?.message || String(e));
        }
    });

    return {
        ready: boot,
        unmount() {
            if (unmounted) return;
            unmounted = true;
            cancelAnimationFrame(rafId);
            abort.abort();
            try {
                leave();
            } catch {
                stopped = true;
            }
            bridge.detach();
            mixer.destroy();
            if (renderer?.device) {
                try {
                    renderer.device.destroy();
                } catch {
                    renderer = null;
                }
            }
            renderer = null;
            app = null;
            session = 0n;
        },
    };
}
