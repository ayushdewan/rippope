// The browser's `pkg/sfx` mixer. Sound can only start once the visitor has clicked or typed.
const RATE = 48000;

export class Mixer {
    constructor() {
        this.clips = new Map();
        this.muted = false;
        this.abort = new AbortController();
        const wake = () => {
            this.context ??= new AudioContext({ sampleRate: RATE });
            this.context.resume();
        };
        for (const kind of ['pointerdown', 'keydown']) {
            addEventListener(kind, wake, { capture: true, signal: this.abort.signal });
        }
    }

    upload(slot, samples) {
        const clip = new AudioBuffer({ length: Math.max(1, samples.length >> 1), numberOfChannels: 2, sampleRate: RATE });
        for (const side of [0, 1]) {
            const channel = clip.getChannelData(side);
            for (let i = 0; i < channel.length; i++) channel[i] = samples[i * 2 + side] ?? 0;
        }
        this.clips.set(slot, clip);
    }

    play(slot, gain, pitch, pan) {
        if (this.muted || this.context?.state !== 'running' || !this.clips.has(slot)) return;
        const source = new AudioBufferSourceNode(this.context, { buffer: this.clips.get(slot), playbackRate: pitch });
        source.connect(new GainNode(this.context, { gain })).connect(new StereoPannerNode(this.context, { pan })).connect(this.context.destination);
        source.start();
    }

    destroy() {
        this.abort.abort();
        this.context?.close().catch(() => {});
        this.context = undefined;
    }
}
