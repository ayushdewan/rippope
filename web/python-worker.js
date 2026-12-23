// Checks, runs and records Python programs with Pyodide, CPython built for WebAssembly.
const PYODIDE = 'https://cdn.jsdelivr.net/npm/pyodide@314.0.8/';

let python;
async function load() {
    postMessage({ note: 'Fetching Python, about 6 MB, the first time only…' });
    const [{ loadPyodide }, harness, tracer] = await Promise.all([
        import(`${PYODIDE}pyodide.mjs`),
        fetch(new URL('harness.py', import.meta.url)).then((r) => r.text()),
        fetch(new URL('trace_py.py', import.meta.url)).then((r) => r.text()),
    ]);
    const py = await loadPyodide({ indexURL: PYODIDE });
    py.FS.writeFile('trace_py.py', tracer);
    py.runPython(harness);
    postMessage({ note: 'Running…' });
    return py;
}

onmessage = async ({ data: { kind, source, input } }) => {
    python ??= load();
    let py;
    try {
        py = await python;
    } catch (e) {
        console.error(e);
        postMessage({ unreachable: true });
        return;
    }
    if (kind !== 'check') postMessage({ started: true });
    const from = performance.now();
    const answer = JSON.parse(py.globals.get(kind)(source, input ?? ''));
    const ms = Math.round(performance.now() - from);
    postMessage(kind === 'run' ? { ...answer, elapsed_ms: ms } : { ...answer, ms });
};
