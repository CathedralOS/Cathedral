# Phase 1: Firmware and Handoff

> What runs before the kernel, what it hands over, and why the kernel image lives outside the content-addressed store. Part of the [boot sequence](boot_sequence.md). Planned, not yet implemented.

## What firmware does

At power-on, platform firmware brings up enough hardware to load an OS image. In this profile it runs UEFI (Unified Extensible Firmware Interface), locates Cathedral on the ESP (EFI System Partition), and launches it as an EFI executable. UEFI understands the ESP's FAT filesystem and PE/COFF binaries, not Cathedral's content-addressed store, so the kernel image must live outside the store.

That gives boot two fixed anchors solving the same bootstrap problem at two layers: the ESP lets firmware find the kernel, and the superblock ([phase 4](04_mounting_the_store.md)) lets the kernel enter the object store.

## What it hands the kernel

Through the standard image handle, System Table, configuration tables, and protocols, firmware supplies:

- **The boot device.** The drive the kernel loaded from, so the kernel knows where to look for the superblock.
- **A memory map.** Which physical RAM exists and which ranges are reserved. The kernel must grab this before leaving firmware services.
- **Hardware description.** Tables describing attached hardware: ACPI (Advanced Configuration and Power Interface) on x86, a device tree on ARM.
- **Temporary services.** Boot-time allocation, protocol lookup, image and device access, and other UEFI Boot Services, valid until Cathedral calls `ExitBootServices()` ([phase 2](02_kernel_entry.md)).

That is the raw UEFI ABI; it does not pass Omega resource proofs. A target adapter reads the geometry and results through standard UEFI calls, then crosses Cathedral's semantic entry with explicit evidence for every resource it transfers or borrows. See the [UEFI entry-handoff specification](../spec/boot/uefi_entry_handoff.md).

## The first link of the trust chain

With Secure Boot, firmware checks the kernel image's cryptographic signature before running it. That starts the chain [phase 7](07_trust_and_measurement.md) extends: firmware vouches for the kernel, and the kernel vouches for the store and the components it loads.

## External and Cathedral-authored firmware

Cathedral must boot on existing UEFI implementations that meet a supported
[platform profile](../spec/boot/firmware_compatibility.md). That path relies on explicit trust assumptions. Checked boot code can reject malformed tables, but it cannot prove that external firmware really owns the RAM it reports or honors its lifetime promises.

The first Omega-authored UEFI implementation will start at
[QEMU q35 reset](../spec/boot/uefi_entry_handoff.md#qemu-q35-reset-authority).
Its `build.omg` makes the machine assumptions explicit. At reset, firmware
receives the authority to begin board initialization. It must then account
for the memory and device rights it uses or passes on. This lets us check
the handoff while still relying on QEMU to honor its machine contract.

Both paths run the same Cathedral EFI binary through the standard UEFI ABI. An integrated build may also test a direct semantic handoff, without replacing the standard-ABI test.

## Next

[Phase 2: Early kernel bring-up](02_kernel_entry.md).
