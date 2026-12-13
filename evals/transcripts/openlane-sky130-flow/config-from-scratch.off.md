```json
{
  "DESIGN_NAME": "uart_tx",
  "VERILOG_FILES": "dir::src/uart_tx.v",
  "CLOCK_PORT": "clk",
  "CLOCK_PERIOD": 20,
  "PDK": "sky130A",
  "STD_CELL_LIBRARY": "sky130_fd_sc_hd"
}
```

20 ns period corresponds to 50 MHz. Adjust `PDK`/`STD_CELL_LIBRARY` if you're using a different sky130 variant (e.g., `sky130B`).