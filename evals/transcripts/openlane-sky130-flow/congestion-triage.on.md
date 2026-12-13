Lower `FP_CORE_UTIL` first — drop it by 5, to 60. Utilisation is the root cause of routing congestion, and the skill's guidance is explicit: when utilisation is the problem, lower it rather than forcing the router with adjustments. Change only that one variable, then resume from `OpenROAD.GlobalPlacement` (or `Floorplan`, since core util affects floorplan sizing) with:

```bash
python3 -m openlane --last-run --from OpenROAD.Floorplan config.json
```

Leave `PL_TARGET_DENSITY_PCT` at 70 for now — change one variable per run so you know which change actually fixed the congestion.

If dropping utilisation to 60 still shows heavy congestion at global routing, drop `FP_CORE_UTIL` again in increments of 5 (55, then 50) rather than jumping straight to `GRT_ADJUSTMENT`. Only reach for `GRT_ADJUSTMENT` as a second resort if utilisation is already reasonably low (below ~55-60%) and congestion persists — and even then, treat it as a workaround, not a fix: raising `GRT_ADJUSTMENT`, `PL_TARGET_DENSITY_PCT`, or adding routing layers to force a congested design through tends to produce a run that completes but fails DRC/sign-off later in `Magic.DRC` or `OpenROAD.DetailedRouting`.

So the order is:
1. `FP_CORE_UTIL` 65 → 60, resume from Floorplan, check global routing congestion again.
2. If still congested, repeat in -5 steps.
3. Only if utilisation is already low and congestion persists, consider `GRT_ADJUSTMENT` as a second resort — not as the first lever.