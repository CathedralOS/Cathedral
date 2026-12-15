# Archived specification status and bring-up notes

Non-normative historical snapshot demoted from `wiki/spec/` so specification
pages describe only Cathedral's ideal target contracts. Track active remaining
work in [`TASKS.md`](../../../TASKS.md) and [`TASKS_RUST.md`](../../../TASKS_RUST.md).

## Previous status summary (from `wiki/spec/README.md`)

## Status model

Every specification page reports three independent facts:

- **Contract status** is `Current` for accepted rules. Put candidate rules in
  [proposals](../../proposals/README.md), not under `spec/`.
- **Specification coverage** is `Partial` or `Covered`. `Partial` means the
  stated rules are accepted, but the page does not yet cover the entire subject.
- **Implementation coverage** is `None`, `Partial`, or `Complete`, with links to
  the evidence behind that rating.

`Covered` is a strong claim: the page must define the complete boundary of the
subject. A current specification may come before its implementation.

## Current specification subjects

| Subject | Specification | Specification coverage | Implementation coverage |
| --- | --- | --- | --- |
| UEFI physical entry and Cathedral semantic handoff | [UEFI physical entry and Cathedral semantic handoff](../../spec/boot/uefi_entry_handoff.md) | Partial | Partial |
| UEFI boot-services ownership transition | [UEFI boot-services ownership transition](../../spec/boot/uefi_boot_services.md) | Partial | Partial |
| Initial root extent | [Initial root extent](../../spec/resources/root_extent.md) | Partial | Partial |
| Execution budgets and service work | [Execution budgets](../../spec/resources/execution_budgets.md) | Partial | Partial |
| Backing allocation, hierarchical budgets, and allocator delegation | [Memory budgets](../../spec/resources/memory_budgets.md) | Partial | Partial |
| Realms and objects: copies, paths, and hierarchy metadata | [Realms and objects](../../spec/storage/realms_and_objects.md) | Partial | Partial |
| Object-rooted live watches and durable capture on transaction commit | [Change watches](../../spec/storage/change_watches.md) | Partial | None |
| Explicit revision prerequisites and atomic multi-object mutations | [Atomic storage batches](../../spec/storage/atomic_batches.md) | Partial | None |
| Reference deletion, retention policy, and scoped cryptographic erasure | [Deletion and erasure](../../spec/storage/deletion_and_erasure.md) | Partial | None |
| Components and matrices: policy ownership and granted authority | [Components and matrices](../../spec/execution/components_and_matrices.md) | Partial | Partial |
| Independent installation, notification, and component-owned activation | [Installation and activation](../../spec/execution/updates.md) | Partial | None |
| Hardware separation and removal of PCC single-address-space isolation | [Program isolation](../../spec/execution/isolation.md) | Partial | Partial |
| Scoped coordination and checked shared-memory IPC | [Coordination and IPC](../../spec/communication/ipc.md) | Partial | Partial |
| Capability-controlled signals, waits, and combined signal-and-wait | [Notifications and parking](../../spec/execution/notifications.md) | Partial | None |
| Replaceable desktop programs and protected outer recovery chrome | [Compositor and seat](../../spec/human_surface/compositor_and_seat.md) | Partial | Partial |
| Scoped input delivery, representations, targets, and mappings | [Input delivery and interaction](../../spec/human_surface/input.md) | Partial | Partial |
| Logical input channels, stable identity, and scoped discovery | [Input channels and discovery](../../spec/human_surface/input_channels.md) | Partial | None |
| Exclusive focus-group control, recursive local selection, and input transitions | [Focus groups and routes](../../spec/human_surface/focus_routes.md) | Partial | Partial |
| Owner-managed placement, rendering demand, scoped fullscreen, and backends | [Rendering and presentation](../../spec/human_surface/rendering.md) | Partial | Partial |
| Authorized image versions, local/remote backing, and safe reclamation | [Rendering resources](../../spec/human_surface/rendering_resources.md) | Partial | Partial |
| Shared-buffer playback, policy hierarchy, and final mixing | [Audio playback](../../spec/human_surface/audio.md) | Partial | None |

## Owned but unwritten subjects

This table assigns specification owners. An empty page is not a contract. It
covers the frozen-semantics subjects from the
[governance design](../../design/part_7_governance/04_governance_and_extension_boundaries.md)
and the active hardware frontier.

| Subject | Intended specification owner | Current design owner | Implementation state |
| --- | --- | --- | --- |
| Capability meaning, delegation, attenuation, redemption, and revocation | `spec/authority/capabilities.md` | [Capability model](../../design/part_1_authority/00_capability_model.md) and [lifecycle](../../design/part_1_authority/01_capability_lifecycle.md) | Not started |
| Package closure and component manifest | `spec/packages/package_and_manifest.md` | [Package system](../../design/part_5_lifecycle/00_package_system.md) | Not started |
| Driver contract | `spec/devices/drivers.md` | [Driver model](../../design/part_5_lifecycle/02_driver_model.md) | Hardware fact packages only |
| Checker and installation admission | `spec/admission/checker.md` | [Kernel architecture](../../design/part_5_lifecycle/04_kernel_architecture.md) | Partial Omega admission path |
| x86-64 page-table, exception, interrupt, and timer bootstrap policy | `spec/architecture/x86_64_bootstrap.md` | [Hardware foundation profile](../../design/part_0_foundations/03_hardware_foundation_profile.md) | Pure policy and validation helpers; not yet installed |

## Transitional UEFI boot boundary (archived from `uefi_entry_handoff.md`)

### Current implementation boundary

Until Omega ships `UEFI-PHYSICAL-ENTRY`, Cathedral's checked source still uses
`CathedralBootstrap` for its local `UefiPhysicalEntry` trait and binds
`Kernel::start(image, initial_storage)` to the two-root `ProgramStorageEntry`
slot, copying the boot record into initial storage before transferring both
roots. Once `uefi_x86_64::PhysicalEntry` and the three-state `EfiBootSession`
land in Omega, `source/kernel/boot/uefi/` will bind `PhysicalEntry` directly and
pass the boot record as typed arguments into the kernel continuation.

A [fresh QEMU/OVMF image](../../boot/omega_uefi_qualification.md) reached all
fifteen ordered markers, including the post-handoff memory and mapping checks,
and the published-compiler repeat passed. A fresh negative image with one wrong
readback expectation reached `Mapping retired`, omitted `Mapping checked`, and
failed the unchanged harness as required. These runs do not independently prove
every admitted provider premise or qualify real hardware. The current
`ExtentRootProvider::grant` route is a transitional admitted boundary, not
general permission to grant caller-constructed geometry.

Implementation coverage becomes complete only when one replayable evidence chain
joins the selected physical entry, adapter operations, external or
checked-provider premises, semantic carriers, failure returns, and
resource-establishment occurrences.

### Conformance evidence

- Cathedral's current physical declarations live in
  [`source/contracts/uefi`](../../../source/contracts/uefi/firmware/uefi.omg).
- The selected physical adapter is
  [`main.omg`](../../../source/kernel/boot/uefi/main.omg), and the separate
  semantic continuation is
  [`lab/memory/main.omg`](../../../source/kernel/boot/uefi/lab/memory/main.omg).
- The current post-entry firmware transition lives in
  [`source/kernel/boot/uefi/firmware/ownership/ownership.omg`](../../../source/kernel/boot/uefi/firmware/ownership/ownership.omg).
- Omega owns the generic
  [UEFI entry and firmware handoff](https://github.com/CathedralOS/Omega/blob/main/wiki/spec/build/uefi_entry.md),
  [authority establishment](https://github.com/CathedralOS/Omega/blob/main/wiki/spec/resources/authority.md),
  and [extent](https://github.com/CathedralOS/Omega/blob/main/wiki/spec/resources/extents.md)
  rules.
