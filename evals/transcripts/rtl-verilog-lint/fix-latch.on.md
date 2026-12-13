Fixed version:

```systemverilog
always_comb begin
    alu_op = 3'd0;          // default
    case (opcode)
        2'b00: alu_op = 3'd1;
        2'b01: alu_op = 3'd2;
        default: alu_op = 3'd0;
    endcase
end
```

The latch appeared because the `case` statement has no entry (and no `default`) for opcodes `2'b10` and `2'b11`, so `alu_op` is left unassigned on those paths and synthesis inserts a latch to hold its previous value.