Run the two-stage lint pass the skill defines, before touching Vivado:

```bash
python3 scripts/check_synthesizable.py rtl/ --exclude "*_tb.sv"
./scripts/lint_rtl.sh --top my_design rtl/
```

- The first command is a fast, dependency-free text scan across all ~20 files. It strips comments/strings and flags the mechanical issues that most often blow up a synthesis run: blocking assignments inside `always_ff`, combinational branches that infer latches, async sensitivity lists missing an edge on one term, multiple procedural drivers on the same signal, unsized literals, and simulation-only constructs (`initial`, delays, `real`, `fork`/`join`) that Vivado will choke on or silently drop. It exits non-zero on any `error`-severity finding, so you can tell immediately if something is worth stopping for.
- The second command runs the fuller pass — Verilator, Verible, and a Yosys elaboration — on top of that, *if those tools are installed*. That catches things the text-based checker can't, like real elaboration errors, width mismatches it misread due to macros/`generate` blocks, and broader lint rules.

Exclude your testbench file(s) (`*_tb.sv` or whatever yours are named) so you're not flagging simulation-only constructs that are expected there.

What to do with the output:
- Any `error` finding — fix before running Vivado; these are constructs that either get rejected or synthesize into something different from what the code implies.
- `warn` findings — worth a skim, but use judgment; not all of them are show-stoppers for a first pass.
- `info` — area/timing notes, safe to defer unless you're already chasing a slow path.

One honest caveat to carry forward: `check_synthesizable.py` works on text after comments/strings are stripped — it doesn't expand macros, resolve `` `include `` files, or understand `generate` blocks, so it can miss defects hidden inside those, or misread unusual formatting. A clean result from it (and even from Verilator+Verible+Yosys if those are the only ones installed) is not the same as a clean Vivado synthesis — it's a fast first filter, not a guarantee. If it comes back clean, that's a good signal to proceed with the two-hour run, but report it to whoever relies on this as "lint clean," not "synthesis clean."

Also worth checking manually (no tool catches these): does reset actually reach every flop that needs it and is the style consistent per clock domain, are FSM encodings/transitions exhaustive with a defined illegal-state recovery, and do any handshake signals (`ready`/`valid`) form a combinational loop. If any of your 20 files are CDC-crossing, that's explicitly out of scope here — a separate pass (`timing-closure-cdc`) would be needed before trusting timing closure in Vivado.