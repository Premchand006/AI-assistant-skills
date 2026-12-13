```python
import tensorflow as tf

def representative_dataset():
    for input_value in representative_data:  # e.g. a small set of real samples
        yield [input_value.astype("float32")]

converter = tf.lite.TFLiteConverter.from_saved_model(saved_model_dir)

converter.optimizations = [tf.lite.Optimize.DEFAULT]
converter.representative_dataset = representative_dataset

converter.target_spec.supported_ops = [tf.lite.OpsSet.TFLITE_BUILTINS_INT8]
converter.inference_input_type = tf.int8
converter.inference_output_type = tf.int8

tflite_model = converter.convert()

with open("model_int8.tflite", "wb") as f:
    f.write(tflite_model)
```

Key points for full integer quantization targeting TFLite Micro:

- `converter.optimizations = [tf.lite.Optimize.DEFAULT]` enables quantization.
- `converter.representative_dataset` must be set — without it, the converter can't calibrate activation ranges and will fail when `supported_ops` is restricted to int8-only.
- `converter.target_spec.supported_ops = [tf.lite.OpsSet.TFLITE_BUILTINS_INT8]` forces every op to have an int8 kernel, rejecting fallback to float ops (which TFLite Micro doesn't support). Don't mix in `TFLITE_BUILTINS` here or it'll silently allow float ops back in.
- `converter.inference_input_type = tf.int8` and `converter.inference_output_type = tf.int8` make the model's external input/output tensors int8 instead of the default float32 wrappers — required since Micro has no float32 I/O conversion step.

The representative dataset generator should yield several dozen to a few hundred real/representative samples as float32 (pre-normalization, matching how the model was trained), each wrapped in a list matching the model's input signature.