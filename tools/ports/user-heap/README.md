# User Heap Hosted Verification Suite

Exercises `source/platform/libraries/user-heap` (`cathedral_user_heap`) across
all three test scenarios from `source-rs/platform/libraries/user-heap/tests.rs`:
1. Funded extent alignment (4096-byte aligned allocations), exhaustion, reverse-order deallocation, and full hole coalescing.
2. Mixed allocation lifetimes, non-overlapping reuse, and oversized request refusal with failure accounting.
3. Multi-extent overflow routing across `MAX_EXTENTS = 4` extents, overlap/uninitialized/exhaustion rejection, and deallocation back to the owning extent.

```bash
omega run --target linux_x86_64 tools/ports/user-heap/build.omg
omega --build-dir /tmp/uh_build --target linux_x86_64 tools/ports/user-heap/build.omg
/tmp/uh_build/omega-program
```
