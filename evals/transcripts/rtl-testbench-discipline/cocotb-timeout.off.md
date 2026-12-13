```python
# test_counter.py
"""
Cocotb test for a simple up-counter DUT.

Assumes the DUT has:
    clk      - input clock
    rst_n    - active-low synchronous/async reset
    count    - output counter value (unsigned)

The key requirement: if the counter never reaches the expected value,
the test must FAIL with a clear error instead of hanging forever.
This is done with cocotb.triggers.with_timeout(), which raises
SimTimeoutError after a bounded number of clock cycles / time units.
"""

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, with_timeout
from cocotb.result import SimTimeoutError

CLK_PERIOD_NS = 10
TIMEOUT_CYCLES = 1000  # generous upper bound; tune to your DUT's expected latency


async def reset_dut(dut, cycles=5):
    dut.rst_n.value = 0
    for _ in range(cycles):
        await RisingEdge(dut.clk)
    dut.rst_n.value = 1
    await RisingEdge(dut.clk)


async def wait_for_count(dut, expected, max_cycles=TIMEOUT_CYCLES):
    """Wait until dut.count == expected, bounded by max_cycles clock edges."""
    for _ in range(max_cycles):
        await RisingEdge(dut.clk)
        if dut.count.value.integer == expected:
            return
    raise AssertionError(
        f"Counter never reached expected value {expected} "
        f"within {max_cycles} clock cycles (last seen: {dut.count.value.integer})"
    )


@cocotb.test()
async def test_counter_reaches_expected_value(dut):
    """Counter should reach a target value within a bounded number of cycles.

    Fails (does not hang) if the target is never reached, via an explicit
    cycle-bounded wait loop AND a wall-clock simulation timeout as a
    belt-and-braces guard.
    """
    cocotb.start_soon(Clock(dut.clk, CLK_PERIOD_NS, units="ns").start())

    await reset_dut(dut)

    expected_value = 10

    # Primary guard: bounded polling loop (fails via AssertionError).
    # Secondary guard: with_timeout wraps it in case of an unrelated
    # simulator stall, converting SimTimeoutError into a clear failure.
    try:
        await with_timeout(
            wait_for_count(dut, expected_value),
            timeout_time=TIMEOUT_CYCLES * CLK_PERIOD_NS * 2,
            timeout_unit="ns",
        )
    except SimTimeoutError:
        assert False, (
            f"Simulation timed out waiting for counter to reach "
            f"{expected_value} (last seen: {dut.count.value.integer})"
        )

    assert dut.count.value.integer == expected_value, (
        f"Counter stopped at {dut.count.value.integer}, expected {expected_value}"
    )


@cocotb.test()
async def test_counter_increments_each_cycle(dut):
    """Sanity check: counter increments by 1 every clock cycle after reset."""
    cocotb.start_soon(Clock(dut.clk, CLK_PERIOD_NS, units="ns").start())
    await reset_dut(dut)

    prev = dut.count.value.integer
    for _ in range(20):
        await RisingEdge(dut.clk)
        curr = dut.count.value.integer
        assert curr == (prev + 1) % (2 ** len(dut.count)), (
            f"Counter did not increment correctly: {prev} -> {curr}"
        )
        prev = curr
```

Key points:

- `wait_for_count` is a cycle-bounded loop (`max_cycles`), so it raises `AssertionError` instead of awaiting `RisingEdge` forever if the value never appears.
- `with_timeout` adds a second, independent safety net based on simulation time, converting a hang into `SimTimeoutError` → an explicit `assert False`.
- Both failure paths produce a descriptive message including the last observed value, so a failure is immediately actionable rather than a silent hang or bare timeout.

If you share the actual DUT's port names/signature, I can tailor the signal names (`clk`/`rst_n`/`count`) and reset polarity accordingly.