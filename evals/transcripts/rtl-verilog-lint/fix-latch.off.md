```systemverilog
always @(*) begin
    case (opcode)
        2'b00: alu_op = 3'd1;
        2'b01: alu_op = 3'd2;
        default: alu_op = 3'd0;
    endcase
end
```

The latch was inferred because `opcode` values `2'b10` and `2'b11` weren't covered, so `alu_op` had no assigned value on those paths and synthesis inferred a latch to hold its previous value.