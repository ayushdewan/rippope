// Runs a compiled program once: standard input, output and errors, a clock and random numbers, and no files.
const MOST_OUTPUT = 32 << 20;
// The stack is set aside whole, however little of it a program uses. `clang-worker.js` asks for as much.
const STACK = 256 << 20;
const OK = 0;
const BAD_FD = 8;
const NOT_THERE = 44;
const NOT_SUPPORTED = 52;

class Exit extends Error {
    constructor(code) { super(); this.code = code; }
}

// What a trap means to someone who writes C++.
function crash(e) {
    const why = String(e.message);
    // The browser's own stack is much smaller than the one the program was given.
    if (/call stack/i.test(why)) return [139, 'Crashed: too many calls inside each other. A browser allows far fewer than the desktop app, so try this one there if it should work.'];
    if (/memory access out of bounds|table index/i.test(why)) return [139, 'Crashed: the program used memory that is not its own.'];
    if (/divide by zero|remainder/i.test(why)) return [136, 'Crashed: division by zero.'];
    if (/unreachable/i.test(why)) return [134, 'Crashed: the program aborted, or reached the end of a function that should return a value.'];
    return [134, `Crashed: ${why}`];
}

function start(module, input) {
    let memory;
    let read = 0;
    const out = { 1: [], 2: [] };
    let written = 0;
    const view = () => new DataView(memory.buffer);
    const clock = (id) => BigInt(Math.round((id === 0 ? performance.timeOrigin + performance.now() : performance.now()) * 1e6));
    const none = (count, size) => {
        view().setUint32(count, 0, true);
        view().setUint32(size, 0, true);
        return OK;
    };
    // Each piece of a scattered read or write.
    const pieces = (list, n) => Array.from({ length: n }, (_, i) => new Uint8Array(memory.buffer, view().getUint32(list + i * 8, true), view().getUint32(list + i * 8 + 4, true)));
    const calls = {
        args_get: () => OK,
        args_sizes_get: none,
        environ_get: () => OK,
        environ_sizes_get: none,
        clock_res_get: (_, at) => { view().setBigUint64(at, 1000n, true); return OK; },
        clock_time_get: (id, _, at) => { view().setBigUint64(at, clock(id), true); return OK; },
        fd_close: () => OK,
        fd_fdstat_get: (fd, at) => {
            if (fd > 2) return BAD_FD;
            new Uint8Array(memory.buffer, at, 24).fill(0);
            // A plain file, so output waits in a buffer instead of being sent line by line.
            view().setUint8(at, 4);
            view().setBigUint64(at + 8, ~0n, true);
            return OK;
        },
        fd_prestat_get: () => BAD_FD,
        fd_read: (fd, list, n, at) => {
            if (fd !== 0) return BAD_FD;
            let got = 0;
            for (const piece of pieces(list, n)) {
                const part = input.subarray(read, read + piece.length);
                piece.set(part);
                read += part.length;
                got += part.length;
            }
            view().setUint32(at, got, true);
            return OK;
        },
        fd_write: (fd, list, n, at) => {
            if (!out[fd]) return BAD_FD;
            let put = 0;
            for (const piece of pieces(list, n)) {
                out[fd].push(piece.slice());
                put += piece.length;
            }
            written += put;
            if (written > MOST_OUTPUT) throw new Exit(153);
            view().setUint32(at, put, true);
            return OK;
        },
        fd_seek: () => 70,
        path_open: () => NOT_THERE,
        proc_exit: (code) => { throw new Exit(code); },
        random_get: (at, n) => {
            for (let i = 0; i < n; i += 65536) crypto.getRandomValues(new Uint8Array(memory.buffer, at + i, Math.min(65536, n - i)));
            return OK;
        },
        sched_yield: () => OK,
    };
    const imports = {};
    for (const { module: from, name } of WebAssembly.Module.imports(module)) (imports[from] ??= {})[name] = calls[name] ?? (() => NOT_SUPPORTED);
    const instance = new WebAssembly.Instance(module, imports);
    memory = instance.exports.memory;
    const text = (fd) => {
        const utf8 = new TextDecoder();
        return out[fd].map((part) => utf8.decode(part, { stream: true })).join('') + utf8.decode();
    };

    postMessage({ started: true });
    const from = performance.now();
    let exit_code = 0;
    let why = '';
    try {
        instance.exports._start();
    } catch (e) {
        if (e instanceof Exit) exit_code = e.code;
        else [exit_code, why] = crash(e);
        if (exit_code === 153) why = 'Stopped: the program wrote more than 32 MB.';
    }
    const elapsed_ms = Math.round(performance.now() - from);
    const peak_kb = Math.max(0, memory.buffer.byteLength - STACK) >> 10;
    return { stdout: text(1), stderr: text(2) + why, exit_code, elapsed_ms, peak_kb };
}

onmessage = ({ data: { module, input } }) => postMessage(start(module, new TextEncoder().encode(input)));
