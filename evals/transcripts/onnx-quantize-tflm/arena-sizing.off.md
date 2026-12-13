This is TensorFlow Lite Micro — here's how to size `kTensorArenaSize` properly.

## The reliable method: binary search with the actual error message

TFLM's `AllocateTensors()` doesn't silently fail — when the arena is too small, it logs something like:

```
Failed to allocate tensor with index X
```

or, more usefully, if you have error reporting hooked up, it often reports how many bytes it needed vs. how many you gave it. So the practical workflow is:

1. **Start high.** Pick something obviously oversized (e.g., 100–200KB for a small model, or allocate most of your available RAM) so you know `AllocateTensors()` succeeds at all.
2. **Query actual usage.** After a successful `AllocateTensors()`, call:
   ```cpp
   size_t used_bytes = interpreter.arena_used_bytes();
   ```
   This tells you exactly how many bytes the interpreter actually used out of the arena you gave it. This is the number you care about — not a guess, the real measured value.
3. **Set the arena to that value plus headroom.** Take `used_bytes`, round up, and add a safety margin (commonly 5–10%, or a fixed +1–2KB) to account for:
   - Different input data on-device vs. test data (shouldn't matter for static graphs, but persistent/scratch buffers can vary slightly with op implementations)
   - Future model updates without re-tuning
   - Alignment padding differences across platforms/compilers

That final padded number is your `kTensorArenaSize`.

## Why you can't just compute it analytically

The arena has to hold:
- All intermediate activation tensors (sized by shape × dtype, reused/aliased where the lifetime allows)
- Persistent buffers some kernels need (e.g., some quantized ops, LSTM states)
- Op-specific scratch memory requested via `TfLiteContext::RequestScratchBufferInArena`
- Allocator bookkeeping/alignment overhead

The scratch/persistent requirements are kernel-implementation details that differ by op, by quantization scheme, and sometimes by TFLM library version. There's no formula you apply to the `.tflite` file alone that reproduces this exactly — which is why `arena_used_bytes()` after a real `AllocateTensors()` call is the standard approach, not just a convention.

## Practical tips

- **Do this per target/build.** `arena_used_bytes()` can differ slightly between x86 host testing and your actual MCU due to alignment (TFLM aligns to 16 bytes on some platforms). Measure on the real target if you can, or at least with the same TFLM version/op kernels you'll ship.
- **Re-measure after any model change** (retraining, re-quantizing, adding/removing ops) — the arena requirement isn't stable across model versions even if input/output shapes stay the same.
- **If `AllocateTensors()` fails even at a large size**, it's usually a missing op resolver registration or an unsupported op, not an arena size problem — check the error log for "didn't find op" type messages, not just allocation failures.
- **Logging overflow with `MicroErrorReporter`/`MicroPrintf`**: if you've wired up stderr/serial output, failed allocations and sometimes the shortfall amount will print there — useful for a faster first guess before you even get `arena_used_bytes()` working.

So: oversize it once, read `arena_used_bytes()`, add ~10% margin, lock that in as your constant. Re-check whenever the model changes.