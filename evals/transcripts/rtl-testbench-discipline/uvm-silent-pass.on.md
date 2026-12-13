The classic cause is a missing or dropped **objection**, so the test phase ends before any sequence actually runs.

Most likely one of these:

**1. No `raise_objection` in the test/sequence at all.** UVM's `run_phase` ends the instant nothing is holding an objection open — if neither the test nor the sequence ever raises one, `run_phase` completes on the very first delta cycle, `UVM_INFO` prints a clean summary (0 checks, 0 errors), and `$finish` happens before the driver ever pulls an item off the sequencer.

```systemverilog
task my_test::run_phase(uvm_phase phase);
  phase.raise_objection(this);
  my_seq.start(env.agent.sequencer);
  phase.drop_objection(this);   // only after start() returns
endtask
```

If you call `my_seq.start(...)` without the surrounding `raise_objection`/`drop_objection`, the simulator has no reason to wait for it, so the whole sequence can be skipped or killed before it does anything.

**2. Objection raised in the wrong place or dropped too early.** If you raise it in `main_phase` but your sequence runs from `run_phase`, or you drop it immediately after calling `start()` on a sequence that forked and returned without `wait`ing, the objection count hits zero before the forked body executes.

**3. `uvm_test_done`/`phase` objection never reaches the sequencer because the sequence never actually starts** — e.g. `sequencer` handle is null (factory override or config_db `get()` failed silently), so `start()` effectively does nothing executable. Check for a `UVM_WARNING` about `get_config` failing earlier in the log — often buried above the pass summary.

**4. Factory override typo** — test builds a sequence/driver type that was never registered or the override `set_type_override_by_type`/`by_name` string doesn't match, so the driver connected to the sequencer is a stub (or the real driver's `run_phase` never calls `seq_item_port.get_next_item`), meaning even a successfully started sequence has nowhere to deliver items.

Given the skill's checklist — "its exit status is the result" and "it counts what it checked" — your real tell here is the zero-count problem: a clean `UVM_INFO` with no checks run is exactly the false-pass pattern to distrust. Also set `set_report_max_quit_count(1)` in your base test so that if any `UVM_ERROR` does eventually fire from a fixed version, the run actually fails instead of printing a count and exiting 0 anyway.

Fix order: confirm the objection is raised before `start()` and dropped only after it returns (or after a `wait_for_sequence_state`/fork-join), confirm the sequencer handle passed to `start()` is non-null, and grep the log for `UVM_WARNING.*get_config` or `Cannot find` from the factory around build/connect phase.