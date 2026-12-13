Here's a synchronous FIFO for a Sky130 ASIC target, parameterized for data width and arbitrary depth (not restricted to powers of two), using an occupancy counter rather than extra-bit gray/binary pointers since a single clock domain needs no CDC-safe pointer scheme.

```systemverilog
`default_nettype none

module sync_fifo #(
    parameter int DATA_WIDTH = 8,
    parameter int DEPTH      = 16
) (
    input  wire                   clk,
    input  wire                   rst_n,      // async active-low

    input  wire                   wr_en,
    input  wire [DATA_WIDTH-1:0]  wr_data,
    output logic                  full,

    input  wire                   rd_en,
    output logic [DATA_WIDTH-1:0] rd_data,
    output logic                  empty
);

    localparam int ADDR_W = $clog2(DEPTH);
    localparam int CNT_W  = $clog2(DEPTH + 1);

    generate
        if (DEPTH < 2) begin : g_depth_check
            $error("sync_fifo: DEPTH must be >= 2");
        end
    endgenerate

    logic [ADDR_W-1:0] wr_addr, rd_addr;
    logic [CNT_W-1:0]  count;

    logic [DATA_WIDTH-1:0] mem [0:DEPTH-1];

    wire wr_fire = wr_en && !full;
    wire rd_fire = rd_en && !empty;

    always_ff @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            wr_addr <= '0;
        end else if (wr_fire) begin
            mem[wr_addr] <= wr_data;
            wr_addr      <= (wr_addr == ADDR_W'(DEPTH - 1)) ? '0 : wr_addr + ADDR_W'(1);
        end
    end

    always_ff @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            rd_addr <= '0;
            rd_data <= '0;
        end else if (rd_fire) begin
            rd_data <= mem[rd_addr];
            rd_addr <= (rd_addr == ADDR_W'(DEPTH - 1)) ? '0 : rd_addr + ADDR_W'(1);
        end
    end

    always_ff @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            count <= '0;
        end else begin
            case ({wr_fire, rd_fire})
                2'b10:   count <= count + CNT_W'(1);
                2'b01:   count <= count - CNT_W'(1);
                default: count <= count;  // 00 or simultaneous 11: no net change
            endcase
        end
    end

    assign full  = (count == CNT_W'(DEPTH));
    assign empty = (count == '0);

endmodule

`default_nettype wire
```

Design notes:

- **Counter-based, not pointer-XOR-based.** `count` tracks occupancy directly, so `DEPTH` doesn't need to be a power of two; address wraparound is an explicit compare-and-reset rather than relying on truncation, which would only work for power-of-two depths.
- **Reset:** async active-low, asserted on every state element (`wr_addr`, `rd_addr`, `rd_data`, `count`) with a consistent edge-qualified sensitivity list. If your Sky130 standard-cell view only offers active-high reset DFFs, synthesis inserts an inverter on `rst_n` — functionally transparent, just worth knowing if you're checking the netlist against expectations.
- **One driver per signal:** `mem` is written only in the write-address process, `rd_data`/`rd_addr` only in the read process, `count` only in its own process — no shared always blocks.
- **Overflow/underflow policy:** `wr_fire`/`rd_fire` gate on `full`/`empty`, so a write while full is silently dropped and a read while empty leaves `rd_data` unchanged, rather than corrupting state. If you want an error/overflow flag instead of silent drop, that's an easy addition but wasn't asked for, so I left it out.
- **Read latency:** `rd_data` is registered (one-cycle latency after `rd_en`), not first-word-fall-through. Flag that now if you need FWFT — it changes the read-side logic.
- **Sky130 mapping:** at `DATA_WIDTH=8, DEPTH=16` this is 128 flip-flops plus a small comparator/counter — Yosys/OpenLane will map `mem` as discrete DFFs, which is the normal and expected outcome for small FIFOs in the open Sky130 flow. If you scale `DEPTH` into the hundreds or more, you'd normally swap `mem` for an instantiated dual-port SRAM macro (e.g., an OpenRAM-generated Sky130 macro) and keep this control logic around it — worth revisiting if you tell me the target depth.

Since this is a text-only session, I could not run `check_synthesizable.py` or `lint_rtl.sh` (Verilator/Verible/Yosys) against this file — the above is from manual application of the skill's rules, not a tool-verified pass. Please run both scripts against this file before trusting it further.