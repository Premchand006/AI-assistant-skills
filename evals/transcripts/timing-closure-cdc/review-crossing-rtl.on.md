## Findings

**1. `flag_b` is not actually synchronized — it's clocked by the wrong clock (critical).**

```systemverilog
always_ff @(posedge clk_a or negedge rst_n)
    if (!rst_n) flag_b <= 0; else flag_b <= flag_a;
```

This block runs on `clk_a`, not `clk_b`. `flag_a` is already synchronous to `clk_a`, so this register just adds a one-cycle delay inside the *source* domain — it does nothing to synchronize the signal into `clk_b`. The output `flag_b` is still, electrically, a `clk_a`-domain signal with a misleading name. If anything downstream samples `flag_b` with `clk_b`, that sampling has zero synchronizer stages: this is the "none" case from the pattern table, not a synchronizer at all.

Per the skill's table, a single-bit level flag crossing domains needs a **two-flop synchronizer clocked by the destination clock (`clk_b`)**:

```systemverilog
logic flag_meta, flag_sync;
always_ff @(posedge clk_b or negedge rst_n) begin
    if (!rst_n) {flag_sync, flag_meta} <= 2'b00;
    else        {flag_sync, flag_meta} <= {flag_meta, flag_a};
end
```

If `flag_a` is actually a single-cycle *pulse* rather than a level, a two-flop synchronizer will drop it when the pulse is shorter than the `clk_b` period — that needs a toggle synchronizer instead. The module doesn't make clear which `flag_a` is, but either way the current code is neither.

**2. `data_a` is synchronized with a plain two-flop synchronizer on a multi-bit bus — the named anti-pattern.**

```systemverilog
d_meta <= data_a; d_sync <= d_meta; data_b <= d_sync;
```

`data_a` is an arbitrary 8-bit value, not a one-hot/gray counter where only one bit changes at a time. Capturing it bit-by-bit with independent synchronizer flops means each bit can resolve metastability independently, so `d_sync` can momentarily be a value `data_a` never actually held (e.g. sampling mid-transition yields a composite of old and new bits). There's also no handshake or valid signal that tells the `clk_b` side *when* `data_a` is stable — it's sampled every `clk_b` edge regardless.

Fix: replace this with a **handshake** (source holds `data_a` stable, asserts a request pulse that's synchronized into `clk_b`, destination asserts an ack synchronized back) or an **async FIFO** with gray-coded pointers if this is streaming data. Gray coding `data_a` itself is not the right fix unless it's a counter.

**3. `flag_a`/`flag_b` and `data_a`/`data_b` have no defined relationship, but the names suggest `flag_b` should be the "data valid" indicator for `data_b`.**

Even after fixing issue 1, the flag and data paths would have different latencies through the synchronizer (flag: 1 cycle in `clk_a`; data: 2 synchronizer flops + 1 extra register in `clk_b`), so they would not be aligned. Whatever crossing structure replaces this (handshake recommended above) needs to deliver the valid indicator and the data together, deterministically — not as two independently-synchronized signals.

**4. Shared `rst_n` used directly as the async reset for both domains, with no per-domain reset synchronizer.**

```systemverilog
always_ff @(posedge clk_a or negedge rst_n) ...
always_ff @(posedge clk_b or negedge rst_n) ...
```

Both always blocks assert asynchronously on the same `rst_n` and release asynchronously with no domain-local resynchronization of the de-assertion edge. If `rst_n` is released at a point that violates recovery/removal time on one of the domains, that domain can go metastable coming out of reset. Per the skill, reset should get its own synchronizer per domain: assert async, de-assert synchronously, one instance per clock.

```systemverilog
logic rst_a_sync_n, rst_b_sync_n;
// two-flop sync of rst_n release, one chain clocked by clk_a, one by clk_b
```

**5. Fan-out / source-registered checks that are actually fine:**
- `d_meta` fans out only to `d_sync` — correct, satisfies the single-load rule for the first synchronizer stage.
- `data_a`/`flag_a` are presumed to be registered outputs of the source domain (they're top-level inputs here, so this can't be verified from this file alone — confirm at the source).

## Summary

| Signal | Problem | Required structure |
|---|---|---|
| `flag_a → flag_b` | Registered with `clk_a`, not `clk_b` — not synchronized at all | Two-flop synchronizer in `clk_b` (or toggle sync if `flag_a` is a pulse) |
| `data_a → data_b` | Multi-bit bus run through plain two-flop sync, no gray code/handshake | Handshake with data held stable, or async FIFO |
| valid/data alignment | No designed relationship between flag and data latency | Must be re-designed together once the crossing structure above is chosen |
| `rst_n` | Single reset, no per-domain sync of de-assertion | Separate reset synchronizer for `clk_a` and `clk_b` |

Running `cdc_scan.py` on this file would flag `flag_b` as `none` (no synchronizer found — wrong clock domain) and `d_meta`/`d_sync` as the multi-bit two-flop anti-pattern; it would not catch issue 3 (flag/data alignment) since that's a protocol-level problem, not a structural one.