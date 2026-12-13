Yes, you need to rerun from synthesis onward.

`PL_TARGET_DENSITY_PCT` sets the target density used by placement, but it's derived from/interacts with synthesis-stage decisions — floorplanning uses it to size the die/core area, and OpenLane recomputes the floorplan die area based on this value right after synthesis. If you only re-ran placement with a cached synthesis netlist and old floorplan, the die area and utilization wouldn't reflect the new target density correctly, and you'd risk inconsistent or stale results (and potentially a floorplan that doesn't match the new density target at all).

To be safe, rerun the full flow from synthesis:

```
flow.tcl -design <design_name> -tag <new_or_existing_tag> -overwrite
```

If you're using the older Makefile-based interface instead of `flow.tcl`:

```
make DESIGN_NAME=<design_name> DESIGN_CONFIG=<path_to_config.tcl> run
```

Use `-overwrite` (or a new `-tag`) so OpenLane doesn't try to resume from cached synthesis/floorplan results under the old density setting.