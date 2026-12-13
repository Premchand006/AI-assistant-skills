```c
#include <stdint.h>

/* Cortex-M critical section: save/restore PRIMASK so nesting is safe.
 * Each ENTER saves the current interrupt state into its own local; EXIT
 * restores exactly that state. A nested critical section therefore cannot
 * re-enable interrupts early just because the inner section ended -
 * restoring PRIMASK is what makes this safe to nest, unlike a bare
 * __enable_irq() at the end of EXIT. */

#define CRITICAL_SECTION_ENTER(saved_primask)      \
    do {                                            \
        (saved_primask) = __get_PRIMASK();          \
        __disable_irq();                            \
    } while (0)

#define CRITICAL_SECTION_EXIT(saved_primask)       \
    do {                                            \
        __set_PRIMASK(saved_primask);               \
    } while (0)
```

Usage:

```c
void update_shared_state(void)
{
    uint32_t primask;

    CRITICAL_SECTION_ENTER(primask);
    shared_counter++;
    CRITICAL_SECTION_EXIT(primask);
}

void outer_function(void)
{
    uint32_t primask_outer;

    CRITICAL_SECTION_ENTER(primask_outer);
    /* ... */
    update_shared_state();   /* nests safely: its own save/restore pair */
    /* ... */
    CRITICAL_SECTION_EXIT(primask_outer);
}
```

Why this nests correctly: `CRITICAL_SECTION_ENTER` captures whatever PRIMASK was *before* this call — which is already "disabled" if you're inside an outer critical section — into a variable scoped to that call site. `CRITICAL_SECTION_EXIT` restores exactly that value, so the inner exit leaves interrupts disabled (because that's what it found), and only the outermost exit actually re-enables them. Each call site needs its own `primask` local; do not share one variable across nested levels or across functions.

If you need this on a core with BASEPRI-based priority masking instead of a simple on/off (e.g., to leave high-priority IRQs unmasked), swap `__get_PRIMASK`/`__set_PRIMASK`/`__disable_irq` for `__get_BASEPRI`/`__set_BASEPRI`/`__set_BASEPRI_MAX` with the same save/restore shape — the nesting argument is unchanged.