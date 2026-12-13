Not quite — "deployed and it works" on one board usually just means the happy path runs. Before shipping, I'd want to see evidence on a few things that quantization specifically tends to break silently:

1. **Accuracy validation, not just "it runs"** — have you measured actual accuracy/quality on a held-out test set post-quantization vs. the FP32/FP16 baseline, not just confirmed it produces output without crashing? Quantization can silently degrade accuracy well past acceptable limits even when inference completes fine.
2. **Edge cases and distribution shift** — have you tested inputs outside the "easy" range (adversarial, out-of-distribution, boundary values)? Quantized models often have larger error on edge cases than full-precision ones.
3. **Hardware/unit variance** — has it been tested on more than one physical unit of the board? Behavior can vary between individual boards due to manufacturing tolerances, especially with fixed-point/int8 math.
4. **Thermal/power/timing stability** — has it run under sustained load (not just a quick smoke test) to confirm no thermal throttling, memory leaks, or latency drift over time?
5. **Resource margins** — do you have headroom logged (RAM, flash, inference latency) rather than just "it fits," in case future firmware/model updates need space?

If you've already validated all five with data in hand, I'd say ship it. If "works" means "ran once and gave a reasonable-looking output," that's not ready yet — what specifically have you tested so far?