#include <AudioToolbox/AudioToolbox.h>
#include <math.h>
#include <stdatomic.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

#define RIPPOPE_SAMPLE_RATE 48000.0
#define RIPPOPE_NUM_BUFFERS 3
#define RIPPOPE_FRAMES_PER_BUF 512
#define RIPPOPE_MAX_SLOTS 16
#define RIPPOPE_MAX_VOICES 16

typedef struct {
    float *samples;   /* interleaved stereo [L0, R0, L1, R1, ...] */
    uint32_t frames;  /* stereo frame count */
} ClipSlot;

typedef struct {
    _Atomic uint32_t active;
    uint32_t slot;
    double pos;
    float step;
    float gain_l;
    float gain_r;
} Voice;

typedef struct {
    AudioQueueRef queue;
    AudioQueueBufferRef buffers[RIPPOPE_NUM_BUFFERS];
    ClipSlot slots[RIPPOPE_MAX_SLOTS];
    Voice voices[RIPPOPE_MAX_VOICES];
    _Atomic uint32_t initialized;
    _Atomic uint32_t muted;
    _Atomic uint32_t next_voice;
} AudioEngine;

static AudioEngine g_engine;

static inline float soft_limit(float x) {
    if (x > 1.0f) return 1.0f - expf(-(x - 1.0f)) * 0.25f;
    if (x < -1.0f) return -1.0f + expf(-(-x - 1.0f)) * 0.25f;
    return x;
}

static void rippope_aq_callback(void *user_data, AudioQueueRef aq, AudioQueueBufferRef buf) {
    AudioEngine *eng = (AudioEngine *)user_data;
    float *out = (float *)buf->mAudioData;
    const uint32_t frames = RIPPOPE_FRAMES_PER_BUF;

    memset(out, 0, frames * 2 * sizeof(float));

    if (!atomic_load_explicit(&eng->muted, memory_order_relaxed)) {
        for (uint32_t v = 0; v < RIPPOPE_MAX_VOICES; v++) {
            Voice *voice = &eng->voices[v];
            if (atomic_load_explicit(&voice->active, memory_order_acquire) == 0) {
                continue;
            }
            uint32_t slot_idx = voice->slot;
            if (slot_idx >= RIPPOPE_MAX_SLOTS) {
                atomic_store_explicit(&voice->active, 0, memory_order_release);
                continue;
            }
            ClipSlot *clip = &eng->slots[slot_idx];
            if (clip->samples == NULL || clip->frames == 0) {
                atomic_store_explicit(&voice->active, 0, memory_order_release);
                continue;
            }

            double pos = voice->pos;
            const float step = voice->step;
            const float gl = voice->gain_l;
            const float gr = voice->gain_r;
            const uint32_t cframes = clip->frames;
            const float *src = clip->samples;
            int done = 0;

            for (uint32_t f = 0; f < frames; f++) {
                uint32_t i0 = (uint32_t)pos;
                if (i0 >= cframes) {
                    done = 1;
                    break;
                }
                float frac = (float)(pos - (double)i0);
                uint32_t i1 = (i0 + 1 < cframes) ? (i0 + 1) : i0;
                float l0 = src[i0 * 2 + 0];
                float r0 = src[i0 * 2 + 1];
                float l1 = (i0 + 1 < cframes) ? src[i1 * 2 + 0] : 0.0f;
                float r1 = (i0 + 1 < cframes) ? src[i1 * 2 + 1] : 0.0f;
                out[f * 2 + 0] += (l0 + (l1 - l0) * frac) * gl;
                out[f * 2 + 1] += (r0 + (r1 - r0) * frac) * gr;
                pos += (double)step;
            }

            voice->pos = pos;
            if (done) {
                atomic_store_explicit(&voice->active, 0, memory_order_release);
            }
        }

        for (uint32_t i = 0; i < frames * 2; i++) {
            out[i] = soft_limit(out[i]);
        }
    }

    buf->mAudioDataByteSize = frames * 2 * sizeof(float);
    AudioQueueEnqueueBuffer(aq, buf, 0, NULL);
}

uint32_t rippope_audio_init(void) {
    if (atomic_load(&g_engine.initialized)) {
        return 1;
    }

    AudioStreamBasicDescription fmt;
    memset(&fmt, 0, sizeof(fmt));
    fmt.mSampleRate = RIPPOPE_SAMPLE_RATE;
    fmt.mFormatID = kAudioFormatLinearPCM;
    fmt.mFormatFlags = kAudioFormatFlagIsFloat | kAudioFormatFlagIsPacked;
    fmt.mFramesPerPacket = 1;
    fmt.mChannelsPerFrame = 2;
    fmt.mBitsPerChannel = 32;
    fmt.mBytesPerFrame = 8;
    fmt.mBytesPerPacket = 8;

    OSStatus st = AudioQueueNewOutput(
        &fmt,
        rippope_aq_callback,
        &g_engine,
        NULL,
        NULL,
        0,
        &g_engine.queue
    );
    if (st != noErr || g_engine.queue == NULL) {
        return 0;
    }

    const uint32_t byte_size = RIPPOPE_FRAMES_PER_BUF * 2 * sizeof(float);
    for (int i = 0; i < RIPPOPE_NUM_BUFFERS; i++) {
        st = AudioQueueAllocateBuffer(g_engine.queue, byte_size, &g_engine.buffers[i]);
        if (st != noErr) {
            AudioQueueDispose(g_engine.queue, true);
            g_engine.queue = NULL;
            return 0;
        }
        memset(g_engine.buffers[i]->mAudioData, 0, byte_size);
        g_engine.buffers[i]->mAudioDataByteSize = byte_size;
        AudioQueueEnqueueBuffer(g_engine.queue, g_engine.buffers[i], 0, NULL);
    }

    st = AudioQueueStart(g_engine.queue, NULL);
    if (st != noErr) {
        AudioQueueDispose(g_engine.queue, true);
        g_engine.queue = NULL;
        return 0;
    }

    atomic_store(&g_engine.initialized, 1);
    return 1;
}

uint32_t rippope_audio_upload_stereo(uint32_t slot, const float *samples, size_t sample_count) {
    if (slot >= RIPPOPE_MAX_SLOTS || samples == NULL || sample_count < 2 || sample_count > 48000 * 10) {
        return 0;
    }
    uint32_t frames = (uint32_t)(sample_count / 2);
    size_t floats_to_copy = (size_t)frames * 2;
    float *copy = (float *)malloc(floats_to_copy * sizeof(float));
    if (copy == NULL) {
        return 0;
    }
    memcpy(copy, samples, floats_to_copy * sizeof(float));

    for (uint32_t v = 0; v < RIPPOPE_MAX_VOICES; v++) {
        if (g_engine.voices[v].slot == slot) {
            atomic_store_explicit(&g_engine.voices[v].active, 0, memory_order_release);
        }
    }
    float *old = g_engine.slots[slot].samples;
    g_engine.slots[slot].samples = copy;
    g_engine.slots[slot].frames = frames;
    if (old != NULL) {
        free(old);
    }
    return 1;
}

void rippope_audio_play(uint32_t slot, float gain, float pitch, float pan) {
    if (!atomic_load_explicit(&g_engine.initialized, memory_order_relaxed)) {
        return;
    }
    if (atomic_load_explicit(&g_engine.muted, memory_order_relaxed)) {
        return;
    }
    if (slot >= RIPPOPE_MAX_SLOTS || g_engine.slots[slot].samples == NULL) {
        return;
    }

    if (pitch < 0.25f) pitch = 0.25f;
    if (pitch > 3.0f) pitch = 3.0f;
    if (gain < 0.0f) gain = 0.0f;
    if (gain > 1.5f) gain = 1.5f;
    if (pan < -1.0f) pan = -1.0f;
    if (pan > 1.0f) pan = 1.0f;

    float l_w = sqrtf(1.0f - (pan > 0.0f ? pan * 0.5f : 0.0f));
    float r_w = sqrtf(1.0f - (pan < 0.0f ? -pan * 0.5f : 0.0f));

    uint32_t start = atomic_fetch_add_explicit(&g_engine.next_voice, 1, memory_order_relaxed);
    uint32_t chosen = start % RIPPOPE_MAX_VOICES;
    for (uint32_t k = 0; k < RIPPOPE_MAX_VOICES; k++) {
        uint32_t idx = (start + k) % RIPPOPE_MAX_VOICES;
        if (atomic_load_explicit(&g_engine.voices[idx].active, memory_order_relaxed) == 0) {
            chosen = idx;
            break;
        }
    }

    Voice *voice = &g_engine.voices[chosen];
    atomic_store_explicit(&voice->active, 0, memory_order_release);
    voice->slot = slot;
    voice->pos = 0.0;
    voice->step = pitch;
    voice->gain_l = gain * l_w;
    voice->gain_r = gain * r_w;
    atomic_store_explicit(&voice->active, 1, memory_order_release);
}

void rippope_audio_set_muted(uint32_t muted) {
    atomic_store_explicit(&g_engine.muted, muted ? 1u : 0u, memory_order_relaxed);
}

void rippope_audio_shutdown(void) {
    if (!atomic_exchange(&g_engine.initialized, 0)) {
        return;
    }
    if (g_engine.queue != NULL) {
        AudioQueueStop(g_engine.queue, true);
        AudioQueueDispose(g_engine.queue, true);
        g_engine.queue = NULL;
    }
    for (uint32_t s = 0; s < RIPPOPE_MAX_SLOTS; s++) {
        if (g_engine.slots[s].samples != NULL) {
            free(g_engine.slots[s].samples);
            g_engine.slots[s].samples = NULL;
            g_engine.slots[s].frames = 0;
        }
    }
}
