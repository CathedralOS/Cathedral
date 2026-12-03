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
- `image.omg`: physical kernel image section permission validator (`ImageRange`,
  `Permissions`, `ImageSection`, `KernelImage`), enforcing page alignment, W^X,
  disjoint non-overflowing sections, and per-page permission lookup, matching
  `source-rs/kernel/arch/memory/image.rs`.
- `pe_image.omg`: relocated PE32+ image parser (`pe_image_parse`) checking MZ/PE
  signatures, section alignment, header bounds, page-rounded section ranges, and
  executable section presence, matching `source-rs/kernel/boot/uefi/firmware/image.rs`.
- `page_tables.omg`: allocation-free x86-64 4-level page-table arena (`PageTableArena`)
  implementing inherited table cloning with huge-page W^X splitting and PAT bit
  preservation (`inherited.rs`), identity-mapped GLOBAL image sharing (`shared.rs`),
  and atomic two-phase reserved user-region install/seal/unmap (`user/memory/regions.rs`).
