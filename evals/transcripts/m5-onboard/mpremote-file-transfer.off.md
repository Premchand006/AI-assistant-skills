Use `mpremote`'s `cp` command with a rename, specifying the destination path on the device:

```
mpremote cp app.py :main.py
```

Notes:

- The `:` prefix means the path is on the ESP32's filesystem (as opposed to a local path).
- If `mpremote` can't auto-detect the device (e.g., multiple boards connected, or on a specific COM port), specify it explicitly:

```
mpremote connect COM3 cp app.py :main.py
```

(Replace `COM3` with the actual port — check Device Manager on Windows if unsure.)

- This will overwrite any existing `main.py` on the device without confirmation.
- After copying, you can reset the board to run the new `main.py` immediately:

```
mpremote cp app.py :main.py + reset
```

The `+` chains commands in a single `mpremote` session.