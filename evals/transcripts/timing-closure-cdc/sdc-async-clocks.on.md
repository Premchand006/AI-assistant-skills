## SDC: declare clk_sys and clk_usb asynchronous

```tcl
create_clock -name clk_sys -period 10.0 [get_ports clk_sys]
create_clock -name clk_usb -period 20.833 [get_ports clk_usb]

set_clock_groups -asynchronous \
    -group [get_clocks clk_sys] \
    -group [get_clocks clk_usb]
```

`set_clock_groups -asynchronous` is the correct mechanism because it tells STA the two clocks have no fixed phase relationship *at all* — every path between the groups is exempted from setup and hold checking, in both directions, including any path the tool later finds that you didn't anticipate (new registers added during ECOs, a stray combinational leak, etc.). It's declared once, at the clock level, and stays correct as the design changes.

## Why `set_false_path` on the synchroniser input is the weaker choice

`set_false_path` works on a per-path basis, and that's exactly the problem:

- **It covers only the path(s) you name.** If you write `set_false_path -from [get_pins sync_reg[0]/meta/D] -to ...` you've exempted that one bit. Add a second bit to the bus later, or a second synchroniser instance, and the new path is unconstrained by default — meaning STA will try to time it against an unrelated clock and report a meaningless setup/hold violation (or, worse, someone "fixes" that bogus violation by adding logic that breaks the CDC structure).
- **It's directional and easy to get half-right.** `set_false_path -from A -to B` doesn't touch `-from B -to A`. Clock-domain boundaries are usually crossed in both directions (two synchronisers, one per direction), so a false_path written for one leg silently leaves the other timed against the wrong relationship unless someone remembers to mirror it.
- **It doesn't express the actual fact.** The true statement is "clk_sys and clk_usb are asynchronous clocks" — a property of the two clocks. `set_false_path` instead expresses "this specific path doesn't matter," which is a symptom of that fact, not the fact itself. Encoding the symptom means every new path sharing the same root cause needs its own exemption, discovered one STA run at a time.
- **It masks same-domain mistakes too.** Because it's path-based and easy to over-apply (e.g. with wildcards to make a report go clean), `set_false_path` can end up silently exempting a legitimately-timed intra-domain path that was only failing because of a real logic bug, not because it crosses domains.

`set_clock_groups -asynchronous` fixes all of this at the source: declare the relationship between the clocks once, and STA correctly refuses to check *any* path between them, present or future, in either direction — which is what "asynchronous" actually means.