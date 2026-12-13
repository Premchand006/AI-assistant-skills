Random noise as the representative dataset is almost certainly the whole problem, and the skill calls this out explicitly: "Random noise runs fine, reports a size reduction, and produces junk." Here's why it causes exactly this symptom, and what to do.

**Why it tanks accuracy this badly**

Calibration data's only job is to set the min/max (scale and zero point) for every activation tensor in the model. Those ranges come from observing real activations flow through the network. Random noise arrays:

- Don't share your input image statistics (not normalized the way your real preprocessing pipeline produces, not natural-image textures/edges/color distributions).
- Produce activation distributions at every layer that look nothing like what real images produce — convolutions respond very differently to noise than to edges/gradients/textures, so the ranges recorded at each layer are calibrated to the wrong distribution entirely.
- This gives you quantization scales that clip or waste precision on ranges your real inputs never hit, and fail to cover the ranges they do hit. A 94% → 71% drop (23 points) is a large, systemic drop, consistent with ranges being wrong almost everywhere rather than one bad layer.

This is a calibration-data problem wearing a disguise, as the skill puts it — it looks like "quantization broke the model" but it's "quantization was never given real data to calibrate against."

**What to do**

1. Rebuild the calibration set from 100–500 real samples drawn from your actual training/validation distribution — including the edge cases you care about (lighting conditions, classes, whatever variability your deployment will see). Do not use your test set, or you lose your only honest accuracy measurement.
2. Make sure those samples go through the exact same preprocessing (normalization, resizing, channel order) your model was trained on — mismatched preprocessing at calibration time will also skew ranges even with real images.
3. Re-run quantization with that calibration set:
   ```bash
   python3 scripts/quantize_onnx.py model.onnx -o model.int8.onnx \
       --calib data/calibration --compare
   ```
   Check the `--compare` output (max abs diff, cosine similarity, argmax agreement) as a sanity check — but remember those numbers come from the calibration set itself, so they only catch gross breakage. Confirm the real accuracy number on a held-out set afterward.
4. If accuracy is still short after fixing calibration, work down the skill's diagnostic order: confirm per-channel weight quantization is actually on (per-tensor on conv layers with varied channel ranges is the next most common cause of large drops), then compare activations layer-by-layer to find the worst offender, then try `--activation-type uint16 --weight-type int8` or leave that one layer in float, and only then consider quantization-aware training.

I'd bet real calibration data alone recovers most or all of the gap here, since random noise is a known way to get a model that "quantizes successfully" by every pipeline metric while being useless on real inputs.