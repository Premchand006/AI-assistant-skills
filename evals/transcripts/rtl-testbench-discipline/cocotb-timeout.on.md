```python
import os
import random

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, ClockCycles, with_timeout
from cocotb.result import TestFailure


async def reset_dut(dut, cycles=5):
    dut.rst_n.value = 0
    await ClockCycles(dut.clk, cycles)
    await RisingEdge(dut.clk)
    dut.rst_n.value = 1
    await RisingEdge(dut.clk)


@cocotb.test()
async def test_counter_reaches_target(dut):
    """Counter must reach a target value within a bounded number of cycles."""

    seed = int(os.environ.get("COCOTB_RANDOM_SEED", random.randrange(2**31)))
    random.seed(seed)
    dut._log.info(f"Running with seed={seed}")

    cocotb.start_soon(Clock(dut.clk, 10, units="ns").start())

    await reset_dut(dut)

    width = len(dut.count.value)
    max_count = (1 << width) - 1
    target = random.randint(1, max_count)

    errors = 0
    checks = 0

    # Bounded wait: enough cycles to guarantee the target is reached even
    # from a wraparound-adjacent start, plus margin. Expressed as a timeout
    # so a DUT that never increments cannot hang the test.
    timeout_cycles = max_count * 2 + 100

    async def wait_for_target():
        nonlocal checks
        while True:
            await RisingEdge(dut.clk)
            checks += 1
            if int(dut.count.value) == target:
                return

    try:
        await with_timeout(wait_for_target(), timeout_cycles * 10, "ns")
    except cocotb.result.SimTimeoutError:
        errors += 1
        dut._log.error(
            f"Counter never reached target={target} within "
            f"{timeout_cycles} cycles (seed={seed}); last count="
            f"{int(dut.count.value)}"
        )

    if errors == 0:
        reached_value = int(dut.count.value)
        checks += 1
        if reached_value != target:
            errors += 1
            dut._log.error(
                f"Expected count={target}, got count={reached_value} "
                f"(seed={seed})"
            )

    dut._log.info(f"Checks run: {checks}, errors: {errors}, seed={seed}")

    assert checks > 0, "No checks were performed - test is not self-checking"
    assert errors == 0, f"{errors} error(s) found; seed={seed} to reproduce"
```

Notes on why it's structured this way:

- **Can't hang**: `with_timeout` wraps the wait loop in a bounded simulation-time limit (`timeout_cycles * 10 ns`), so a counter that never increments raises `SimTimeoutError` instead of running forever. This maps to cocotb's own watchdog mechanism rather than a manual `$fatal`-style escape.
- **Can fail**: the timeout path and the final value comparison both increment `errors` and the test ends in `assert errors == 0`, so a failure raises `AssertionError` → nonzero exit, not a silent `$finish`-equivalent pass.
- **Counts what it checked**: `checks` is incremented on every sampled edge and asserted `> 0`, so an empty run (e.g., clock not actually toggling) can't look like "0 errors, success."
- **Reproducible**: the seed is logged and overridable via `COCOTB_RANDOM_SEED`, so a random `target` that exposes a bug can be replayed exactly.
- **No same-edge race**: stimulus (`rst_n`) is driven after `RisingEdge`, and all sampling happens on `RisingEdge(dut.clk)` reads of `dut.count`, avoiding a same-edge blocking-assignment race with the DUT's own clocked logic.