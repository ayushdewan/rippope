// Builds and runs programs in workers, so a program that never ends can be stopped without stopping the page.
// Verdicts are not made here: `judge.grade` makes them from what each run left behind, as it does on the desktop.
// Extra time for a message to arrive, in ms.
const GRACE = 100;

// A worker that takes one task at a time.
class Helper {
    constructor(file) { this.file = file; }

    // Resolves with the answer, or with nothing if it took more than `limit` ms from when it said it had started.
    ask(task, limit = 0, heard = () => {}) {
        this.worker ??= new Worker(new URL(this.file, import.meta.url), { type: 'module' });
        const { worker } = this;
        return new Promise((resolve, reject) => {
            let timer = 0;
            const stop = () => {
                clearTimeout(timer);
                worker.terminate();
                this.worker = null;
            };
            worker.onmessage = ({ data }) => {
                if (data.note) {
                    heard(data.note);
                } else if (data.started) {
                    if (limit) timer = setTimeout(() => { stop(); resolve(null); }, limit + GRACE);
                } else if (data.unreachable) {
                    // The next task tries again with a new worker.
                    stop();
                    reject(new Error('it could not be downloaded. Check your connection and try again'));
                } else {
                    clearTimeout(timer);
                    resolve(data);
                }
            };
            worker.onerror = (e) => {
                stop();
                reject(new Error(e.message || `${this.file} could not be loaded`));
            };
            worker.postMessage(task);
        });
    }
}

export class Judge {
    // `tell` has `judged` and `traced` for the answers, and `note` for what the visitor should know meanwhile.
    constructor(tell) {
        this.tell = tell;
        this.compiler = new Helper('clang-worker.js');
        this.runner = new Helper('run-worker.js');
        this.python = new Helper('python-worker.js');
        // The debugger never waits for the judge.
        this.tracer = new Helper('python-worker.js');
    }

    async run(job) {
        if (job.kind === 'trace') {
            this.tell.traced(await this.trace(job).catch((e) => ({ trouble: this.lost('debugger', e), log: '', raw: '', output: '' })));
        } else {
            const work = job.lang === 'python' ? this.judgePython(job) : this.judgeCpp(job);
            this.tell.judged(await work.catch((e) => ({ trouble: this.lost('judge', e), compiled: false, log: '', compile_ms: 0, runs: [] })));
        }
    }

    lost(what, e) {
        return `The ${what} did not run: ${e.message}.`;
    }

    async judgeCpp(job) {
        const built = await this.compiler.ask({ source: job.source, shim: job.shim }, 0, this.tell.note);
        const out = { trouble: '', compiled: Boolean(built.module), log: built.log, compile_ms: built.ms, runs: [] };
        if (built.module) out.runs = await this.runAll(this.runner, job, (input) => ({ module: built.module, input }));
        return out;
    }

    async judgePython(job) {
        const checked = await this.python.ask({ kind: 'check', source: job.source }, 0, this.tell.note);
        const out = { trouble: '', compiled: !checked.log, log: checked.log, compile_ms: checked.ms, runs: [] };
        if (out.compiled) out.runs = await this.runAll(this.python, job, (input) => ({ kind: 'run', source: job.source, input }));
        return out;
    }

    // One case after another, so they do not slow each other down.
    async runAll(helper, job, taskFor) {
        const limit = Math.max(200, job.limit_ms);
        const runs = [];
        for (const input of job.inputs) {
            const run = await helper.ask(taskFor(input), limit);
            const late = !run || run.elapsed_ms > limit;
            runs.push({ stdout: '', stderr: '', exit_code: 0, elapsed_ms: limit, ...run, timed_out: late });
        }
        return runs;
    }

    async trace(job) {
        const checked = await this.tracer.ask({ kind: 'check', source: job.source }, 0, this.tell.note);
        if (checked.log) return { trouble: '', log: checked.log, raw: '', output: '' };
        const traced = await this.tracer.ask({ kind: 'trace', source: job.source, input: job.inputs[0] }, job.limit_ms);
        return { trouble: traced ? '' : 'The program ran for too long to be recorded.', log: '', raw: '', output: '', ...traced };
    }
}
