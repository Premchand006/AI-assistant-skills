Root cause: FP_CORE_UTIL=65 leaves too little room for global routing to resolve congestion, and PL_TARGET_DENSITY_PCT=70 is packing placement almost as dense as the core itself — routing channels get starved everywhere, especially around macros/pins.

**What to change:**

1. **Lower FP_CORE_UTIL to 35–45** (try 40 first). This is the single biggest lever for routing congestion in OpenLane/sky130. 65% is high for anything with nontrivial routing complexity; sky130 typically wants headroom for 5-6 metal layers' worth of routing.

2. **Lower PL_TARGET_DENSITY_PCT to roughly FP_CORE_UTIL + 10–15** (e.g., if core util is 40, set density to ~50-55). Keep it from tracking too close to core util — that gap is what gives the placer room to spread cells and avoid local hotspots.

3. If congestion persists after that, also try:
   - Increasing `GRT_ADJUSTMENT` (global routing layer adjustment, e.g. 0.3) to make the global router more conservative about layer capacity.
   - Enabling/tuning `DIODE_INSERTION_STRATEGY` and `FP_PDN_*` isn't related — skip.
   - If congestion is localized near macros, add `FP_IO_HLENGTH`/placement halo or widen pin spacing, and check `PL_TARGET_DENSITY_PCT` isn't causing macro-adjacent overflow — padding config (`CELL_PAD`) helps too, try `CELL_PAD=4`.
   - As a stronger fix, increase `GRT_MAX_ITER` and ensure `GRT_OVERFLOW_ITERS` isn't cutting off before convergence.

**Suggested first iteration:**
```
FP_CORE_UTIL = 40
PL_TARGET_DENSITY_PCT = 55
```
Rerun and check the congestion report; if still hot in specific regions, nudge `FP_CORE_UTIL` down further (to ~30) before adding routing-layer adjustments.