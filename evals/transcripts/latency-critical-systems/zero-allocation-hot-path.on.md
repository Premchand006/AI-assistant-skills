## Why per-packet `std::vector<Record>` allocation causes tail latency

Every `std::vector<Record>` construction on packet arrival triggers a call into the heap allocator (`malloc`/`operator new`). On the hot path, this is non-deterministic for several compounding reasons:

1. **Allocator lock contention**: Most general-purpose allocators (glibc malloc, Windows CRT heap) use internal locks or arena structures. Under sustained packet throughput with multiple threads, concurrent allocation/deallocation calls serialize on these locks, so some fraction of requests stall waiting for the lock — this is a direct source of p99/p999 spikes even though p50 looks fine.

2. **Heap fragmentation and syscall escapes**: As packets of varying sizes cause repeated alloc/free cycles, the heap fragments. Occasionally an allocation can't be satisfied from existing free lists and the allocator calls into the kernel (`brk`/`mmap`/`VirtualAlloc`) to get more memory. That syscall is orders of magnitude slower than a pool allocation and shows up as isolated tail outliers, not in the average.

3. **Cache pollution**: Freshly allocated vector storage is "cold" — it's unlikely to be in L1/L2 cache, so the first writes into `Record` elements eat cache-miss penalties. Freed memory from the *previous* packet is reused unpredictably, destroying any sense of a stable cache working set for the hot loop.

4. **Destructor-time deallocation jitter**: When the vector goes out of scope, `operator delete` runs — another allocator entry with the same lock/syscall risks, now on the teardown path instead of the hot path, but still inside the latency budget if it's blocking a thread the pipeline depends on.

5. **GC-like batching behavior**: Some allocators batch frees or run periodic housekeeping (e.g., coalescing). This creates sporadic "garbage collection"-like pauses that are invisible in a mean/median measurement but produce exactly the kind of rare, large spikes that blow out p99/p999 SLAs in market data systems.

None of this is visible in an average throughput number — it only shows up when you look at the percentile tail, which is why this class of bug is so often missed in casual benchmarking.

## Standard architectural fix

**Eliminate the allocation from the hot path entirely** by pre-allocating a fixed-capacity memory pool or ring buffer of `Record` slots at startup, and reusing them:

- **Object pool / slab allocator**: Allocate a large contiguous arena of `Record` objects (or `Record` arrays sized to max expected packet payload) once at initialization. The parsing loop acquires a slot from the pool, writes parsed fields in place, and releases it back to the pool when consumed — no `new`/`delete` ever executes on the packet-processing thread.

- **Lock-free SPSC/MPSC ring buffer**: Since market data pipelines are typically single-producer (NIC/kernel bypass thread) feeding single-consumer (parser/strategy thread), a ring buffer of pre-sized `Record` slots with atomic head/tail indices avoids both heap allocation and mutex contention. Producer and consumer indices should be padded to separate 64-byte cache lines to prevent false sharing between the two threads.

- **Fixed upper bound sizing**: Since UDP market data packets have a known max size (e.g., ITCH/OUCH/FIX multicast feeds bound message count per packet), size each pool slot to the worst-case number of `Record` entries per packet rather than using a dynamically resizable container. This keeps memory bounded and avoids the `std::vector` growth/reallocation pattern (which is a second, independent source of hidden allocation even when you think you're reusing a vector — `.clear()` doesn't release capacity, but `push_back` past current capacity still reallocates).

- **Batch non-critical work off the loop**: Any logging/metrics capturing allocation counts or packet stats should be deferred to a separate thread or buffer, not interleaved with the parse loop itself.

The net effect: the processing loop runs with zero dynamic allocations, deterministic cache behavior (same memory reused repeatedly, staying warm in cache), and no allocator lock contention — converting an unpredictable tail into a tightly bounded, measurable one.