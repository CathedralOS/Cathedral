# Kernel Core Memory (`cathedral_kernel_memory`)

Firmware-neutral physical memory authority, boot inventory validation, and
bootstrap/reclaiming frame accounting:

- `extent.omg`: root `ExtentRootProvider` checked adapter (`CathedralExtentRootProvider`).
- `inventory.omg`: core-owned physical memory inventory (`BootMemory`, up to
  `MAX_MEMORY_REGIONS = 256` validated disjoint, page-aligned, non-overflowing
  `Usable`/`Reserved` regions), matching `source-rs/kernel/core/memory/inventory.rs`.
- `allocator.omg`: allocation-free bootstrap bump allocator transitioning once
  into a fixed-bitmap reclaiming `FrameAllocator` (pinning boot frames permanently,
  skipping reserved regions and physical page zero, and rejecting invalid, permanent,
  and double-free releases), matching `source-rs/kernel/core/memory/memory.rs`.
