# Kernel Memory Omega Port Verification

Standalone verification harness for the pure-Omega port of Cathedral's kernel
core physical memory inventory, reclaiming frame allocator, physical kernel
image / PE32+ validators, and x86-64 4-level page-table cloning/sharing/region
policy (`source/kernel/core/memory/{inventory,allocator,image,pe_image,page_tables}.omg`),
mirroring every unit test in `source-rs/kernel/core/memory/{inventory.rs,tests.rs}`,
`source-rs/kernel/arch/memory/image.rs`, `source-rs/kernel/boot/uefi/firmware/image_test.rs`,
`source-rs/kernel/arch/isa/x86_64/memory/{inherited_test.rs,shared_test.rs}`, and
`source-rs/kernel/arch/isa/x86_64/user/memory/regions_test.rs`:

1. Bad geometry and reserved-overlap rejection without mutating inventory.
2. Reverse-order adjacent region acceptance up to `MAX_MEMORY_REGIONS = 256` and capacity refusal.
3. Bootstrap bump allocation skipping physical page zero and reserved regions without reuse.
4. Empty inventory exhaustion and pre-reclamation release refusal (`NotEnabled`).
5. Multi-word bitmap reclamation, permanent boot-frame pinning, invalid/reserved/null/double-free rejection, frame reuse, and allocation accounting.
6. Physical kernel image section validation (W^X, overlap, page alignment, overflow, and permission queries).
7. Relocated PE32+ image parsing (valid multi-section images, bad MZ/PE/PE32+ magic, section alignment, header bounds, W^X, overlap, and missing executable sections).
8. x86-64 inherited 4-level page-table cloning (huge-page W^X splitting with PAT bit-12→bit-7 preservation) and identity-mapped GLOBAL kernel image sharing while keeping firmware aliases per-root.
9. Atomic two-phase user reserved-region installation, huge-leaf collision refusal, write-sealing, and unmapping.
