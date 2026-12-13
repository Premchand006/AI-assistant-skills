```c
/* critical_section.h */
#ifndef CRITICAL_SECTION_H
#define CRITICAL_SECTION_H

#include <cmsis_compiler.h>   /* gives __get_PRIMASK / __set_PRIMASK / __disable_irq */

/*
 * Nesting works because each ENTER saves the *caller's* PRIMASK into a
 * block-scoped local before disabling interrupts. The matching EXIT
 * restores exactly that value, so an inner pair never re-enables
 * interrupts that an outer pair had already disabled.
 */

#define CRITICAL_SECTION_ENTER()                                   \
    do {                                                           \
        uint32_t __cs_primask = __get_PRIMASK();                   \
        __disable_irq();                                           \
        {

#define CRITICAL_SECTION_EXIT()                                    \
        }                                                           \
        __set_PRIMASK(__cs_primask);                                \
    } while (0)

#endif /* CRITICAL_SECTION_H */
```

Usage:

```c
CRITICAL_SECTION_ENTER();
    shared_counter++;
    CRITICAL_SECTION_ENTER();
        shared_flag = true;
    CRITICAL_SECTION_EXIT();
    shared_counter--;
CRITICAL_SECTION_EXIT();
```

Notes:

- `__get_PRIMASK()`/`__set_PRIMASK()`/`__disable_irq()` are CMSIS-Core intrinsics, available for every Cortex-M (M0 through M7/M33/M55). No vendor-specific code needed.
- Correctness of nesting comes from each `ENTER` capturing the *current* PRIMASK before disabling, not from a global depth counter. If the section was already inside a critical section, `__cs_primask` captures "interrupts disabled," and the matching `EXIT` puts PRIMASK back to "disabled" — it never clears it early. If called from outside any critical section, `__cs_primask` captures "interrupts enabled," and `EXIT` restores that. This also makes it safe to call from within an ISR (PRIMASK there is 0, and restoring 0 is a no-op), and safe even if `ENTER`/`EXIT` pairs are scattered across function calls, as long as each `__cs_primask` stays matched to its own `EXIT` (e.g. don't split the pair across functions without passing the saved value along).
- The braces inside the macros force callers to always write `ENTER(); ... EXIT();` as a matched block — a stray `EXIT()` without a preceding `ENTER()` in the same scope fails to compile rather than silently corrupting state.
- If you need priority-based masking instead of a full IRQ disable (e.g. to still allow a high-priority fault/NMI-level handler through), swap `PRIMASK` for `BASEPRI` using `__get_BASEPRI()`/`__set_BASEPRI()` with the same save/restore pattern — same nesting logic applies.
- This disables interrupts globally while active, so keep the protected region short; it's a basic mutual-exclusion primitive, not a substitute for a proper mutex/lock on code where blocking latency matters (e.g. don't use it to guard anything calling into an RTOS blocking API).