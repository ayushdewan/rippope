// Builds and runs programs in workers, so a program that never ends can be stopped without stopping the page.
// Verdicts are not made here: `judge.Grader` makes them from what each run left behind, as it does on the desktop.
// Extra time for a message to arrive, in ms.
const GRACE = 100;

// Why a task ended that nobody waits for any more.
class Stopped extends Error {}

// A worker that takes one task at a time.
class Helper {
    constructor(file) { this.file = file; }

    // Ends the task under way, if there is one, and the worker with it.
    stop() {}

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
                this.stop = () => {};
            };
            this.stop = () => { stop(); reject(new Stopped()); };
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
                    this.stop = () => {};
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
    // `tell` has `judged` and `traced` for the answers, and `note` for what the visitor should know meanwhile. A run is
    // told step by step; `app/web/page.blood` says what a step looks like.
    constructor(tell) {
        this.tell = tell;
        this.compiler = new Helper('clang-worker.js');
        this.runner = new Helper('run-worker.js');
        this.python = new Helper('python-worker.js');
        // The debugger never waits for the judge.
        this.tracer = new Helper('python-worker.js');
    }

    async run(job) {
        const { run } = job;
        try {
            if (job.kind === 'trace') this.tell.traced({ run, ...await this.trace(job) });
            else await this.judge(job);
        } catch (e) {
            if (e instanceof Stopped) return;
            const lost = (what) => `The ${what} did not run: ${e.message}.`;
            if (job.kind === 'trace') this.tell.traced({ run, trouble: lost('debugger'), log: '', raw: '', output: '' });
            else this.tell.judged({ run, trouble: lost('judge') });
        }
    }

    // Stops the judge, or the debugger if `which` is 1.
    stop(which) {
        for (const helper of which === 1 ? [this.tracer] : [this.compiler, this.runner, this.python]) helper.stop();
    }

    async judge(job) {
        const { run } = job;
        const python = job.lang === 'python';
        const made = python
            ? await this.python.ask({ kind: 'check', source: job.source }, 0, this.tell.note)
            : await this.compiler.ask({ source: job.source, shim: job.shim }, 0, this.tell.note);
        const ok = python ? !made.log : Boolean(made.module);
        this.tell.judged({ run, built: { ok, log: made.log, ms: made.ms } });
        if (!ok) return;
        const limit = Math.max(200, job.limit_ms);
        // One case after another, so they do not slow each other down.
        for (const input of job.inputs) {
            const ran = python
                ? await this.python.ask({ kind: 'run', source: job.source, input }, limit)
                : await this.runner.ask({ module: made.module, input }, limit);
            const timed_out = !ran || ran.elapsed_ms > limit;
            this.tell.judged({ run, ran: { stdout: '', stderr: '', exit_code: 0, elapsed_ms: limit, peak_kb: 0, ...ran, timed_out } });
        }
        this.tell.judged({ run });
    }

    async trace(job) {
        const checked = await this.tracer.ask({ kind: 'check', source: job.source }, 0, this.tell.note);
        if (checked.log) return { trouble: '', log: checked.log, raw: '', output: '' };
        const traced = await this.tracer.ask({ kind: 'trace', source: job.source, input: job.inputs[0] }, job.limit_ms);
        return { trouble: traced ? '' : 'The program ran for too long to be recorded.', log: '', raw: '', output: '', ...traced };
    }
}
