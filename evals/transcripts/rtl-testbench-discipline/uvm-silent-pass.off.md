This is the classic UVM "test ends before anything runs" symptom, and it almost always comes down to one of these:

**1. You never raised an objection (most likely cause)**
If no component calls `phase.raise_objection(this)` in the `run_phase` (or your sequence never calls it before starting), the `run_phase` task completes on the very first delta cycle because UVM sees no outstanding objections and immediately ends the phase. Your sequencer/driver loop may be sitting there waiting for a sequence, but the phase itself is torn down before the sequence ever gets a chance to drive a transaction.

Fix: in whichever component starts the stimulus (usually the test or virtual sequence), do:
```systemverilog
task run_phase(uvm_phase phase);
  phase.raise_objection(this);
  // start sequence here
  seq.start(sqr);
  phase.drop_objection(this);
endtask
```
And make sure you drop it *after* the sequence completes, not before.

**2. You started the sequence in `build_phase`/`connect_phase` instead of `run_phase`**
`seq.start(sqr)` must be called from a task-based phase (`run_phase` or a `task` method), not from `build_phase`/`connect_phase`, which are functions. If you call it from a function phase it either won't compile as written, or (if wrapped incorrectly, e.g. via a `fork` with no `join`/objection) it gets silently dropped when `run_phase` exits instantly.

**3. Objection raised/dropped in the wrong component with no hierarchy connection**
If you raised the objection in a sub-component (e.g., a scoreboard) but the sequence is started in the test, and that sub-component's objection gets dropped (or was never raised) before the sequence finishes, the global run phase still ends early, killing the sequence mid-flight.

**4. `uvm_test_done` / objection draining with a `#0` drain time**
If you call `drop_objection` immediately after `start()` returns but `start()` itself returned instantly (because of #1), this reinforces the same root cause — the sequence's `body()` never actually executed any driver handshake before the phase ended.

**5. Sequence never actually associated with the sequencer**
Even if objections are fine, if `seq.start(sqr)` is passed a `null` or wrong sequencer handle (e.g., `vseqr.sqr` not connected in `connect_phase`), `start()` may return immediately without error (UVM doesn't always fatal on this depending on version/config), giving you a clean-looking but empty run.

**Most common real-world culprit:** #1 — a missing `raise_objection` in `run_phase`. Check every `run_phase` task in your test/sequence hierarchy and confirm exactly one raise/drop pair brackets the actual stimulus, and that the drop happens only after the sequence's `body()` task has finished (not forked-and-forgotten).