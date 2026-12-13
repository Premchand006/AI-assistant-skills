```python
converter = tf.lite.TFLiteConverter.from_saved_model(saved_model_dir)
converter.optimizations = [tf.lite.Optimize.DEFAULT]
converter.representative_dataset = representative_dataset
converter.target_spec.supported_ops = [tf.lite.OpsSet.TFLITE_BUILTINS_INT8]
converter.inference_input_type = tf.int8
converter.inference_output_type = tf.int8

tflite_model = converter.convert()
with open("model.tflite", "wb") as f:
    f.write(tflite_model)
```

The two assignments at the bottom — `inference_input_type`/`inference_output_type = tf.int8` — are what make the model fully integer end to end. Without them the converter quantises the interior but leaves float32 at the input/output boundary, which drags float kernels into the build and is slow on a core without an FPU. Restricting `supported_ops` to `TFLITE_BUILTINS_INT8` makes conversion fail loudly on any operator it can't quantise, rather than silently falling back to float.

`representative_dataset` must yield 100-500 real samples (not random noise, not the test set) covering the distribution you'll see on-device — this is what sets every activation's quantisation range.

After converting, verify it actually landed fully integer:

```bash
python3 scripts/tflite_report.py model.tflite --resolver
```

which also gives you the arena-size bracket and the `MicroMutableOpResolver` lines to drop into the C++ build.