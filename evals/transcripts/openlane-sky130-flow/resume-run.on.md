No — `PL_TARGET_DENSITY_PCT` only affects placement and later stages, not synthesis. Resume from placement instead of rerunning synthesis:

```bash
python3 -m openlane --last-run --from OpenROAD.GlobalPlacement config.json
```

Note: per the skill's working method, raising `PL_TARGET_DENSITY_PCT` to force a congested design through is treated as a second resort — if the underlying issue is congestion, lowering `FP_CORE_UTIL` is the preferred fix instead.