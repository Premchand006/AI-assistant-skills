# Cause: False Sharing

`head` and `tail` are both `std::atomic<uint64_t>` (8 bytes each), sitting back-to-back in the struct. Together they total only 16 bytes, so both land in the **same CPU cache line** (typically 64 bytes).

Even though thread A only writes `head` and thread B only writes `tail` — logically independent, no data race — the CPU's cache coherence protocol (MESI/MESIF) operates at cache-line granularity, not byte/word granularity. Every time thread A updates `head`, it invalidates the entire cache line in thread B's core, forcing B to reload it from a shared cache level or memory on its next access to `tail` — and vice versa. This ping-pongs the cache line between cores' L1 caches continuously, turning what should be two independent, cache-resident atomic increments into a serialized, memory-latency-bound operation. This is **false sharing**, and it can degrade throughput by 10-100x on multi-core systems, especially as core count and cross-socket latency increase.

# Fix: Pad to separate cache lines

Force `head` and `tail` onto different cache lines using alignment:

```cpp
struct QueueState {
    alignas(64) std::atomic<uint64_t> head{0};
    alignas(64) std::atomic<uint64_t> tail{0};
};
```

`alignas(64)` aligns each member to a 64-byte boundary (the common cache line size on x86/ARM) and the compiler will insert padding after each member to prevent the *next* member from sharing that line too. Since `head` is 8 bytes but aligned/padded to 64, `tail` starts on a fresh cache line.

If you want to be explicit/portable (cache line size can differ, e.g. 128 bytes on some Apple M-series or certain server chips), use `std::hardware_destructive_interference_size` (C++17, `<new>`):

```cpp
#include <new>

struct QueueState {
    alignas(std::hardware_destructive_interference_size) std::atomic<uint64_t> head{0};
    alignas(std::hardware_destructive_interference_size) std::atomic<uint64_t> tail{0};
};
```

Note: GCC/Clang have historically had issues with `hardware_destructive_interference_size` triggering ABI-stability warnings (`-Wno-interference-size` or ignore it) because its value can change between compiler versions if the target changes — if that's a concern for your build, just hardcode `alignas(64)` explicitly, which is simpler and sufficient for virtually all current mainstream CPUs.

**Verify the fix** with `sizeof(QueueState)` — it should jump from 16 bytes to 128 bytes (two full cache lines), confirming `head` and `tail` no longer share one.