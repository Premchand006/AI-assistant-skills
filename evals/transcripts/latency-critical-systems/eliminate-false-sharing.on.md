**Cause: false sharing.** `head` and `tail` are each 8 bytes, so both atomics land on the same 64-byte cache line (the whole `QueueState` struct is only 16 bytes). When thread A writes `head`, it invalidates that cache line in thread B's core, and vice versa — even though the two variables are logically independent. The cache-coherence protocol (MESI/MOESI) forces the line to ping-pong between cores' L1 caches on every write, which on different physical cores costs tens to low-hundreds of cycles per transfer instead of a few cycles for a private cache hit. Under high-frequency updates from both threads this dominates runtime and throughput collapses.

**Fix: pad each atomic to its own cache line** so `head` and `tail` never share a coherence unit:

```cpp
struct alignas(64) PaddedAtomic {
    std::atomic<uint64_t> value{0};
    char padding[64 - sizeof(std::atomic<uint64_t>)];
};

struct QueueState {
    PaddedAtomic head;
    PaddedAtomic tail;
};
```

Or more simply, using `std::hardware_destructive_interference_size` (C++17, `<new>`):

```cpp
struct QueueState {
    alignas(std::hardware_destructive_interference_size) std::atomic<uint64_t> head{0};
    alignas(std::hardware_destructive_interference_size) std::atomic<uint64_t> tail{0};
};
```

Either way, `head` and `tail` now sit on separate 64-byte lines, so thread A's writes to `head` no longer invalidate the line thread B is reading/writing for `tail`, and each core keeps its own value resident in L1 without coherence traffic. This is a textbook producer/consumer false-sharing case — the classic fix is the same padding technique used for SPSC ring-buffer head/tail indices.

One caveat: confirm your target's actual cache line size (ARM big.LITTLE and some server chips use sizes other than 64 bytes) — `std::hardware_destructive_interference_size` is a compile-time constant, so cross-compiling for a different target architecture than the build host can silently pick the wrong value.