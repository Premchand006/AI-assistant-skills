For a multi-bit bus like an 8-bit counter, a plain 2-flop synchronizer per bit is **not safe** — even though each bit individually gets synchronized correctly, different bits can resolve metastability on different clock edges, so the 25MHz domain can briefly see a bogus combination of old/new bits (e.g., counter goes 0x7F→0x80 and the reader catches something like 0xFF or 0x00 instead).

**Correct approach — Gray code the counter:**

1. In the 100MHz domain, keep the counter as a normal binary counter, but also maintain (or convert combinationally) a **Gray-coded** version of it: `gray = (bin >> 1) ^ bin`.
2. Pass the Gray-coded value through a standard **2-flop (or 3-flop) synchronizer** in the 25MHz domain.
3. Convert the synchronized Gray value back to binary in the 25MHz domain.

This works because Gray code changes only **one bit per increment**, so even if the synchronizer samples mid-transition, it only ever sees either the old value or the new value for that one bit — never a mix of multiple changing bits — so the result is always a valid, consistent count (off by at most one count, which is the expected/acceptable latency of any CDC synchronizer).

```verilog
// 100MHz domain
reg [7:0] bin_cnt;
wire [7:0] gray_cnt = (bin_cnt >> 1) ^ bin_cnt;

always @(posedge clk100)
    bin_cnt <= bin_cnt + 1'b1;

// 25MHz domain: double-flop synchronizer on the Gray value
reg [7:0] gray_sync1, gray_sync2;
always @(posedge clk25) begin
    gray_sync1 <= gray_cnt;
    gray_sync2 <= gray_sync1;
end

// Convert back to binary in 25MHz domain
reg [7:0] bin_25;
integer i;
always @(*) begin
    bin_25[7] = gray_sync2[7];
    for (i = 6; i >= 0; i = i - 1)
        bin_25[i] = bin_25[i+1] ^ gray_sync2[i];
end
```

**Caveats:**
- This only applies cleanly if the counter is a simple free-running up-counter that increments by 1 each cycle (which "sample counter" suggests). If it can jump by more than 1, or load/reset to arbitrary values, you'd need a different scheme (e.g., a dual-clock FIFO-style approach, or just use a request/ack handshake with the full binary value held stable).
- Use 3 flip-flops instead of 2 in the synchronizer if your timing margin is tight or MTBF requirements are strict.
- Make sure the first flop of the synchronizer is as close as possible to the source (no logic in between) and constrain it in your timing tool as a false path / set appropriate `max_delay` for CDC, not a true false-path (since there is a real functional relationship, just asynchronous).
- If you need the *exact* instantaneous value with no Gray-code round-trip, and the counter changes less frequently than the read side can double-sample, you could instead use a toggle-based handshake, but Gray coding is the standard, simplest solution for continuously running counters like this.