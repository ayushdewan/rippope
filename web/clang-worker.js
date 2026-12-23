// Compiles C++ to WebAssembly with a Clang that is itself WebAssembly. It is about 20 MB and is fetched once.
const CLANG = 'https://cdn.jsdelivr.net/npm/@yowasp/clang@22.0.0-git20695-13/gen/bundle.js';

// This Clang's C++ library was built without exceptions, so throwing can only end the program.
const THROW = `
extern "C" {
void* malloc(unsigned long);
long write(int, const void*, unsigned long);
[[noreturn]] void _Exit(int);
void* __cxa_allocate_exception(unsigned long n) { return malloc(n); }
void __cxa_free_exception(void*) {}
[[noreturn]] void __cxa_throw(void*, void*, void (*)(void*)) {
    static const char why[] = "The program threw an exception. The browser's compiler cannot catch them; the desktop app can.\\n";
    write(2, why, sizeof why - 1);
    _Exit(134);
}
}
`;

const FLAGS = [
    '-std=c++20', '-O2', '-I.', '-fdiagnostics-color=never', '-Wno-unused-result',
    '-D_WASI_EMULATED_SIGNAL', '-D_WASI_EMULATED_PROCESS_CLOCKS', '-D_WASI_EMULATED_GETPID', '-D_WASI_EMULATED_MMAN',
    '-lwasi-emulated-signal', '-lwasi-emulated-process-clocks', '-lwasi-emulated-getpid', '-lwasi-emulated-mman',
    // As much stack as judges give, placed so that running out of it stops the program.
    '-Wl,-z,stack-size=268435456', '-Wl,--stack-first',
];

let clang;
async function load() {
    let told = -1;
    const fetchProgress = ({ totalLength, doneLength }) => {
        const share = Math.floor((doneLength / totalLength) * 20) * 5;
        if (share !== told) postMessage({ note: `Fetching the C++ compiler, about 20 MB, the first time only: ${share}%` });
        told = share;
    };
    fetchProgress({ totalLength: 1, doneLength: 0 });
    const { runClang } = await import(CLANG);
    // Any call loads the rest.
    await runClang(['clang++', '--version'], {}, { stdout: () => {}, stderr: () => {}, fetchProgress });
    postMessage({ note: 'Compiling…' });
    return runClang;
}

onmessage = async ({ data: { source, shim } }) => {
    clang ??= load();
    let run;
    try {
        run = await clang;
    } catch (e) {
        console.error(e);
        postMessage({ unreachable: true });
        return;
    }
    const from = performance.now();
    const utf8 = new TextDecoder();
    let log = '';
    const listen = (bytes) => { if (bytes) log += utf8.decode(bytes, { stream: true }); };
    const files = { 'solution.cpp': source, 'throw.cpp': THROW, bits: { 'stdc++.h': shim } };
    let module = null;
    try {
        const made = await run(['clang++', ...FLAGS, 'solution.cpp', 'throw.cpp', '-o', 'solution.wasm'], files, { stdout: listen, stderr: listen });
        module = await WebAssembly.compile(made['solution.wasm']);
    } catch (e) {
        log ||= String(e);
    }
    postMessage({ module, log, ms: Math.round(performance.now() - from) });
};
