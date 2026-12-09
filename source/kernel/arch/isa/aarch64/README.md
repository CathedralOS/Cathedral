# AArch64 ISA policies

Pure-Omega AArch64 EL1/EL0 architecture policies mirrored from
`source-rs/kernel/arch/isa/aarch64/`:

- [stacks.omg](stacks.omg): guarded 64-KiB EL1 kernel task stack slots at
  `0x0000_0100_0000_0000` (2-MiB stride, 64 slots, low/high guard pages).
- [context.omg](context.omg): 800-byte 16-byte-aligned saved-register ABI
  matching `entry.S`, initial EL1h/EL0t contexts, Cathedral AArch64 syscall
  argument extraction (`x8`, `x0..x2`), and synchronous/IRQ/BRK/SVC trap
  classification.
- [boot_policy.omg](boot_policy.omg): 4-KiB 48-bit stage-1 translation
  descriptors, EL1/40-bit-PA/4-KiB-granule CPU profile gating, `MAIR_EL1` /
  `TCR_EL1` / `SCTLR_EL1.M|WXN` configuration, W^X kernel image leaf flags
  (preserving `UXN` while clearing `PXN` only for executable sections),
  boot virtual layout geometry, and overflow-safe `CNTVCT_EL0` microsecond
  conversion + 100 Hz virtual timer reload.
- [user_memory.omg](user_memory.omg): EL0 page and contiguous region flags
  (always `PXN`), descriptor sealing, 48-bit user VA bounds checks, 2-MiB
  leaf-table window splitting and reservation counting, framebuffer refusal,
  and single-CPU `ENTRY_ROOT`/`RETURN_ROOT` session state transitions.

Instruction leaves (`ttbr0_el1`, `vbar_el1`, `eret`, `dc cvau`, `ic iallu`)
await Omega's `uefi_arm64` target and AArch64 privileged assembly catalog.
