// How much memory another process takes, which macOS tells but cannot be asked to limit.
#include <libproc.h>
#include <stdint.h>
#include <sys/resource.h>

// The most it has taken so far, in KiB, or 0 if it is gone.
uint64_t rippope_judge_peak_kb(int32_t pid) {
    struct rusage_info_v4 info;
    if (proc_pid_rusage(pid, RUSAGE_INFO_V4, (rusage_info_t *)&info) != 0) return 0;
    uint64_t most = info.ri_lifetime_max_phys_footprint;
    return (most > info.ri_phys_footprint ? most : info.ri_phys_footprint) / 1024;
}
