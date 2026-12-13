Use `ASSERT_NE` instead of `EXPECT_NE` for the null check. `ASSERT_*` macros abort the current function on failure (via a `return`), while `EXPECT_*` macros just record the failure and continue executing — which is why execution falls through to dereference `packet` on the next line even though it's null.

```cpp
TEST(ParserTest, ParsesValidPayload) {
    auto* packet = parse_packet(raw_data);
    ASSERT_NE(packet, nullptr);
    EXPECT_EQ(packet->header.id, 0x42);
}
```

Notes:
- `ASSERT_*` works by generating a `return;` on failure, so it can only be used directly inside a function returning `void` (true for `TEST` bodies). If you factor the null check into a helper function that itself needs to abort the test, that helper must also return `void`, and you call it with `ASSERT_NO_FATAL_FAILURE(helper(...))` or just check manually, since `ASSERT_*` inside a non-void-returning helper won't propagate the abort to the caller.
- The general rule: use `ASSERT_*` whenever a failure makes subsequent statements unsafe or meaningless (null pointer checks before dereferencing, preconditions for later logic). Use `EXPECT_*` when you want to continue checking other independent properties even if one check fails, to get more information from a single test run.