## What's wrong

Both `always` blocks use blocking assignments (`=`) inside `always @(posedge clk)`. That's the core bug this skill flags: **non-blocking in clocked blocks, blocking in combinational blocks.**

With blocking assignments, simulation executes the two `always` blocks in some simulator-defined order each clock edge. If `stage1 = din` happens to execute before `dout = stage1` in the same simulation delta, `dout` ends up getting the *new* value of `stage1` on the same edge — collapsing the two-stage pipeline into a single-cycle delay in simulation.

A synthesis tool doesn't replicate simulator scheduling order — it sees two flip-flops with a dependency (`stage1` feeds `dout`) and builds exactly the two-stage shift register the code visually describes: `din -> stage1 -> dout`, one cycle of latency each. So the netlist has two cycles of latency where the simulation (depending on block ordering) may show only one. That's the simulation/synthesis mismatch.

This is also a multiple-always-block risk pattern in general (two drivers), though here each reg is only written by one block — the real problem is purely the blocking-vs-non-blocking race.

## Corrected code

```systemverilog
`default_nettype none

module pipe (
    input  wire       clk,
    input  wire [7:0] din,
    output reg  [7:0] dout
);
    reg [7:0] stage1;

    always_ff @(posedge clk) stage1 <= din;
    always_ff @(posedge clk) dout   <= stage1;

endmodule

`default_nettype wire
```

Using `<=` makes both assignments schedule their RHS reads at the start of the clock edge and update outputs at the end of the time step, regardless of block evaluation order — so simulation always matches the two-cycle pipeline that synthesis produces. I also switched to `always_ff` so a tool will flag it if this ever stops looking like a clean clocked block, and tightened the ports to `wire`/explicit directions for clarity, though that part isn't the bug.

## What I didn't check

This is a text-only review — I did not run `check_synthesizable.py`, Verilator, Verible, or a Yosys elaboration. Given the lack of reset, I'd also flag that `stage1` and `dout` power up to unknown (`X`) values on an FPGA/ASIC and stay that way until two valid clock edges have passed; if that matters for your design, it needs an async or sync reset added.