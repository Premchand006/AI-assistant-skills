## SDC: declaring clk_sys and clk_usb unrelated

```tcl
set_clock_groups -asynchronous -group {clk_sys} -group {clk_usb}
```

If the clocks are generated elsewhere and you're referencing them by their source pins instead of names, use `-name` form consistently with however they were created, e.g.:

```tcl
create_clock -name clk_sys -period 10.0 [get_ports clk_sys_pin]
create_clock -name clk_usb -period 20.833 [get_ports clk_usb_pin]

set_clock_groups -asynchronous -group {clk_sys} -group {clk_usb}
```

If you have several unrelated clock domains in the design, it's usually better to declare them all in one statement rather than issuing `set_clock_groups` pairwise, since STA treats each `-group` as mutually exclusive against all other groups listed in that command:

```tcl
set_clock_groups -asynchronous \
    -group {clk_sys} \
    -group {clk_usb} \
    -group {clk_other}
```

This tells STA to not analyze any timing path that starts in one group and ends in the other — it removes those paths from timing reports entirely (no slack is computed, not even a false one), and it also correctly handles setup/hold/recovery/removal checks across the two domains, and skew/jitter don't get (incorrectly) combined across the two clocks either.

## Why not just set_false_path on the synchroniser input

It's tempting to instead write something like:

```tcl
set_false_path -from [get_clocks clk_sys] -to [get_clocks clk_usb]
```

or target the specific synchroniser flop input directly. This "works" in the sense that it silences the setup/hold violation STA would otherwise report on that path. But it's not the right tool here, for a few reasons:

1. **Scope is too narrow / easy to get wrong.** `set_false_path` only disables the specific path(s) matched by your `-from`/`-to`/`-through` arguments. If you only target the first synchroniser flop, you've said nothing about every *other* path that happens to cross between the two clock domains — any other signal, any other reconvergent logic, any new RTL added later that accidentally crosses domains without going through your synchroniser. `set_clock_groups -asynchronous` is a blanket statement about the relationship between the two clocks themselves, so it catches every present and future path between the domains, not just the one you remembered to list.

2. **It doesn't address hold/skew/pulse-width checks correctly.** A false path on a single path removes setup and hold checks for *that* path, but STA may still try to relate the two clocks for other checks (e.g. recovery/removal, or computing worst-case skew if the clocks are structurally related in the clock tree). If the clocks aren't actually phase-related, these calculations are meaningless anyway, but a point exception doesn't tell the tool that — it just suppresses one check. `set_clock_groups -asynchronous` tells the engine the clocks have no defined phase relationship at all, so it stops trying to compute any timing relationship between them, in either direction, for any purpose.

3. **It's a maintenance hazard.** A `set_false_path` constraint tied to a specific instance or pin name breaks silently (or worse, stops applying without an error) if that instance is renamed, retimed, or the synchroniser is restructured — the tool will just start reporting timing again on a new unconstrained path, or quietly drop the exception if the name is stale, and you may not notice either way. Declaring the clock groups as asynchronous is structural and independent of instance names, so it survives refactoring of the synchroniser logic.

4. **It hides intent.** `set_false_path` just says "ignore this path," with no indication *why*. `set_clock_groups -asynchronous` documents the actual design fact — these two clocks have no fixed phase relationship — which is clearer for anyone reading the constraints later and is the correct, intentional way to model true CDC.

The one thing `set_clock_groups -asynchronous` does *not* do is verify that you've actually built a correct synchroniser (e.g., a proper 2-flop synchroniser with no combinational logic between stages, correct reconvergence handling, etc.). That's a separate concern usually caught by CDC-specific verification tools, not STA — STA with the clock groups set correctly simply stops reporting false setup/hold violations on CDC paths so you can see real violations elsewhere.