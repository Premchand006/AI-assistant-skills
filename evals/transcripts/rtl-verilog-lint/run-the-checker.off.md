Before committing to a two-hour Vivado run, run a fast lint pass instead of relying on Vivado's own synthesis to surface problems. Here's the practical path:

**1. Use a dedicated linter, not Vivado itself**
Vivado synthesis is slow and its error messages for things like latches, multi-driven nets, or width mismatches are often buried. Tools built for this are much faster:
- **Verilator** (`verilator --lint-only -Wall -sv rtl/*.sv`) — catches unused signals, width mismatches, combinational loops, blocking/non-blocking misuse, implicit casts. Free, fast (seconds for 20 files), and very thorough.
- **Verible** (`verible-verilog-lint rtl/*.sv`) — style/syntax linting, good for catching syntax errors Vivado would also choke on.
- If you have access to it, **Spyglass** or **Questa lint** are more synthesis-aware but likely overkill for a quick pre-check.

Verilator is the best bang-for-buck if you don't already have one installed.

**2. Specifically hunt for synthesis-killers**
Lint tools catch most of these, but know what you're looking for in the output:
- Unintended latches (missing `else`/`default` in combinational always blocks)
- Multiple drivers on the same signal
- Mixed blocking/non-blocking assignments in the same always block
- Incomplete sensitivity lists (less critical in SV with `always_comb`, but check if you used plain `always`)
- Width mismatches in port connections between modules
- Use of constructs Vivado doesn't synthesize well (e.g., initial blocks with delays expected to affect hardware, dynamic arrays, certain `for`/`generate` misuse)

**3. Try Vivado's elaboration-only step first**
If you do have Vivado available, run just the **elaborate** step (not full synthesis):
```
synth_design -rtl -mode out_of_context -top <top_module>
```
or in Tcl, `read_verilog`/`read_systemverilog` + `set_property` checks + `elaborate` without the full `synth_design` run. Elaboration catches port mismatches, missing modules, and parameter errors in a fraction of the time, before the slow optimization/mapping phases.

**4. Quick sanity checks across the 20 files**
- Confirm every module instantiated is actually defined somewhere in `rtl/` (no missing files in your file list / `.prj`/`.xdc` sources).
- Confirm consistent port widths at every instantiation boundary — a mismatched bus width is one of the most common causes of a late-stage Vivado failure.
- Check for unconnected or `//` commented-out ports that should be tied off.

**Recommended order:** run Verilator lint first (fastest, catches the most), fix anything it flags, then do a Vivado `-rtl -mode out_of_context` elaborate check if you want belt-and-suspenders before launching the full two-hour run.

If you want, paste me the Verilator or elaboration output once you have it and I can help triage the specific errors.