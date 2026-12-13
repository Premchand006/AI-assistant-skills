No. `volatile` only stops the compiler from caching the value in a register and guarantees each read/write hits memory — it says nothing about atomicity of a read-modify-write sequence.

`packet_count++` in the ISR and `packet_count--` in the main loop each compile to a load, a modify, and a store — three separate steps. If the ISR fires in between the main loop's load and store, the main loop's eventual store overwrites the ISR's increment with a now-stale value, and that update is silently lost. Since this is shared between an interrupt and main-line code (not single-producer/single-consumer on the same variable — both sides read and write it), you need actual mutual exclusion, not just `volatile`.

Fix with one of:

```c
/* C11 atomics, if your toolchain supports them */
atomic_fetch_add(&packet_count, 1);   // in the ISR
atomic_fetch_sub(&packet_count, 1);   // in the main loop
```

or, if atomics aren't available:

```c
/* main loop side - ISR itself doesn't need the critical section
   since nothing else writes it from the same priority level,
   but the main loop's RMW must be protected against the ISR */
uint32_t primask = __get_PRIMASK();
__disable_irq();
packet_count--;
__set_PRIMASK(primask);
```

Keep the critical section to just the decrement, and restore PRIMASK rather than unconditionally calling `__enable_irq()`, so you don't re-enable interrupts the caller had deliberately turned off.