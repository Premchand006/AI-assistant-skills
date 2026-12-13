The immediate failure is almost certainly the floorplan sizing conflict: you've set **both** `DIE_AREA` and `FP_CORE_UTIL` without specifying `FP_SIZING`.

In OpenLane, `FP_SIZING` controls how the floorplan step decides the die size:
- `FP_SIZING: "relative"` (the default) — sizes the die from `FP_CORE_UTIL` and ignores `DIE_AREA` entirely.
- `FP_SIZING: "absolute"` — uses `DIE_AREA` directly and ignores `FP_CORE_UTIL`.

Because you've given explicit values for *both* `DIE_AREA` and `FP_CORE_UTIL` but never set `FP_SIZING`, the flow's config validator flags this as a contradictory/ambiguous configuration and bails out during the initial config-check step — before synthesis or floorplanning actually runs, which matches "fails almost immediately."

**Fix:** pick one strategy and only supply the matching variable:

```json
{
  "DESIGN_NAME": "counter",
  "VERILOG_FILES": "dir::counter.v",
  "CLOCK_PORT": "clock",
  "CLOCK_PERIOD": 10,
  "FP_SIZING": "absolute",
  "DIE_AREA": "0 0 200 200",
  "PDK": "sky130"
}
```

or, to let utilization drive sizing instead:

```json
{
  "DESIGN_NAME": "counter",
  "VERILOG_FILES": "dir::counter.v",
  "CLOCK_PORT": "clock",
  "CLOCK_PERIOD": 10,
  "FP_SIZING": "relative",
  "FP_CORE_UTIL": 85,
  "PDK": "sky130"
}
```

Two smaller things worth fixing while you're at it:

1. **`VERILOG_FILES`** — if this config lives in `designs/counter/config.json` (the normal OpenLane layout), the path should use the `dir::` prefix (e.g. `"dir::src/counter.v"` or `"dir::counter.v"` depending on where the file sits relative to the config), so the flow resolves it relative to the design directory rather than the run's working directory. A bare `"counter.v"` can fail to resolve depending on where the flow is invoked from.
2. **`CLOCK_PERIOD`** — fine as a quoted string in the Tcl-based OpenLane flow, but if you're on OpenLane 2 (JSON/Python-based), it should be a bare number (`10`, not `"10"`), since that flow is stricter about types.

But the `FP_SIZING`/`DIE_AREA`/`FP_CORE_UTIL` conflict is the one that produces the near-instant failure you're seeing.