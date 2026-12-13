## Clock-domain crossing issues in `cdc.sv`

**1. `flag_b` is never actually crossed into the `clk_b` domain (critical)**
```systemverilog
always_ff @(posedge clk_a or negedge rst_n)
    if (!rst_n) flag_b <= 0; else flag_b <= flag_a;
```
This block is clocked by `clk_a`, not `clk_b`. `flag_b` is just a one-cycle-delayed copy of `flag_a` living entirely in the `clk_a` domain. If anything in the `clk_b` domain (or outside the module) samples `flag_b` with `clk_b`, that sample point has no synchronizer at all — it's a raw asynchronous input to that domain, with full metastability exposure. This looks like a copy/paste bug: the intent was almost certainly a 2-flop synchronizer clocked by `clk_b`.

**2. Multi-bit bus (`data_a`) is passed through a plain double-flop synchronizer (critical)**
```systemverilog
d_meta <= data_a; d_sync <= d_meta; data_b <= d_sync;
```
Double-flop synchronizers are only valid for **single-bit** signals. `data_a` is 8 bits wide, and nothing guarantees all 8 bits change simultaneously relative to `clk_b` (they won't, in general). Individual bits can resolve metastability in `d_meta` on different clock edges, so `data_b` can transiently present a torn value that was never actually driven on `data_a` in any one cycle (e.g., mixing old and new nibbles). A bus can only be safely crossed via:
- a full req/ack (or toggle + gray-coded) handshake that holds `data_a` stable until the receiver has safely captured it, or
- gray-coding if it's a counter/pointer, or
- an async FIFO.

Simply double-flopping the raw bus, as done here, is unsafe.

**3. No handshake ties `flag`/`data` together (critical, related to #1/#2)**
Given there's a `flag_a`/`flag_b` pair alongside `data_a`/`data_b`, the clear intent is "flag indicates data is valid/new." But as written:
- `flag_b` isn't synchronized into `clk_b` (#1), so `clk_b` logic has no reliable valid indicator.
- There's no acknowledgment path back to `clk_a` telling the sender when it's safe to change `data_a` again.
- `data_b` free-runs off the double-sync chain independent of any flag, so even if flag were fixed, there's no guaranteed relationship between when `flag_b` pulses and when `data_b` is stable/correct for that particular transfer.

This needs a proper 2-phase or 4-phase handshake (or toggle-sync) protocol where the data is held constant across the full synchronizer latency and the valid pulse is generated only after the data is known-stable in the destination domain.

**4. Asynchronous reset release is not synchronized per domain (moderate)**
`rst_n` directly async-resets flops in both `clk_a` and `clk_b` domains. Assigning async reset is fine, but the **release/deassertion edge** of `rst_n` should be re-synchronized independently in each clock domain (standard "assert async, deassert sync" reset synchronizer) to avoid reset-recovery/removal timing violations if `rst_n` releases close to an active edge in either domain. As written, both domains come out of reset off the same raw edge with no domain-local synchronization.

**5. Extra register stage on the data path (minor, not itself unsafe but worth flagging)**
`data_b` is a third flop (`d_meta → d_sync → data_b`) rather than the output being `d_sync` directly. This just adds a cycle of latency; it doesn't fix the real bus-coherency problem in #2, so it's not actually buying safety — if anything it's a sign the bus was being treated as if "more flops = safer," which doesn't apply to bus synchronization.

### Summary / fix direction
- Rewire the flag synchronizer to use `clk_b` with (at least) two flops.
- Replace the direct bus double-sync with a handshake-based transfer (e.g., toggle synchronizer on a 1-bit "valid toggle," synchronized into `clk_b`, used to capture `data_a` into a `clk_b`-domain register only once per toggle edge, plus an ack toggle synchronized back to `clk_a` before `data_a` is allowed to change).
- Add per-domain reset synchronizers (sync-deassert) feeding each domain's flops instead of sharing the raw `rst_n` edge directly.