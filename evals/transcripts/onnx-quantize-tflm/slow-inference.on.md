An 8x gap from 400ms to 50ms on a Cortex-M7 almost always means you're running pure reference C kernels with a debug build. Try in this order:

**1. CMSIS-NN kernels — biggest single win.** If `OPTIMIZED_KERNEL_DIR=cmsis_nn` isn't set in your build, conv and fully-connected layers are running the portable reference implementation instead of the SIMD/MAC-optimized CMSIS-NN versions. On H7 this alone is typically a 4-10x speedup on conv-heavy models. This is the first thing to check given 400ms — it's the most common reason a "correctly quantized" model is still this slow.

**2. Build optimization level.** Confirm you're not building `-O0`/Debug. `-O2` or `-O3` vs. a debug build can be a 5x difference by itself. Combined with #1, these two alone often close most of an 8x gap.

**3. Core clock and caches.** The H7 has I-cache and D-cache — make sure both are enabled (`SCB_EnableICache()` / `SCB_EnableDCache()`). Also confirm you're actually running at full core clock (up to 480MHz on H7) and not at a reset/default lower clock. Running D-cache disabled on an H7 with external or slower RAM for the arena can single-handedly cause a 5-10x slowdown from wait states.

**4. Arena placement.** Put the tensor arena in the fastest tightly-coupled RAM (DTCM on H7), not in a slower SRAM bank or external memory. DTCM has zero wait-state access from the core; AXI SRAM or SDRAM is markedly slower per access, and this matters a lot since every MAC touches activations in the arena. 16-byte alignment as the skill notes.

**5. Confirm int8-at-the-boundary, not float ops hiding in the graph.** If the TFLite converter didn't get both `inference_input_type = tf.int8` and `inference_output_type = tf.int8`, some ops at the graph edges stay float32, and float kernels on an FPU-having H7 aren't necessarily the bottleneck, but any float/int8 mixing forces extra conversions and can pull in slower fallback paths per op. Run `tflite_report.py model.tflite --resolver` to confirm the model is fully integer and see which operators are used — an unexpected op (e.g., a reshape/transpose implemented as a slow generic copy) sometimes dominates runtime on surprisingly small models.

**6. Measure, don't guess, once you've changed something.** Use `DWT->CYCCNT` around `interpreter.Invoke()` only (not setup/allocation) to get a true per-inference number, and ideally wrap individual op-level timing if your build supports the TFLM profiler, so you see where the 400ms is actually going rather than assuming it's all conv.

Realistic expectation: CMSIS-NN + `-O2`/`-O3` + DTCM arena + caches enabled typically gets you 5-10x on H7 for conv/FC-heavy models, which would already put 400ms comfortably under 50ms. If after all that you're still over budget, the remaining options are reducing model size/ops (fewer channels, smaller input resolution, pruning) or restructuring the network — quantization tuning won't help further since the model is already int8.

One thing to flag: don't just eyeball "it feels faster" — report the six numbers (flash, arena, latency, accuracy vs. float, eval set size) after each change so you can tell which lever actually moved the needle versus noise.