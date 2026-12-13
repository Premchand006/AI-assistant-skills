No — `rst` needs an edge qualifier or it won't synthesize/simulate correctly as an async sensitivity trigger (and also doesn't match active-high semantics clearly in the sensitivity list).

Corrected line:

```verilog
always @(posedge clk or posedge rst)
```