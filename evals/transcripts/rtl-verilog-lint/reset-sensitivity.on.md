No — `rst` with no edge specifier is not valid for an async reset; every term in the sensitivity list needs an edge, and plain `rst` is legal syntax with no agreed meaning across tools. For an active-high async reset, use `posedge`:

```systemverilog
always_ff @(posedge clk or posedge rst) begin
```