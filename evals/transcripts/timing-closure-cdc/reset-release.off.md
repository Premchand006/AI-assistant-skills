The reviewer is right — this is a real and well-known bug class.

**Why it's a bug**

Asynchronous reset means the reset *assertion* is immediate (not waiting for a clock edge), but the *deassertion* (release) is what matters for safety. If you drive one async-reset net into flip-flops in two different clock domains, the release edge of that reset is a single asynchronous event with no guaranteed timing relationship to either clock.

On release, each domain's flip-flops come out of reset at that same instant relative to their own clock edges. If the release happens too close to a clock edge in either domain, you get a **reset-release metastability/recovery-removal violation**: some flops in that domain may sample the release at an indeterminate point, causing some bits of a reset-dependent bus (e.g., an FSM state or counter) to come out of reset one cycle later than others in the *same* domain. That alone is already a problem for single-domain async reset, which is why a single-domain async reset normally needs synchronized release.

With **two clock domains sharing the same raw async reset net**, the problem compounds:
1. Each domain may see the reset release skewed relative to its own clock in an unpredictable way (same single-domain issue, doubled).
2. The two domains can come out of reset on different clock cycles relative to each other, with no defined ordering. Any logic that assumes domain A and domain B exit reset "together" (e.g., a CDC handshake, a shared enable, a synchronizer flop that's supposed to start in a known state before the first data crosses) can see one domain active while the other is still mid-reset, producing a race or corrupted first-transfer.
3. Even wire/routing delay differences to the two domains' flop reset pins make the skew worse and unpredictable across PVT corners.

So the bug isn't "async reset is bad" — it's "one global asynchronous reset signal, fanned out raw into two clock domains, has no guarantee about when or in what order each domain safely sees the deassertion edge."

**The fix**

Use **asynchronous assert, synchronous deassert** — and do it *per clock domain*, with its own 2-flop (or more) reset synchronizer:

1. Generate one raw async reset source (external pin, POR, etc.) as before — async assertion stays async, so you still get immediate, fast reset on all domains.
2. For **each** clock domain, instantiate a local reset synchronizer: two (or more) flip-flops clocked by that domain's own clock, asynchronously set/cleared by the raw reset, chained so the release is re-timed onto that domain's clock edges:

```
always_ff @(posedge clk_a or negedge rst_n_async)
  if (!rst_n_async) {rst_a_sync_meta, rst_a_sync} <= 2'b00;
  else              {rst_a_sync_meta, rst_a_sync} <= {1'b1, rst_a_sync_meta};
```
   and the same with `clk_b` for domain B, producing `rst_b_sync`.
3. Use `rst_a_sync` to reset all flops in domain A, and `rst_b_sync` to reset all flops in domain B. Each domain's flops still assert reset asynchronously the instant the raw reset goes low, but each domain releases reset synchronously to its own clock — removing the recovery/removal violation and making each domain's release deterministic with respect to its own clock.
4. Note the two domains can still release reset on different absolute cycles relative to each other (that's inherent to CDC) — but that's now safe, because each domain's own logic is internally consistent, and any actual data handoff between the domains should already be going through proper CDC synchronizers/handshakes, not relying on simultaneous reset release.

In short: don't share one raw async-reset net across clock domains — give each domain its own reset synchronizer, converting that domain's reset release to be synchronous to its own clock, while keeping assertion asynchronous.