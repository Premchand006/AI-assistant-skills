Two-pass approach: get a bracket in Python first, then let the device give you the real number.

**1. Get a bracket before touching hardware**

```bash
python3 scripts/tflite_report.py model.tflite --resolver
```

This gives you a floor and ceiling for the arena — floor assumes perfect buffer reuse across tensors, ceiling assumes none. Treat this as "pick a starting value," not an answer. Start your `kTensorArenaSize` at or slightly above the ceiling so the first `AllocateTensors()` call succeeds.

**2. Get the real number from the device**

```cpp
static tflite::MicroInterpreter interpreter(model, resolver,
                                            tensor_arena, kTensorArenaSize);
interpreter.AllocateTensors();
printf("arena used: %d\n", (int)interpreter.arena_used_bytes());
```

Run this once with the generous (ceiling) arena size. `arena_used_bytes()` tells you exactly what the interpreter actually needed on this model/op combination, on this build. That number — not the Python bracket — is the one to ship with.

**3. Set the final size with headroom**

Set `kTensorArenaSize` to `arena_used_bytes()` plus a small margin (a few hundred bytes to ~5%) rather than the exact value. Different input data doesn't change arena usage (it's a static allocation plan based on tensor shapes, not values), but leave a little slack in case you swap in a slightly different model later and don't want a silent failure.

**Why not just guess tight from the start:** the Python bracket's floor assumes optimal reuse that the real allocator may not achieve, so sizing to the floor risks an `AllocateTensors()` failure on-device with a generic error and no further diagnostic. Sizing to the ceiling wastes RAM you could use elsewhere. The two-pass method avoids both: generous enough to allocate on the first try, then tightened once you have ground truth.

**If it fails even at the ceiling estimate:** that usually means an unexpectedly wide early activation (the arena is driven by the largest set of simultaneously-live tensors, often an early layer, not by total weight size) or an op whose kernel has larger-than-expected scratch requirements. Re-check `tflite_report.py`'s operator list against what TFLite Micro actually supports before assuming you just need more RAM.

**If RAM is tight even after this:** the real lever is reducing the widest early activation (smaller input resolution, stride/pooling earlier, fewer early channels) rather than arena bookkeeping — the arena size is a measurement of the model's shape, not something you can tune independently of the architecture.