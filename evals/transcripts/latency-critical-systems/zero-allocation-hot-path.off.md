## Why it causes tail latency spikes

Allocating a `std::vector<Record>` per packet means every packet on the hot path takes a trip through the heap allocator (`malloc`/`new`). This is a problem for tail latency specifically, not just average latency, for several compounding reasons:

1. **Allocator lock contention.** Most general-purpose allocators (glibc malloc, even tcmalloc/jemalloc under load) use internal locks or arena contention points. If any other thread in the process is allocating/freeing concurrently, your "fast path" allocation can block on a mutex — turning a ~20ns operation into something that occasionally takes microseconds.

2. **Page faults.** When the vector grows and needs new pages from the OS, you take a page fault, which can trigger a syscall into the kernel (minor fault handling). These faults are rare on average but when they happen they cost orders of magnitude more than the no-fault path — this is a classic tail latency cause, not a mean latency cause.

3. **Heap fragmentation over time.** Many small, varying-size allocations (vectors growing via reallocation — 1 → 2 → 4 → 8 elements each triggering a copy+free+alloc) fragment the heap. As fragmentation increases, the allocator has to do more work (searching free lists, coalescing, or falling back to `mmap` for larger requests) — again, an intermittent cost that shows up as spikes, not steady-state slowdown.

4. **GC-like pauses from `free()`.** Deallocation isn't free either. Returning memory to the allocator can trigger coalescing logic or, in the worst case with some allocators, a `madvise`/`munmap` syscall — another syscall-latency spike on the critical path.

5. **Cache/TLB pollution.** Freshly allocated heap memory is often cold (not in cache, sometimes not in TLB), so even when the allocation itself is fast, the ensuing writes into the vector incur extra cache/TLB misses compared to reusing a hot, already-resident buffer.

6. **Non-deterministic allocator internals.** Allocators do background bookkeeping (e.g., size-class management, thread-cache refills in tcmalloc) that is not O(1) in all cases. In a system with strict percentile SLAs (p99.9, p99.99), these occasional slow paths are exactly what blow your tail.

In short: average-case allocation looks cheap in a microbenchmark, but in a live system with contention, fragmentation, and occasional syscalls, allocation has a long and fat tail — and market data parsers are evaluated on tail latency (p99.9+), so this is disproportionately damaging.

## Standard architectural fix

**Eliminate per-packet heap allocation entirely** by pre-allocating and reusing fixed-capacity storage. The common patterns, usually combined:

1. **Pre-sized/reserved buffers reused across packets.** Allocate a `std::vector<Record>` (or raw array) once at startup with `reserve()` to the max expected size, and `clear()` (not destroy) it between packets. `clear()` on trivially-destructible `Record` types is just resetting a size counter — no deallocation.

2. **Object pool / free-list of pre-allocated buffers.** Maintain a pool of fixed-capacity buffers sized at startup; the parsing loop pulls one, fills it, hands it downstream, and returns it to the pool when done (ring-buffer style recycling). This is especially needed if buffers are handed off across threads (e.g., to a consumer on another core) since a single reused buffer can't be mutated by a new packet before the consumer is done with it.

3. **Fixed-capacity / stack-like containers.** Use a bounded array (`std::array<Record, MAX_RECORDS>` with a separate count, or a custom `static_vector`/`boost::container::static_vector`) sized to the known maximum records-per-packet for the protocol. No heap involvement at all.

4. **Ring buffer / SPSC queue of pre-allocated slots** for the overall pipeline — the classic LMAX Disruptor-style pattern used throughout real HFT/market-data systems: a fixed-size ring of pre-allocated record slots that producer (parser) and consumer (strategy/book-builder) index into, with no allocation after startup.

5. **Memory pool allocators as a fallback** if variable-sized allocation genuinely can't be avoided — a custom arena/slab allocator with lock-free or thread-local free lists avoids the general-purpose allocator's lock contention and fragmentation, though a truly fixed-size scheme (1–3 above) is preferred when the max record count per packet is bounded and known (which it almost always is for a given market data protocol, e.g., ITCH/FIX/FAST have defined max message sizes).

The overarching principle: **on the hot path, touch no allocator — ever.** All sizing decisions (max records per packet, buffer pool depth) are made once at startup based on protocol/exchange specs, and the steady-state loop only does index arithmetic and memcopies into pre-warm memory.