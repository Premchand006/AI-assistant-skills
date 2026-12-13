Use `gtest_discover_tests()` from GoogleTest's CMake module. Here's the full setup:

```cmake
include(FetchContent)
FetchContent_Declare(
  googletest
  URL https://github.com/google/googletest/archive/refs/heads/main.zip
)
FetchContent_MakeAvailable(googletest)

enable_testing()
include(GoogleTest)

add_executable(unit_tests
  tests/unit/ring_buffer_test.cpp
  # ... other test sources
)

target_link_libraries(unit_tests
  PRIVATE
    GTest::gtest_main
    GTest::gmock
    your_lib_under_test
)

gtest_discover_tests(unit_tests)
```

Key points:

- **`enable_testing()`** must be called in the top-level `CMakeLists.txt` before CTest will know about any tests.
- **`include(GoogleTest)`** pulls in the `gtest_discover_tests` function — it ships with the GoogleTest package/FetchContent install, not with core CMake.
- **`gtest_discover_tests(unit_tests)`** runs the binary post-build to enumerate individual `TEST`/`TEST_F` cases and registers each as its own CTest test, rather than registering the whole executable as one opaque test. This gives you per-test pass/fail reporting in `ctest` output and lets you filter with `-R`.
- Link `GTest::gtest_main` (not just `GTest::gtest`) so you don't need to write your own `main()`.
- If you're linking GoogleMock classes, also link `GTest::gmock` (and `GTest::gmock_main` instead of `gtest_main` if you want GMock's main).

Then run:

```bash
ctest --test-dir build --output-on-failure -j4
```

One gotcha: `gtest_discover_tests` runs the compiled binary at build time to list tests, so if the binary depends on a shared library/DLL that isn't on the loader path yet (common on Windows), discovery will fail silently or the build step will error. If you hit that, pass `DISCOVERY_MODE PRE_TEST` (defers discovery to test time instead of build time) or set `WORKING_DIRECTORY` to wherever the DLLs land.