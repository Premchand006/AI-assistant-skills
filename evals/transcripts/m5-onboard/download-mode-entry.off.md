On the M5Stack Cardputer, hold the **`G0`** button (the small reset/boot button on the left edge, near the USB-C port) while powering on or while pressing reset — specifically:

1. Hold down **G0**.
2. While still holding G0, press and release the **RESET** button (also on the left edge).
3. Release **G0** about 1-2 seconds after releasing reset.
4. Immediately run `esptool.py`.

If your Cardputer doesn't have a separate physical RESET button exposed, power-cycle it instead: unplug USB, hold G0, plug USB back in while still holding G0, then release G0 after a second or two, then run esptool.

Notes:
- The G0 button is the tiny recessed button, distinct from the main keyboard keys and the power switch.
- Some Cardputer batches auto-reset via DTR/RTS and don't need this at all — if it still fails after this sequence, it may indicate a bad USB-C cable (common cause: charge-only cables) or wrong COM port rather than a boot-mode issue.