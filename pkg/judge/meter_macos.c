// What another process takes, which macOS tells but cannot be asked to limit, and how fast this computer is.
#include <libproc.h>
#include <mach/mach_time.h>
#include <stdint.h>
#include <sys/resource.h>
#include <time.h>

// The most memory it has taken so far, in KiB, or 0 if it is gone.
uint64_t rippope_judge_peak_kb(int32_t pid) {
    struct rusage_info_v4 info;
    if (proc_pid_rusage(pid, RUSAGE_INFO_V4, (rusage_info_t *)&info) != 0) return 0;
    uint64_t most = info.ri_lifetime_max_phys_footprint;
    return (most > info.ri_phys_footprint ? most : info.ri_phys_footprint) / 1024;
}

// The processor time it has used so far, in nanoseconds, or 0 if it is gone.
uint64_t rippope_judge_cpu_ns(int32_t pid) {
    struct rusage_info_v4 info;
    if (proc_pid_rusage(pid, RUSAGE_INFO_V4, (rusage_info_t *)&info) != 0) return 0;
    // Counted in ticks, which take 125/3 ns on Apple's own chips.
    mach_timebase_info_data_t tick;
    if (mach_timebase_info(&tick) != KERN_SUCCESS || tick.denom == 0) return 0;
    return (uint64_t)((unsigned __int128)(info.ri_user_time + info.ri_system_time) * tick.numer / tick.denom);
}

// The processor time that a small fixed calculation takes: sorting numbers again and again, as solutions do, with comparisons,
// jumps and small loads. It is not optimized, so that it hardly depends on how this file is compiled.
__attribute__((optnone, noinline)) static uint64_t sorting_ns(void) {
    enum { N = 2048, ROUNDS = 10 };
    uint32_t v[N];
    volatile uint32_t kept = 0;
    uint64_t from = clock_gettime_nsec_np(CLOCK_THREAD_CPUTIME_ID);
    uint32_t x = 2463534242u;
    for (int round = 0; round < ROUNDS; round++) {
        for (int i = 0; i < N; i++) {
            x ^= x << 13;
            x ^= x >> 17;
            x ^= x << 5;
            v[i] = x;
        }
        // Heap sort, which takes the same steps on every computer.
        for (int end = N, start = N / 2; end > 1;) {
            uint32_t moved;
            if (start > 0) {
                moved = v[--start];
            } else {
                moved = v[--end];
                v[end] = v[0];
            }
            int at = start;
            for (int child; (child = 2 * at + 1) < end; at = child) {
                if (child + 1 < end && v[child + 1] > v[child]) child++;
                if (v[child] <= moved) break;
                v[at] = v[child];
            }
            v[at] = moved;
        }
        kept += v[N / 2];
    }
    return clock_gettime_nsec_np(CLOCK_THREAD_CPUTIME_ID) - from;
}

// The best time of that calculation in 0.2 s of work, or in 1 s on a busy computer. A processor that was idle takes 0.15 s to come
// up to its full speed, and measured any shorter it looks up to four times as slow as it is.
uint64_t rippope_judge_reference_ns(void) {
    uint64_t best = UINT64_MAX, worked = 0, from = clock_gettime_nsec_np(CLOCK_UPTIME_RAW);
    while (worked < 200000000 && clock_gettime_nsec_np(CLOCK_UPTIME_RAW) - from < 1000000000) {
        uint64_t took = sorting_ns();
        worked += took;
        if (took < best) best = took;
    }
    return best;
}
