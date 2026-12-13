Use GoogleTest's CMake integration rather than plain `add_test`, since it discovers individual test cases automatically:

```cmake
enable_testing()

add_executable(unit_tests test_main.cpp)
target_link_libraries(unit_tests PRIVATE GTest::gtest GTest::gtest_main)

include(GoogleTest)
gtest_discover_tests(unit_tests)
```

Notes:

- `enable_testing()` must be called in the top-level `CMakeLists.txt` (or at least before the directory where you register tests) for CTest to work at all.
- `include(GoogleTest)` pulls in the module that provides `gtest_discover_tests`, which is bundled with CMake (≥3.10) — no FetchContent/extra install needed beyond CMake itself.
- `gtest_discover_tests` runs the built test binary at build/test time to enumerate individual `TEST()`/`TEST_F()` cases and registers each as its own CTest entry (e.g. `MySuite.MyCase`), rather than one monolithic `unit_tests` test. This gives you per-case pass/fail in `ctest` output and lets you filter with `ctest -R`.
- If you're fetching GoogleTest via `FetchContent`, link against `gtest_main` (as shown) so you don't need your own `main()`; if you link just `gtest`, you'll need to provide `main()` yourself and call `gtest_discover_tests` the same way.
- Alternative: `gtest_add_tests(TARGET unit_tests)` is an older macro that parses source files at configure time instead of running the binary — `gtest_discover_tests` is the recommended modern approach since it doesn't require re-configuring when you add/rename tests.

Then run `ctest` (or `ctest --output-on-failure`) from the build directory to execute them.