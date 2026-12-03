# User Heap

Pure-Omega port of `source-rs/platform/libraries/user-heap`.

Opt-in first-fit coalescing heap allocator over up to `MAX_EXTENTS = 4`
explicitly funded, non-overlapping memory grants. Performs zero hidden
growth or syscalls, enforces alignment, overlap, and extent bounds, and
tracks live/peak/largest/failure accounting.
