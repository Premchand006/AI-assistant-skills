8x speedup is aggressive but achievable if you're currently leaving performance on the table. Here's the priority order:

## 1. Enable CMSIS-NN kernels (biggest lever)
If you're using the reference TFLM kernels instead of CMSIS-NN optimized ones, this alone can give 4-10x on conv/depthwise-conv layers. Check your build:

- Make sure `TFLITE_MICRO_CMSIS_NN` or the equivalent kernel registration (`tflite::MicroMutableOpResolver` pulling in CMSIS-NN variants) is actually linked in, not just present in the repo.
- STM32H7 has a Cortex-M7 with DSP extensions — CMSIS-NN's SIMD (SMLAD/SMLAD-style MAC) int8 kernels specifically target this. If your .map file doesn't show `arm_convolve_s8` / `arm_depthwise_conv_s8` etc., you're on slow reference C code.
- X-CUBE-AI or the CMSIS-NN component in STM32CubeMX can wire this up if you're not doing it manually.

## 2. Enable the FPU/DSP compiler flags correctly
- Confirm `-mcpu=cortex-m7 -mfpu=fpv5-d16 -mfloat-abi=hard -mtune=cortex-m7` (or similar) and NOT a generic M4/M3 target. Building for the wrong core silently disables SIMD instructions CMSIS-NN depends on.
- Compile with `-O3`, and for GCC add `-funroll-loops`. Check you're not accidentally building a Debug configuration (-O0/-Og) — this alone can be 3-5x.

## 3. Move weights/activations to fast RAM
- STM32H7 has TCM (ITCM/DTCM) — tiny but very fast, zero wait-state.
- Put the TFLM tensor arena (activation buffer) in DTCM if it fits; weights/flash reads through the ART accelerator/cache can stall otherwise.
- Enable the D-Cache and I-Cache (MPU config matters here — if the arena region is marked non-cacheable or you have cache-MPU conflicts causing faults being silently handled, that's a huge hidden cost). This is one of the most common "surprisingly slow STM32H7" causes.
- Check flash access: enable ART accelerator / prefetch buffer in the clock config if not already.

## 4. Reduce op count / op cost at the model level
- Check which ops dominate with TFLM's per-op profiler (`tflite::MicroProfiler`) — don't guess, 400ms is likely dominated by 1-2 layers (usually the first few conv layers with large spatial dims, or any layer that fell back to reference kernels due to unsupported CMSIS-NN shape/stride).
- Common int8 CMSIS-NN gaps: depthwise conv with non-1 depth multiplier, or certain padding/stride combos aren't accelerated in older CMSIS-NN versions — update to latest CMSIS-NN.
- Consider reducing input resolution or using a smaller backbone (e.g., MobileNetV2 width multiplier down) if accuracy budget allows — model-level changes often beat kernel tuning for CNNs.

## 5. Check clock configuration
- Verify the H7 is actually running at its max core clock (up to 480MHz/550MHz depending on variant) and not a reset/default lower clock — this is a very common oversight that alone explains 2-4x.

## Fastest diagnostic path
Run `MicroProfiler` to get per-layer timing first — it'll immediately tell you whether this is "one unaccelerated layer eating 300ms" (fix: kernel/shape issue) vs. "uniformly slow" (fix: clock/cache/build-flags), which changes where you spend effort.

Start with CMSIS-NN kernel verification and the clock/cache config — those two alone commonly account for most of a 400ms→50ms gap.