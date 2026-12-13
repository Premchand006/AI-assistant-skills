No — lowering frequency does nothing for hold violations. Hold is a frequency-independent (same-edge) check, so it stays broken at any clock speed; you'd only be masking a separate problem if slowing the clock happened to make a *setup* violation disappear, but your symptom here is hold.

**What hold violations after CTS actually mean**

Before CTS, clock insertion delay is modeled as ideal/zero, so hold is usually easy. After CTS, real buffers/inverters are inserted in the clock tree, and skew between the launch flop's clock arrival and the capture flop's clock arrival changes. If the capture clock now arrives *later* than the launch clock by more than the data path delay + flop hold requirement, data gets re-captured on the next edge too early — that's your 80ps hold violation. It's a skew problem, not a speed problem.

**What actually fixes it**

1. **Insert delay (buffer/delay cells) in the data path** — the standard fix. The P&R/STA tool (ECO stage) inserts small delay buffers on the failing path between launch flop output and capture flop input, adding just enough delay to clear the hold margin without breaking setup on that path. This is almost always done automatically via hold-fixing ECO in your P&R tool.

2. **Re-run/adjust CTS with useful skew (clock skew scheduling)** — if many paths fail similarly, let the CTS engine intentionally bias skew so capture clock arrives earlier relative to launch for the failing group, reducing the hold violation.

3. **Resize/buffer the clock tree branches** feeding the offending capture flops, rather than touching data path, if skew is the dominant cause and fixing it there avoids adding area/power in the data path.

4. **Re-optimize placement locally** if launch/capture flops ended up physically far apart post-CTS, increasing wire delay asymmetry — nudging placement can reduce the skew contribution.

5. **Check your hold margin/derating setup** — make sure you're using proper OCV/derate, correct corner (hold is checked at best-case/fast corner, low voltage... actually check your sign-off corner convention), and that useful-skew clock latency numbers from CTS were properly back-annotated into STA. Sometimes "fails by 80ps" is itself an artifact of wrong corner/derate settings rather than a real silicon issue — worth confirming the numbers are using the correct hold-check corner (fast process, max voltage, min temp, or whatever your sign-off defines) before chasing ECOs.

**Practical flow:** run hold-fixing ECO in your P&R tool (Innovus `optDesign -holdFix`, ICC2 equivalent, etc.) after CTS, before the final setup-optimization pass — most tools' CTS flow has a built-in post-CTS hold-fix step for exactly this. 80ps is a small, very typical post-CTS hold violation and is routinely cleared by automatic buffer insertion; it's not something that should force a frequency change.