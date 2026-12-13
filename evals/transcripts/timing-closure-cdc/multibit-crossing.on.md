Treat this as the **multi-bit, incrementing counter** case — never put a plain two-flop synchroniser on all 8 bits of a binary counter.

## Why binary won't work

A binary counter can flip several bits on one edge (`0111 → 1000`: 4 bits change). Each bit resolves metastability independently in the synchroniser, so the 25MHz side can sample a mix of old and new bits and get a value that was never actually on the counter (e.g. `1111`). That's a classic bug that passes simulation and shows up only occasionally in hardware.

## Correct structure: Gray-code the counter, then two-flop sync

Because a Gray-coded sequence changes exactly one bit per increment, sampling mid-transition gives you either the old or the new value — never a bogus one. That makes per-bit two-flop synchronisation safe.

```systemverilog
// 100 MHz domain: binary counter + its gray-coded, registered output
logic [7:0] cnt_bin;
logic [7:0] cnt_gray;

always_ff @(posedge clk100 or negedge rst_n)
    if (!rst_n) cnt_bin <= '0;
    else        cnt_bin <= cnt_bin + 1'b1;

always_ff @(posedge clk100 or negedge rst_n)
    if (!rst_n) cnt_gray <= '0;
    else        cnt_gray <= (cnt_bin + 1'b1) ^ ((cnt_bin + 1'b1) >> 1); // gray(next count)

// 25 MHz domain: two-flop sync per bit, then convert back to binary
logic [7:0] gray_meta, gray_sync, cnt_bin25;

always_ff @(posedge clk25 or negedge rst_n)
    if (!rst_n) {gray_sync, gray_meta} <= '0;
    else        {gray_sync, gray_meta} <= {gray_meta, cnt_gray};

// gray-to-binary conversion, combinational, in the 25MHz domain
always_comb begin
    cnt_bin25[7] = gray_sync[7];
    for (int i = 6; i >= 0; i--)
        cnt_bin25[i] = cnt_bin25[i+1] ^ gray_sync[i];
end
```

Points that matter here, from the skill's checklist:

- **Source must be a registered output** — `cnt_gray` is registered in `clk100`, not combinational, so it doesn't glitch into the synchroniser.
- **First stage fans out only to the second** — `gray_meta` feeds only `gray_sync`, nothing else reads it.
- **Gray conversion placement** — convert to Gray *before* crossing, convert back to binary *after* the sync flops, in the destination domain. Don't convert back before synchronising.
- **Reset**: if this counter's reset is shared across both domains, make sure it's asynchronously asserted and synchronously de-asserted independently in each domain, not just one reset tree driving both.

## SDC

Mark the two clocks as asynchronous to each other so STA doesn't apply a false setup/hold check across the boundary (and doesn't silently skip it either — confirm the constraint exists):

```tcl
set_clock_groups -asynchronous -group [get_clocks clk100] -group [get_clocks clk25]
```

If you run `cdc_scan.py`, note it will likely flag the raw `cnt_bin` → `clk25` path (if anything reads it directly) as "none," and may read a correctly-written gray/two-flop pattern as fine as long as the RHS feeding the flops is a bare identifier per bit — logic mixed directly into the synchroniser's input stage would read as unsynchronised even if functionally equivalent.