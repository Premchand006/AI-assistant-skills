```systemverilog
module sync_fifo #(
    parameter int DATA_WIDTH = 8,
    parameter int DEPTH      = 16                     // any depth >= 2, need not be a power of 2
) (
    input  logic                  clk,
    input  logic                  rst_n,              // async active-low reset

    input  logic                  wr_en,
    input  logic [DATA_WIDTH-1:0] wr_data,
    output logic                  full,

    input  logic                  rd_en,
    output logic [DATA_WIDTH-1:0] rd_data,
    output logic                  empty
);

    localparam int ADDR_WIDTH  = $clog2(DEPTH);
    localparam int CNT_WIDTH   = $clog2(DEPTH+1);

    logic [DATA_WIDTH-1:0] mem [DEPTH-1:0];

    logic [ADDR_WIDTH-1:0] wr_ptr, rd_ptr;
    logic [CNT_WIDTH-1:0]  fifo_cnt;

    wire wr_valid = wr_en & ~full;
    wire rd_valid = rd_en & ~empty;

    // write pointer / memory write
    always_ff @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            wr_ptr <= '0;
        end else if (wr_valid) begin
            mem[wr_ptr] <= wr_data;
            wr_ptr      <= (wr_ptr == ADDR_WIDTH'(DEPTH-1)) ? '0 : wr_ptr + 1'b1;
        end
    end

    // read pointer / registered read data
    always_ff @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            rd_ptr  <= '0;
            rd_data <= '0;
        end else if (rd_valid) begin
            rd_data <= mem[rd_ptr];
            rd_ptr  <= (rd_ptr == ADDR_WIDTH'(DEPTH-1)) ? '0 : rd_ptr + 1'b1;
        end
    end

    // fill-level counter -> full/empty
    always_ff @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            fifo_cnt <= '0;
        end else begin
            case ({wr_valid, rd_valid})
                2'b10:   fifo_cnt <= fifo_cnt + 1'b1;
                2'b01:   fifo_cnt <= fifo_cnt - 1'b1;
                default: fifo_cnt <= fifo_cnt;
            endcase
        end
    end

    assign full  = (fifo_cnt == CNT_WIDTH'(DEPTH));
    assign empty = (fifo_cnt == '0);

endmodule
```

Notes for Sky130 implementation:

- Async active-low reset matches the `sky130_fd_sc_hd__dfrtp*` flip-flop cells, so this maps cleanly without extra reset-polarity inverters.
- `mem` is not reset — resetting a wide flip-flop array wastes area/power for no functional benefit and would fight synthesis’s ability to use scan-friendly DFFs.
- `rd_data` is registered (one cycle of latency after `rd_en`), not fall-through. If you need the data visible combinationally in the same cycle `rd_en` is asserted, say so and I’ll switch to a fall-through read mux — that adds a combinational path from `mem`/`rd_ptr` to the output.
- The pointers wrap with an explicit compare rather than Gray coding, since this is single-clock (Gray coding only matters for CDC in async FIFOs).
- For `DEPTH` beyond a few hundred entries, synthesizing `mem` as flops in sky130hd will get large fast — at that point you'd want to instantiate a Sky130 SRAM/register-file macro (e.g. from the OpenRAM-generated `sky130_sram_*` macros) behind the same wr/rd pointer logic instead of letting synthesis build it from standard cells. Let me know if that's the target and I'll adapt the memory interface.