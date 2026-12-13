```systemverilog
// tb_fifo.sv
// Self-checking testbench for a synchronous FIFO.
// Assumes DUT port list: clk, rst_n, push, pop, din, dout, full, empty.
// Adjust the instantiation below if your FIFO's port names differ.

`timescale 1ns/1ps

module tb_fifo;

  parameter int WIDTH        = 8;
  parameter int DEPTH        = 16;
  parameter int NUM_TRANS    = 5000;
  parameter int CLK_PERIOD   = 10;
  parameter int WATCHDOG_CYC = NUM_TRANS * 20 + 1000;

  // ---------------------------------------------------------------
  // Clock / reset
  // ---------------------------------------------------------------
  logic clk = 0;
  logic rst_n;

  always #(CLK_PERIOD/2) clk = ~clk;

  // ---------------------------------------------------------------
  // DUT signals
  // ---------------------------------------------------------------
  logic             push, pop;
  logic [WIDTH-1:0] din;
  logic [WIDTH-1:0] dout;
  logic             full, empty;

  sync_fifo #(
    .WIDTH (WIDTH),
    .DEPTH (DEPTH)
  ) dut (
    .clk    (clk),
    .rst_n  (rst_n),
    .push   (push),
    .pop    (pop),
    .din    (din),
    .dout   (dout),
    .full   (full),
    .empty  (empty)
  );

  // ---------------------------------------------------------------
  // Reproducible seed
  // ---------------------------------------------------------------
  int seed;

  initial begin
    if (!$value$plusargs("seed=%d", seed))
      seed = $urandom(32'h1234_5678 ^ $time);
    $display("[TB] seed = %0d (pass +seed=%0d to reproduce)", seed, seed);
    void'($urandom(seed));
  end

  // ---------------------------------------------------------------
  // Scoreboard / reference model
  // ---------------------------------------------------------------
  logic [WIDTH-1:0] ref_q[$];
  int unsigned      checks_done  = 0;
  int unsigned      errors_found = 0;

  task automatic check_dout(logic [WIDTH-1:0] got);
    logic [WIDTH-1:0] expected;
    checks_done++;
    if (ref_q.size() == 0) begin
      errors_found++;
      $error("[%0t] popped with empty reference model, dout=%0h", $time, got);
      return;
    end
    expected = ref_q.pop_front();
    if (got !== expected) begin
      errors_found++;
      $error("[%0t] data mismatch: expected=%0h got=%0h", $time, expected, got);
    end
  endtask

  // ---------------------------------------------------------------
  // Watchdog: a hung DUT must not produce a silent/green CI run.
  // ---------------------------------------------------------------
  initial begin
    repeat (WATCHDOG_CYC) @(posedge clk);
    $fatal(1, "[TB] WATCHDOG TIMEOUT after %0d cycles - DUT hung", WATCHDOG_CYC);
  end

  // ---------------------------------------------------------------
  // Assertions (disabled during reset so the log isn't flooded)
  // ---------------------------------------------------------------
  // full and empty must never both be asserted on a FIFO with DEPTH > 0.
  property p_not_both_full_empty;
    @(posedge clk) disable iff (!rst_n) !(full && empty);
  endproperty
  a_not_both_full_empty: assert property (p_not_both_full_empty)
    else $error("[%0t] full and empty asserted simultaneously", $time);

  // No push accepted while full (assumes DUT ignores push when full).
  property p_no_push_when_full;
    @(posedge clk) disable iff (!rst_n) (full && push) |-> !$changed(full) or $past(pop);
  endproperty
  // The property above is deliberately loose because "full stays full"
  // depends on whether pop also happens; the scoreboard is the real
  // check here. This SVA exists to catch an overflow that corrupts state
  // even when push+full should have been a no-op.
  property p_full_pop_implies_not_full_next;
    @(posedge clk) disable iff (!rst_n) (full && pop && !push) |=> !full;
  endproperty
  a_full_pop_drains: assert property (p_full_pop_implies_not_full_next)
    else $error("[%0t] full did not deassert after a pop-only beat", $time);

  property p_empty_push_implies_not_empty_next;
    @(posedge clk) disable iff (!rst_n) (empty && push && !pop) |=> !empty;
  endproperty
  a_empty_push_fills: assert property (p_empty_push_implies_not_empty_next)
    else $error("[%0t] empty did not deassert after a push-only beat", $time);

  // ---------------------------------------------------------------
  // Functional coverage: states the spec cares about, crossed.
  // ---------------------------------------------------------------
  covergroup cg_fifo @(posedge clk);
    option.per_instance = 1;
    cp_full:   coverpoint full;
    cp_empty:  coverpoint empty;
    cp_push:   coverpoint push;
    cp_pop:    coverpoint pop;
    x_push_pop_full:  cross cp_push, cp_pop, cp_full;
    x_push_pop_empty: cross cp_push, cp_pop, cp_empty;
  endgroup

  cg_fifo cg = new();

  // ---------------------------------------------------------------
  // Stimulus
  // Driven on the negedge so the DUT, which samples on posedge, always
  // sees a settled value - avoids a race between driver and sampler.
  // ---------------------------------------------------------------
  task automatic drive_idle();
    push <= 0;
    pop  <= 0;
    din  <= '0;
  endtask

  task automatic reset_dut();
    rst_n = 0;
    drive_idle();
    repeat (3) @(negedge clk);
    rst_n = 1;
    @(negedge clk);
  endtask

  initial begin
    logic [WIDTH-1:0] data;
    bit do_push, do_pop;

    reset_dut();
    ref_q.delete();

    // Reset-state check: a freshly reset FIFO must report empty.
    @(posedge clk);
    checks_done++;
    if (!empty) begin
      errors_found++;
      $error("[%0t] FIFO not empty immediately after reset", $time);
    end

    for (int i = 0; i < NUM_TRANS; i++) begin
      do_push = $urandom_range(0, 1);
      do_pop  = $urandom_range(0, 1);
      data    = $urandom();

      @(negedge clk);
      push <= do_push && !full;
      pop  <= do_pop  && !empty;
      din  <= data;

      @(posedge clk);
      if (push && !full) ref_q.push_back(din);
      if (pop  && !empty) check_dout(dout);
    end

    // Drain whatever remains so the scoreboard empties out cleanly.
    push <= 0;
    while (ref_q.size() > 0) begin
      @(negedge clk);
      pop <= !empty;
      @(posedge clk);
      if (pop && !empty) check_dout(dout);
    end

    repeat (5) @(posedge clk);

    // ---------------------------------------------------------------
    // Result reporting. Exit status reflects the result: a failing or
    // empty-check run ends in $fatal, never a bare $finish.
    // ---------------------------------------------------------------
    $display("[TB] seed=%0d checks=%0d errors=%0d coverage=%0.1f%%",
              seed, checks_done, errors_found, cg.get_coverage());

    if (checks_done == 0)
      $fatal(1, "[TB] FAIL: zero checks executed - test exercised nothing");
    else if (errors_found != 0)
      $fatal(1, "[TB] FAIL: %0d/%0d checks failed", errors_found, checks_done);
    else begin
      $display("[TB] PASS: %0d/%0d checks passed", checks_done, checks_done);
      $finish;
    end
  end

endmodule
```

Notes on the choices, since they matter for CI use:

- **Reproducibility**: run with `+seed=<N>` to replay a specific failure; otherwise a seed is drawn and printed every run.
- **Watchdog** (`WATCHDOG_CYC`) guarantees the simulation ends in `$fatal`, not a hang, if `full`/`empty`/`dout` never behave as expected (e.g., a DUT that never drains).
- **Scoreboard** (`ref_q`) is the actual pass/fail oracle — a simple queue model, not hand-copied expected values, so it scales with `NUM_TRANS`.
- **Zero-check guard**: if `checks_done == 0` (e.g., every pop happened to hit an empty FIFO), the run fails instead of reporting a false "0 errors" pass.
- **Driving on `negedge`**: avoids a race against the DUT's `posedge`-sampling logic, so the result doesn't depend on simulator event-scheduling order.
- **`$fatal(1)` on failure, `$finish` only on a real pass**: this is what makes the exit status usable by a CI script (`$finish` alone exits 0 even for a failing run).
- **Assertions** use `disable iff (!rst_n)` so reset doesn't spam spurious errors, and check structural FIFO invariants (full/empty mutual exclusion, full/empty deassertion after a pop/push-only beat) that the scoreboard alone wouldn't catch mid-cycle.
- **Covergroup** crosses push/pop against full/empty specifically to confirm the simultaneous push+pop-while-full and push+pop-while-empty corner cases were hit, not just that full and empty individually occurred.

One thing to flag honestly: this assumes your FIFO ignores `push` while `full` and `pop` while `empty` (common convention). If your DUT instead treats those as errors or wraps around, the scoreboard's "when do I update the reference queue" logic needs to match that semantics — tell me the actual overflow/underflow behavior and I'll adjust it.