// `pkg/render/renderer.blood` on the browser's own WebGPU: the same shaders, bindings and passes.
import { ATLAS } from './text.js';

const SCENE_FORMAT = 'rgba16float';
const ROCK_SIZE = 1024;
const MAX_LIGHTS = 32;
const NEAR_SHARE = 4;
const FAR_SHARE = 16;
const KINDS = ['quad', 'tri', 'picture', 'stroke', 'glyph'];
const PICTURE = 2;

export class Renderer {
    static async open(canvas, isCancelled) {
        const adapter = await navigator.gpu?.requestAdapter({ powerPreference: 'high-performance' });
        if (isCancelled?.()) return null;
        if (!adapter) throw new Error('This browser has no WebGPU, which rippope draws with. A current Chrome, Edge or Safari has it.');
        const device = await adapter.requestDevice();
        if (isCancelled?.()) {
            device.destroy();
            return null;
        }
        return new Renderer(canvas, device);
    }

    constructor(canvas, device) {
        this.canvas = canvas;
        this.device = device;
        this.context = canvas.getContext('webgpu');
        // The last pass writes sRGB itself.
        this.format = navigator.gpu.getPreferredCanvasFormat();
        this.context.configure({ device, format: this.format, alphaMode: 'opaque' });
        // Pictures that wait for the app to name them, then those it knows by a number.
        this.waiting = new Map();
        this.art = new Map();
        const both = GPUShaderStage.VERTEX | GPUShaderStage.FRAGMENT;
        const stored = (binding) => ({ binding, visibility: both, buffer: { type: 'read-only-storage' } });
        const sampled = (binding) => ({ binding, visibility: GPUShaderStage.FRAGMENT, texture: {} });
        const sampling = (binding) => ({ binding, visibility: GPUShaderStage.FRAGMENT, sampler: {} });
        this.layout = device.createBindGroupLayout({
            entries: [
                { binding: 0, visibility: both, buffer: {} },
                ...[1, 2, 3, 4, 5, 6, 7].map(stored), sampled(8), sampling(9), sampled(10), sampling(11), sampled(12),
            ],
        });
        this.artLayout = device.createBindGroupLayout({ entries: [sampled(0), sampled(1)] });
        this.tiled = device.createSampler({ addressModeU: 'repeat', addressModeV: 'repeat', magFilter: 'linear', minFilter: 'linear' });
        this.even = device.createSampler({ magFilter: 'linear', minFilter: 'linear' });
        this.letters = device.createTexture({ size: [ATLAS, ATLAS], format: 'r8unorm', usage: GPUTextureUsage.TEXTURE_BINDING | GPUTextureUsage.COPY_DST });
        this.frame = device.createBuffer({ size: 32 + 32 * MAX_LIGHTS, usage: GPUBufferUsage.UNIFORM | GPUBufferUsage.COPY_DST });
        // Quads, tris, strokes, pictures, glyphs, clips and the order, as the shader numbers them.
        this.stores = [80 * 2048, 64 * 8192, 64 * 512, 64 * 1024, 48 * 8192, 32 * 1024, 4 * 32768].map((size) => this.store(size));
    }

    store(size) {
        return this.device.createBuffer({ size, usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_DST });
    }

    setShaders(scene, rock, blur, finish) {
        const { device } = this;
        const module = device.createShaderModule({ code: scene });
        const plain = device.createPipelineLayout({ bindGroupLayouts: [this.layout] });
        const withArt = device.createPipelineLayout({ bindGroupLayouts: [this.layout, this.artLayout] });
        const over = { srcFactor: 'one', dstFactor: 'one-minus-src-alpha', operation: 'add' };
        this.pipelines = KINDS.map((name, kind) => device.createRenderPipeline({
            layout: kind === PICTURE ? withArt : plain,
            vertex: { module, entryPoint: `${name}_vs` },
            fragment: { module, entryPoint: `${name}_fs`, targets: [{ format: SCENE_FORMAT, blend: { color: over, alpha: over } }] },
        }));
        const whole = (code, format) => {
            const only = device.createShaderModule({ code });
            return device.createRenderPipeline({ layout: 'auto', vertex: { module: only, entryPoint: 'vs' }, fragment: { module: only, entryPoint: 'fs', targets: [{ format }] } });
        };
        this.blur = whole(blur, SCENE_FORMAT);
        this.finish = whole(finish, this.format);

        const texture = device.createTexture({ size: [ROCK_SIZE, ROCK_SIZE], format: 'rgba8unorm', usage: GPUTextureUsage.RENDER_ATTACHMENT | GPUTextureUsage.TEXTURE_BINDING });
        const encoder = device.createCommandEncoder();
        this.fill(encoder, whole(rock, 'rgba8unorm'), null, texture.createView());
        device.queue.submit([encoder.finish()]);
        this.rock = texture;
    }

    upload(bitmap) {
        const size = [bitmap.width, bitmap.height];
        const texture = this.device.createTexture({ size, format: 'rgba8unorm-srgb', usage: GPUTextureUsage.TEXTURE_BINDING | GPUTextureUsage.COPY_DST | GPUTextureUsage.RENDER_ATTACHMENT });
        this.device.queue.copyExternalImageToTexture({ source: bitmap }, { texture, premultipliedAlpha: false }, size);
        bitmap.close();
        return texture;
    }

    // Keeps a decoded picture until the app names it.
    addArt(name, bitmap) {
        this.waiting.set(name, this.upload(bitmap));
    }

    nameArt(id, name) {
        const texture = this.waiting.get(name);
        if (texture) this.putArt(id, texture);
        return texture ? 1 : 0;
    }

    putArt(id, texture) {
        this.forgetArt(id);
        this.art.set(id, { texture, into: id, group: this.artGroup(texture, texture) });
    }

    artGroup(texture, into) {
        return this.device.createBindGroup({ layout: this.artLayout, entries: [texture, into].map((t, binding) => ({ binding, resource: t.createView() })) });
    }

    // Has picture `id` turn into `into` as far as `turned` says in `draw`.
    blendArt(id, into) {
        const [from, to] = [this.art.get(id), this.art.get(into)];
        if (from && to) this.art.set(id, { texture: from.texture, into, group: this.artGroup(from.texture, to.texture) });
    }

    forgetArt(id) {
        const gone = this.art.get(id);
        if (!gone) return;
        this.art.delete(id);
        for (const [other, art] of this.art) if (art.into === id) this.blendArt(other, other);
        // Frames that were sent off are drawn all the same.
        gone.texture.destroy();
    }

    // Changed rows of the letters. `rows` starts at row `y`.
    putLetters(rows, y) {
        this.device.queue.writeTexture({ texture: this.letters, origin: [0, y] }, rows, { bytesPerRow: ATLAS }, [ATLAS, rows.length / ATLAS]);
    }

    resize(w, h) {
        if (this.canvas.width === w && this.canvas.height === h && this.sized) return;
        this.canvas.width = w;
        this.canvas.height = h;
        this.sized?.textures.forEach((t) => t.destroy());
        const { device } = this;
        const make = (share) => device.createTexture({
            size: [Math.max(1, Math.floor(w / share)), Math.max(1, Math.floor(h / share))], format: SCENE_FORMAT,
            usage: GPUTextureUsage.RENDER_ATTACHMENT | GPUTextureUsage.TEXTURE_BINDING,
        });
        const textures = [make(1), make(NEAR_SHARE), make(NEAR_SHARE), make(FAR_SHARE), make(FAR_SHARE)];
        const views = textures.map((t) => t.createView());
        const [scene, nearA, nearB, farA, farB] = views;
        const blur = (from, x, y, keepsBright) => {
            const way = device.createBuffer({ size: 16, usage: GPUBufferUsage.UNIFORM | GPUBufferUsage.COPY_DST });
            device.queue.writeBuffer(way, 0, new Float32Array([x, y, keepsBright ? 1 : 0, 0]));
            return device.createBindGroup({
                layout: this.blur.getBindGroupLayout(0),
                entries: [{ binding: 0, resource: from }, { binding: 1, resource: this.even }, { binding: 2, resource: { buffer: way } }],
            });
        };
        const near = textures[1];
        const far = textures[3];
        this.sized = {
            textures, scene, nearB,
            blurs: [
                [blur(scene, 1 / near.width, 0, true), nearA],
                [blur(nearA, 0, 1 / near.height, false), nearB],
                [blur(nearB, 1 / far.width, 0, false), farA],
                [blur(farA, 0, 1 / far.height, false), farB],
            ],
            frosts: [
                [blur(scene, 1.45 / near.width, 0, false), nearA],
                [blur(nearA, 0, 1.45 / near.height, false), nearB],
            ],
            finish: device.createBindGroup({
                layout: this.finish.getBindGroupLayout(0),
                entries: [{ binding: 0, resource: scene }, { binding: 1, resource: nearB }, { binding: 2, resource: farB }, { binding: 3, resource: this.even }],
            }),
        };
        this.group = null;
    }

    // A pass whose one triangle covers all of `view`.
    fill(encoder, pipeline, group, view) {
        const pass = encoder.beginRenderPass({ colorAttachments: [{ view, loadOp: 'clear', storeOp: 'store' }] });
        pass.setPipeline(pipeline);
        if (group) pass.setBindGroup(0, group);
        pass.draw(3);
        pass.end();
    }

    // `data` has the bytes of each store in order, `view` the size in points, the scale and the time, and `turned` how far
    // pictures have turned into the others that `blendArt` gave them.
    draw(data, batches, lights, view, turned) {
        const { device } = this;
        data.forEach((bytes, i) => {
            if (bytes.byteLength > this.stores[i].size) {
                this.stores[i].destroy();
                this.stores[i] = this.store((bytes.byteLength * 1.5 + 255) & ~255);
                this.group = null;
            }
            if (bytes.byteLength) device.queue.writeBuffer(this.stores[i], 0, bytes);
        });
        device.queue.writeBuffer(this.frame, 0, new Float32Array([...view, lights.length / 8, turned, 0, 0, ...lights]));
        this.group ??= device.createBindGroup({
            layout: this.layout,
            entries: [
                { buffer: this.frame }, ...this.stores.map((buffer) => ({ buffer })),
                this.rock.createView(), this.tiled, this.letters.createView(), this.even, this.sized.nearB,
            ].map((resource, binding) => ({ binding, resource })),
        });

        const encoder = device.createCommandEncoder();
        const runBatches = (loadOp, onlyOverlay) => {
            const pass = encoder.beginRenderPass({ colorAttachments: [{ view: this.sized.scene, loadOp, storeOp: 'store' }] });
            pass.setBindGroup(0, this.group);
            let bound = -1;
            for (let i = 0; i < batches.length; i += 4) {
                const [rawKind, first, count, image] = batches.subarray(i, i + 4);
                const isOverlay = (rawKind & 16) !== 0;
                if (isOverlay !== onlyOverlay) continue;
                const kind = rawKind & 15;
                if (kind === PICTURE) {
                    const art = this.art.get(image);
                    if (!art) continue;
                    pass.setBindGroup(1, art.group);
                }
                if (bound !== kind) pass.setPipeline(this.pipelines[kind]);
                bound = kind;
                pass.draw(6, count, 0, first);
            }
            pass.end();
        };
        let hasOverlay = false;
        for (let i = 0; i < batches.length; i += 4) {
            if ((batches[i] & 16) !== 0) { hasOverlay = true; break; }
        }
        runBatches('clear', false);
        if (hasOverlay) {
            for (const [group, to] of this.sized.frosts) this.fill(encoder, this.blur, group, to);
            runBatches('load', true);
        }
        for (const [group, to] of this.sized.blurs) this.fill(encoder, this.blur, group, to);
        this.fill(encoder, this.finish, this.sized.finish, this.context.getCurrentTexture().createView());
        device.queue.submit([encoder.finish()]);
    }
}
