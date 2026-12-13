# Why we moved the build to Linux runners

The macOS runners cost us 40 minutes a day in queue time last quarter, so in
October we moved the build to Linux. Total CI time dropped from 22 minutes to
9. The one thing we lost is the notarisation step, which still runs on a Mac
once per release.

I expected the Verilator build to be the hard part. It wasn't. The slow bit
was a test that read a file path with a backslash in it (Windows habit, my
fault). Fixing it took an afternoon.

If you need the old pipeline, it's tagged `ci-macos-final`. Ask Priya before
you re-enable it: she owns the runner budget.
