```systemverilog
// tb_fifo.sv
// Self-checking, deterministic testbench for a synchronous FIFO.
//
// Assumed DUT interface (edit the instantiation below if yours differs):
//   module fifo #(parameter DATA_WIDTH = 8, parameter DEPTH = 16) (
//     input  logic                  clk,
//     input  logic                  rst_n,   // active-low, synchronous
//     input  logic                  push,
//     input  logic                  pop,
//     input  logic [DATA_WIDTH-1:0] din,
//     output logic [DATA_WIDTH-1:0] dout,
//     output logic                  full,
//     output logic                  empty
//   );
//
// Assumed read semantics: "first-word-fall-through" - dout always shows the
// current head of the FIFO whenever !empty; pop just advances the read
// pointer on the next clock edge. If your DUT instead registers dout one
// cycle after pop, adjust the "dout matches reference model head" check in
// the `step` task.

`timescale 1ns/1ps

module tb_fifo;

  // ------------------------------------------------------------------
  // Parameters
  // ------------------------------------------------------------------
  localparam int  DATA_WIDTH      = 8;
  localparam int  DEPTH           = 16;
  localparam time CLK_PERIOD      = 10ns;
  localparam int  RANDOM_CYCLES   = 5000;
  localparam int  WATCHDOG_CYCLES = 200000;

  // ------------------------------------------------------------------
  // DUT signals
  // ------------------------------------------------------------------
  logic                  clk;
  logic                  rst_n;
  logic                  push;
  logic                  pop;
  logic [DATA_WIDTH-1:0] din;
  logic [DATA_WIDTH-1:0] dout;
  logic                  full;
  logic                  empty;

  int unsigned error_count = 0;
  int unsigned check_count = 0;

  // Golden model mirroring the FIFO's contents
  logic [DATA_WIDTH-1:0] ref_q[$];

  // ------------------------------------------------------------------
  // DUT instantiation
  // ------------------------------------------------------------------
  fifo #(
    .DATA_WIDTH (DATA_WIDTH),
    .DEPTH      (DEPTH)
  ) dut (
    .clk   (clk),
    .rst_n (rst_n),
    .push  (push),
    .pop   (pop),
    .din   (din),
    .dout  (dout),
    .full  (full),
    .empty (empty)
  );

  // ------------------------------------------------------------------
  // Clock
  // ------------------------------------------------------------------
  initial clk = 1'b0;
  always #(CLK_PERIOD/2) clk = ~clk;

  // ------------------------------------------------------------------
  // Watchdog - guarantees the run terminates even if the test hangs
  // ------------------------------------------------------------------
  initial begin
    repeat (WATCHDOG_CYCLES) @(posedge clk);
    $display("[%0t] FATAL: watchdog timeout, simulation did not finish", $time);
    $fatal(1, "TB_WATCHDOG_TIMEOUT");
  end

  // ------------------------------------------------------------------
  // Deterministic but overridable seed, for reproducible CI runs
  // (override with +seed=<n> on the simulator command line)
  // ------------------------------------------------------------------
  int seed;
  initial begin
    if (!$value$plusargs("seed=%d", seed)) seed = 32'hC0FFEE;
    void'($urandom(seed));
    $display("[%0t] INFO: random seed = %0d", $time, seed);
  end

  // ------------------------------------------------------------------
  // Helper tasks
  // ------------------------------------------------------------------
  task automatic check(string name, bit cond);
    check_count++;
    if (!cond) begin
      error_count++;
      $display("[%0t] CHECK FAILED: %s", $time, name);
    end
  endtask

  task automatic reset_dut();
    rst_n = 1'b0;
    push  = 1'b0;
    pop   = 1'b0;
    din   = '0;
    ref_q.delete();
    repeat (3) @(posedge clk);
    @(negedge clk);
    rst_n = 1'b1;
    @(posedge clk);
    #1;
    check("empty asserted after reset",     empty === 1'b1);
    check("full not asserted after reset",  full  === 1'b0);
  endtask

  // Drives push/pop/din for exactly one clock cycle and checks the
  // resulting flags/dout against the reference model.
  task automatic step(bit do_push, bit do_pop, logic [DATA_WIDTH-1:0] data);
    bit pre_full, pre_empty;

    @(negedge clk);
    pre_full  = full;
    pre_empty = empty;
    push = do_push;
    pop  = do_pop;
    din  = data;

    @(posedge clk);
    #1; // allow combinational outputs to settle

    if (do_push && !pre_full)  ref_q.push_back(data);
    if (do_pop  && !pre_empty) void'(ref_q.pop_front());

    check("full matches reference model",  full  === (ref_q.size() == DEPTH));
    check("empty matches reference model", empty === (ref_q.size() == 0));
    check("full and empty not both set",   !(full && empty));
    if (!empty) begin
      check("dout matches reference model head", dout === ref_q[0]);
    end

    push = 1'b0;
    pop  = 1'b0;
  endtask

  task automatic do_push(logic [DATA_WIDTH-1:0] data); step(1'b1, 1'b0, data); endtask
  task automatic do_pop();                             step(1'b0, 1'b1, '0);   endtask

  // ------------------------------------------------------------------
  // Directed tests
  // ------------------------------------------------------------------
  task automatic test_reset();
    $display("[%0t] TEST: reset", $time);
    reset_dut();
  endtask

  task automatic test_fill_and_overflow();
    $display("[%0t] TEST: fill to full + overflow protection", $time);
    reset_dut();
    for (int i = 0; i < DEPTH; i++) do_push(i[DATA_WIDTH-1:0]);
    check("full asserted after filling DEPTH entries", full === 1'b1);
    do_push(8'hFF); // push while full must be ignored
    check("size unchanged after push-while-full", ref_q.size() == DEPTH);
    check("still full after push-while-full",     full === 1'b1);
  endtask

  task automatic test_drain_and_underflow();
    $display("[%0t] TEST: drain to empty + underflow protection", $time);
    for (int i = 0; i < DEPTH; i++) do_pop();
    check("empty asserted after draining DEPTH entries", empty === 1'b1);
    do_pop(); // pop while empty must be ignored
    check("size unchanged after pop-while-empty", ref_q.size() == 0);
    check("still empty after pop-while-empty",    empty === 1'b1);
  endtask

  task automatic test_simultaneous_push_pop();
    $display("[%0t] TEST: simultaneous push and pop", $time);
    reset_dut();
    do_push(8'hA5);
    for (int i = 0; i < 20; i++) step(1'b1, 1'b1, i[DATA_WIDTH-1:0]);
    while (ref_q.size() > 0) do_pop();
    check("empty after draining simultaneous test", empty === 1'b1);
  endtask

  task automatic test_random();
    bit do_p, do_o;
    logic [DATA_WIDTH-1:0] data;
    $display("[%0t] TEST: randomized push/pop stress (%0d cycles)", $time, RANDOM_CYCLES);
    reset_dut();
    for (int i = 0; i < RANDOM_CYCLES; i++) begin
      do_p = $urandom_range(0, 1);
      do_o = $urandom_range(0, 1);
      data = $urandom();
      step(do_p, do_o, data);
    end
    while (ref_q.size() > 0) do_pop();
    check("empty after random drain", empty === 1'b1);
  endtask

  // ------------------------------------------------------------------
  // Continuous protocol assertion: full and empty are mutually exclusive
  // ------------------------------------------------------------------
  property p_not_full_and_empty;
    @(posedge clk) disable iff (!rst_n) !(full && empty);
  endproperty
  assert property (p_not_full_and_empty)
    else begin
      $display("[%0t] ASSERTION FAILED: full and empty both asserted", $time);
      error_count++;
    end

  // ------------------------------------------------------------------
  // Main sequence
  // ------------------------------------------------------------------
  initial begin
    push = 1'b0;
    pop  = 1'b0;
    din  = '0;

    test_reset();
    test_fill_and_overflow();
    test_drain_and_underflow();
    test_simultaneous_push_pop();
    test_random();

    $display("----------------------------------------------------------");
    $display("Checks run: %0d, failures: %0d", check_count, error_count);
    if (error_count == 0) begin
      $display("TEST PASSED");
      $finish;
    end else begin
      $display("TEST FAILED");
      $fatal(1, "FIFO testbench failed with %0d check failures", error_count);
    end
  end

endmodule
```

Notes on CI integration:

- **Pass/fail signal**: on failure the testbench calls `$fatal`, which most simulators (Questa, VCS, Xcelium) turn into a non-zero process exit code — use that as the CI gate rather than grepping logs. The watchdog guarantees termination if the DUT deadlocks instead of hanging the CI job.
- **Reproducibility**: the seed is fixed by default (`32'hC0FFEE`) so CI runs are deterministic; override with `+seed=<n>` to reproduce a flake or widen coverage across runs.
- **Example invocations**:
  - Questa/ModelSim: `vlog fifo.sv tb_fifo.sv && vsim -c tb_fifo -do "run -all; quit" ; echo $?`
  - VCS: `vcs -sverilog fifo.sv tb_fifo.sv -o sim && ./sim ; echo $?`
  - Verilator (needs a small C++ main calling `$finish`/`$fatal` or use `--timing --binary`): `verilator --binary --timing -sv fifo.sv tb_fifo.sv --top-module tb_fifo && ./obj_dir/Vtb_fifo`
- **Adjust to your DUT**: rename the instance port connections if your signal/parameter names differ, and fix the `dout`-timing assumption noted in the header comment if your FIFO isn't first-word-fall-through. `RANDOM_CYCLES` can be lowered for faster CI turnaround or raised for more coverage.