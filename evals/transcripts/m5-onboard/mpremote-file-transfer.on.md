Use `mpremote` to connect and copy the file, renaming it in the same step:

```bash
mpremote connect COM3 cp app.py :main.py
```

Replace `COM3` with the actual serial port for your board (e.g. `/dev/ttyACM0` on Linux/macOS). If you only have one device plugged in, you can often omit the port and let `mpremote` auto-detect:

```bash
mpremote cp app.py :main.py
```

Notes:
- The `:` prefix tells `mpremote` the destination path is on the device's filesystem (device root in this case).
- This overwrites any existing `main.py` on the device without prompting.
- The board must be in normal (not bootloader/download) mode and not stuck in a crash loop for the filesystem to be accessible — if you get a connection error, reset the device first.
- To verify the copy worked, list the device root afterward:

```bash
mpremote connect COM3 fs ls
```