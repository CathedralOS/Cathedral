# UEFI boot-services ownership transition

## Scope

This contract governs Cathedral's x86-64 transition from the firmware-supplied
EFI System Table through `GetMemoryMap` and `ExitBootServices`. It defines when
the boot path may stop treating firmware as live and establish the
[initial root extent](../resources/root_extent.md).

The [physical-entry and semantic-handoff contract](uefi_entry_handoff.md)
governs how the incoming table and resource evidence reach this stage. Neither a
table pointer nor a successful firmware call grants ambient authority.

This page does not cover the generated target-entry bridge, program-storage root
binding, kernel handoff, UEFI Runtime Services, or recovery after leaving
firmware.

## Table admission

Firmware passes an image handle (inside `EfiBootSession in Active`) and a
reference to `@EfiSystemTable in FirmwareArrival`. The reference shape alone
does not prove the table's runtime fields are valid, and embedded pointer fields
such as `boot_services` remain inert `address`/`Ptr<T>` values. Projecting
`boot_services` into a checked `@BootServicesTable` view for
`FunctionFieldBinding` routes through an admitted, domain-gated
`Extent in Granted` and `|access|::view_extent` anchored to
`EfiBootSession in Active` and `EfiSystemTable in FirmwareArrival`, without
`PointerFieldBinding` or `Unsafe`.

Before calling any Boot Services function, Cathedral must verify all of the
following:

- The System Table carries the standard EFI System Table signature.
- Its revision is at least UEFI 2.0, and its header covers Cathedral's complete
  declared System Table prefix through `ConfigurationTable`.
- Its reserved header field is zero.
- The referenced Boot Services table carries the standard Boot Services
  signature.
- Both tables report the same revision.
- The Boot Services header covers every field through `ExitBootServices` that
  Cathedral binds, and its reserved header field is zero.

If any check fails, Cathedral enters the unowned failure park without calling
Boot Services through the rejected table.

This contract does not require whole-table CRC verification for either table;
consumers must not infer CRC validity from admission.

## Memory-map transaction

The returned map bytes, runtime descriptor stride, descriptor revision, and
`MapKey` form one transaction carried by an `EfiMemoryMapSnapshot`. Cathedral
must never combine a candidate from one transaction with a key or descriptor
metadata from another.

Cathedral provides a fixed 64-KiB buffer aligned to 8 bytes and first offers
16 KiB to `GetMemoryMap`. It may expose the full 64 KiB and retry once only if
the first call returns exact `EFI_BUFFER_TOO_SMALL` with a required size above
16 KiB and at most 64 KiB. Any other failure, or a required size outside that
range, enters the unowned failure park.

Cathedral admits a returned map only when:

- the descriptor revision equals the supported revision (`1`);
- the runtime descriptor stride is between 40 bytes and 64 KiB inclusive and a
  multiple of 8;
- the map size is at least one descriptor and fits within both the advertised
  capacity and the physical 64-KiB buffer; and
- the map size is an exact multiple of the runtime stride.

Traversal steps by the runtime stride, never by the compile-time size of the
known descriptor prefix. Unknown revisions, partial trailing descriptors, or
misaligned strides fail closed before typed traversal selects a candidate.

## Bootstrap-span selection

Cathedral first picks a largest provisional descriptor of kind
`EFI_CONVENTIONAL_MEMORY` that lacks `EFI_MEMORY_RUNTIME`,
`EFI_MEMORY_HOT_PLUGGABLE`, and `EFI_MEMORY_SP`. That descriptor must also meet
all of these conditions:

- its page count is nonzero and multiplies by the 4096-byte page size without
  overflow under the bootstrap bound;
- its physical start is page-aligned; and
- its half-open byte range has a representable one-past end in the `u64`
  bootstrap geometry.

If that largest provisional descriptor fails a later geometry or map-wide audit,
Cathedral fails closed instead of falling back to a smaller span. When multiple
provisional descriptors tie for largest size, the contract attaches no meaning
to which one is selected.

Before leaving firmware, Cathedral audits every descriptor in the same map
transaction. Every descriptor must have:

- a standard memory kind below `EFI_MAX_MEMORY_TYPE`, or an OEM/OS loader kind
  at or above `0x70000000`;
- only supported revision-1 standard and ISA attribute bits, with any
  ISA-specific bits paired with `EFI_MEMORY_ISA_VALID`;
- a nonzero, bounded page count;
- page-aligned physical and virtual starts; and
- representable physical and virtual ranges.

Every descriptor other than the selected record must be strictly disjoint from
the selected physical range. The audit assumes no descriptor ordering. Any local
or map-wide failure enters the unowned failure park and grants no memory
authority.

## Leaving firmware

The raw `ExitBootServices` function-table leaf stays private to the owning
session-transition boundary so neither direct calls nor Build selection can
bypass `EfiBootSession`. `ExitBootServices` consumes both the live
`EfiBootSession` (`Active` on the first attempt, `ExitRetry` on a retry) and the
exact audited `EfiMemoryMapSnapshot` that produced the selected span.

- On `EFI_SUCCESS`, the session moves permanently to
  `BootServicesExited in Exited` paired with the finalized snapshot. The map is
  final, Boot Services are no longer live, returning to firmware is statically
  disallowed, and `BootServicesExited` together with that finalized snapshot
  authorize initial-root `Extent in Granted` establishment for the exact
  selected base and byte length.
- On the first `EFI_INVALID_PARAMETER`, the session moves from `Active` to
  `ExitRetry`—never back to `Active`, because UEFI 2.11 §7.4 allows firmware to
  have already partially shut down non-memory-allocation services. Cathedral
  retires the rejected `EfiMemoryMapSnapshot` (discarding its key, descriptor
  metadata, and selected candidate), limits further Boot Services calls strictly
  to Memory Allocation Services (`GetMemoryMap`, `AllocatePages`, `FreePages`,
  `AllocatePool`, `FreePool`) to obtain a fresh `EfiMemoryMapSnapshot`, and
  retries `ExitBootServices` once. Returning to firmware is disallowed once
  `ExitRetry` begins.
- A second stale-key error, or any other exit failure, retires the snapshot and
  enters the unowned failure park (halt, reset, or abort) instead of returning
  to firmware. The boot path cannot loop indefinitely or grant a root from a
  rejected transaction.

The success path never returns to firmware. The failure park holds no root
extent. The post-success owned park keeps the established root across every
wake.

Successful exit records a lifecycle transition, not open-ended memory authority.
The finalized `EfiMemoryMapSnapshot`, `BootServicesExited` receipt, selection
policy, and retained or excluded ranges must stay linked to any later post-exit
inventory or qualified `Extent in Granted`, preserving the occurrence-scoped
correspondence required by the
[entry-handoff contract](uefi_entry_handoff.md). Reconstructing the same base
and length without that evidence—or from an uncoupled `MapKey`—cannot repeat the
grant. `EfiSystemTable` resides in `EfiRuntimeServicesData` and survives
`ExitBootServices` in physical mode only until the separate one-shot
`RuntimeServices::SetVirtualAddressMap` linear phase boundary.
