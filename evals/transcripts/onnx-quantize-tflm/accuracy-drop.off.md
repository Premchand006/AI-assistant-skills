The root cause is almost certainly your representative dataset — everything else is secondary.

**The representative dataset is wrong.** This is the #1 suspect. The representative dataset is used by the post-training quantization calibration step to observe the *actual distribution of activations* at each layer, so the quantizer can pick sensible scale/zero-point values per tensor. Random noise arrays produce activation distributions that look nothing like what your network sees on real images:

- Early conv layers respond to edges/textures — noise excites these somewhat but with a flat, unstructured spectrum very different from natural image statistics.
- Deeper layers (semantic features, class-discriminative activations) will produce near-dead or saturated activations on pure noise, because those filters were trained to respond to actual object structure that noise doesn't contain. BatchNorm statistics, ReLU activation ranges, and especially the final classifier logits will be calibrated against a distribution that has basically no relationship to real inputs.
- This causes clipping ranges to be picked badly: either too wide (wasting int8's 256 levels on ranges that never occur with real data, so real activations get crushed into a handful of quantization bins) or too narrow (causing real activations to clip/saturate). Either way you lose precision exactly where it matters.

**Fix:** Replace the representative dataset with 100–500 real samples drawn from your actual training/validation distribution (unlabeled is fine, you don't need ground truth, just representative inputs), ideally covering the range of classes and typical preprocessing (same normalization/resizing pipeline as inference). This alone very often closes most of a gap like 94%→71%.

**Other things to check, roughly in order of likely impact:**

1. **Preprocessing/normalization mismatch at calibration time.** Make sure the representative dataset generator applies the *exact* same preprocessing (scaling to [0,1] or [-1,1], mean/std normalization, resize) that real inference inputs go through. If you fed raw random arrays without matching the pipeline, scales will be off.

2. **Per-tensor vs per-channel quantization.** Check whether per-channel (axis-wise) quantization is enabled for conv/dense weights — TFLite and most toolchains default to per-channel for weights now, but if it's been forced to per-tensor, accuracy drops especially on depthwise convs.

3. **Which ops got quantized.** Check if ops like the final softmax/logits layer, or certain sensitive layers (e.g. first/last layer, SE blocks, attention) ended up in int8 vs. kept in float — sometimes leaving the first and last layers in float16/float32 recovers a lot of accuracy with minimal latency cost.

4. **Number of calibration samples and diversity.** Even with real images, 100 samples should be fine, but make sure they cover all classes reasonably, not just one or two.

5. **Full-integer vs dynamic-range quantization mode** — confirm you intended full int8 (weights + activations) rather than ending up with an unintended mix that mismatches runtime expectations.

6. **Bias/accumulator overflow or saturation** — less likely to cause this large a drop, but worth a sanity check of a few layer output histograms (real images) against the calibrated min/max ranges.

Start with swapping in real representative data — that's very likely the entire story here.