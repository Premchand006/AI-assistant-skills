The reviewer is right.

**Why it's a bug:** Async assert is fine — reset can hit both domains simultaneously, that's safe. The problem is async *de-assertion*. When the reset net releases, it releases at one instant in silicon, but each domain's flops sample that release relative to their own clock edge. One domain's flops may come out of reset a cycle before the other's. If any logic depends on both domains being out of reset together (e.g., a two-flop synchroniser, a handshake, or just the relative state of counters/FSMs in each domain), you get a race: one domain starts toggling/driving signals while the other domain's logic is still sitting in reset, or is reset one or more cycles later. This is exactly the kind of thing that passes RTL simulation (reset de-assertion is usually modeled as a clean simultaneous event) and passes STA (reset recovery/removal timing may even check out), but shows up as an intermittent hardware failure, because the actual silicon race depends on which clock edge happens to be closest to the real reset release — which varies with temperature, voltage, and clock phase at power-up.

A single shared async reset also means there's exactly one de-assertion edge, but two flops sampling it off two unrelated clocks — this is itself an unsynchronized crossing with no two-flop synchroniser, which is the thing this pattern library flags.

**The fix:** Assert async, de-assert synchronously, *per clock domain*:

```systemverilog
// one of these per clock domain, both driven from the same async reset source
logic rst_n_sync_meta, rst_n_sync;
always_ff @(posedge clk or negedge rst_n_async) begin
    if (!rst_n_async) {rst_n_sync, rst_n_sync_meta} <= 2'b00;
    else              {rst_n_sync, rst_n_sync_meta} <= {rst_n_sync_meta, 1'b1};
end
```

Use `rst_n_sync` as the reset for all flops in that clock domain. Repeat with a second synchroniser fed by the same async source for the other domain, using its own clock. Each domain now de-asserts reset on its own clock edge, cleanly, with no metastability and no cross-domain race at release.

This doesn't eliminate the need for proper CDC structures between the two domains afterward — it just removes reset release as an extra, undocumented crossing. Any actual data or control signals crossing between the domains still need the two-flop/toggle/handshake/FIFO treatment on their own merits.