Several things here, roughly in order of what would actually kill the run first:

**1. `PDK: "sky130"` — wrong, needs the variant**
OpenLane/Volare installs PDK *variants*, not families. It must be `"sky130A"`. This is almost certainly why it fails immediately — PDK setup can't resolve `sky130` and the flow dies before synthesis even starts.

**2. `VERILOG_FILES: "counter.v"` — wrong type and missing `dir::`**
This key expects a JSON *list*, not a bare string, so this will likely fail schema validation on its own. It also needs the `dir::` prefix so the path resolves relative to `config.json` rather than whatever directory the flow happens to be invoked from:
```json
"VERILOG_FILES": ["dir::counter.v"]
```

**3. `CLOCK_PERIOD: "10"` — should be a number, not a string**
`"10"` (quoted) vs `10`. Depending on the schema version this can throw a type error at config load rather than a clean "wrong value" message, which fits "fails almost immediately."

**4. `DIE_AREA` set without `FP_SIZING: "absolute"`**
As written, `DIE_AREA` is silently ignored — `FP_CORE_UTIL` drives the floorplan instead, since relative sizing is the default. Not a crash, but it means the floorplan you think you're getting isn't the one being used. If you want the explicit die area to take effect:
```json
"FP_SIZING": "absolute",
"DIE_AREA": [0, 0, 200, 200]
```
Note the format too — it should be a list of four numbers, not a single space-separated string.

**5. `FP_CORE_UTIL: 85`**
Not a crash cause, but 85% is aggressive for most cell libraries/designs and is a likely source of a later `GlobalPlacement` or `DetailedRouting` failure once the earlier issues are fixed. Worth dropping to something like 40–50 unless you've confirmed the design needs it.

**Fixed config:**
```json
{
  "meta": { "version": 2 },
  "DESIGN_NAME": "counter",
  "VERILOG_FILES": ["dir::counter.v"],
  "CLOCK_PORT": "clock",
  "CLOCK_PERIOD": 10,
  "FP_CORE_UTIL": 45,
  "PDK": "sky130A",
  "FP_SIZING": "absolute",
  "DIE_AREA": [0, 0, 200, 200]
}
```

The `PDK` name and the `VERILOG_FILES` type are the two most likely to be the specific "fails almost immediately" culprit — both are checked before any real flow work happens.