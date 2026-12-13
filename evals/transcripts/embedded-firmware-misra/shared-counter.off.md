No — `volatile` is not enough here.

**What `volatile` actually gives you:** it only tells the compiler not to cache the variable in a register and not to reorder/eliminate reads or writes around it. That's it. It says nothing about atomicity or about read-modify-write sequences being indivisible.

**Why your case breaks:**

1. **Non-atomic RMW on most MCUs.** `packet_count++` or `packet_count--` compiles to a load, modify, store sequence (often 3+ instructions, more if `uint32_t` is wider than your register, e.g. an 8-bit AVR doing a 32-bit increment across 4 byte operations). If the ISR fires in the middle of the main loop's load-modify-store, the main loop's write can clobber the ISR's update (or vice versa) — a classic lost-update race. This is true even on 32-bit Cortex-M parts unless the increment happens to compile to a single atomic instruction, which you can't rely on.

2. **Torn reads/writes.** Even a plain read of `packet_count` in the main loop isn't guaranteed atomic if the core can't move 32 bits in one bus transaction (common on 8/16-bit MCUs), so you can read a half-updated value if the ISR interrupts between the two halves.

3. **`volatile` doesn't provide synchronization.** It prevents compiler reordering but says nothing about hardware memory ordering guarantees (less of an issue on simple single-core MCUs without instruction reordering, more of an issue if you're on something like a multi-core Cortex-A with out-of-order memory access).

**How to fix it**, pick based on your target:

- **Disable interrupts around the access** (simplest, universal):
  ```c
  uint32_t local;
  __disable_irq();
  local = packet_count;
  packet_count = local - 1;
  __enable_irq();
  ```
  or symmetrically protect the ISR's increment too if other interrupts could preempt it.

- **Use atomic intrinsics** if your toolchain supports C11 `_Atomic` / `stdatomic.h`, or GCC's `__atomic_fetch_add`/`__atomic_fetch_sub` builtins — many Cortex-M targets lower these to `LDREX`/`STREX` or single atomic ops.

- **If it's single-core with one interrupt level touching this variable**, and your architecture guarantees atomic 32-bit load/store (e.g. Cortex-M with aligned word access), a plain read/write of the full value is safe *without* the increment/decrement being combined — but `x++`/`x--` as a combined RMW is still unsafe unless you disable interrupts or use an atomic builtin for the RMW step specifically.

**Bottom line:** use `volatile` to make sure the compiler doesn't optimize away the accesses, but wrap the actual increment/decrement in a critical section (interrupt disable/enable) or use atomic builtins — `volatile` alone does not make this thread/ISR-safe.