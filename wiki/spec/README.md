# Cathedral specification

This directory holds Cathedral's accepted contracts, grouped by subject. Pages
state definitions, rules, state transitions, failure outcomes, and conformance
evidence as needed. The specification is neither complete nor fully formalized.

Unwritten subjects are unspecified even when a design chapter outlines an
intended direction. Partially covered subjects are normative only for the rules
they state. Implementation details live beside the code.

## Status model

Every specification page reports three independent facts:

- **Contract status** is `Current` for accepted rules. Put candidate rules in
  [proposals](../proposals/README.md), not under `spec/`.
- **Specification coverage** is `Partial` or `Covered`. `Partial` means the
  stated rules are accepted, but the page does not yet cover the entire subject.
- **Implementation coverage** is `None`, `Partial`, or `Complete`, with links to
  the evidence behind that rating.

`Covered` is a strong claim: the page must define the complete boundary of the
subject. A current specification may come before its implementation.

## Current specification subjects

| Subject | Specification | Specification coverage | Implementation coverage |
| --- | --- | --- | --- |
| UEFI physical entry and Cathedral semantic handoff | [UEFI physical entry and Cathedral semantic handoff](boot/uefi_entry_handoff.md) | Partial | Partial |
| UEFI boot-services ownership transition | [UEFI boot-services ownership transition](boot/uefi_boot_services.md) | Partial | Partial |
| Initial root extent | [Initial root extent](resources/root_extent.md) | Partial | Partial |
| Execution budgets and service work | [Execution budgets](resources/execution_budgets.md) | Partial | Partial |
| Backing allocation, hierarchical budgets, and allocator delegation | [Memory budgets](resources/memory_budgets.md) | Partial | Partial |
| Realms and objects: copies, paths, and hierarchy metadata | [Realms and objects](storage/realms_and_objects.md) | Partial | Partial |
| Object-rooted live watches and durable capture on transaction commit | [Change watches](storage/change_watches.md) | Partial | None |
| Explicit revision prerequisites and atomic multi-object mutations | [Atomic storage batches](storage/atomic_batches.md) | Partial | None |
| Reference deletion, retention policy, and scoped cryptographic erasure | [Deletion and erasure](storage/deletion_and_erasure.md) | Partial | None |
| Components and matrices: policy ownership and granted authority | [Components and matrices](execution/components_and_matrices.md) | Partial | Partial |
| Independent installation, notification, and component-owned activation | [Installation and activation](execution/updates.md) | Partial | None |
| Hardware separation and removal of PCC single-address-space isolation | [Program isolation](execution/isolation.md) | Partial | Partial |
| Scoped coordination and checked shared-memory IPC | [Coordination and IPC](communication/ipc.md) | Partial | Partial |
| Capability-controlled signals, waits, and combined signal-and-wait | [Notifications and parking](execution/notifications.md) | Partial | None |
| Replaceable desktop programs and protected outer recovery chrome | [Compositor and seat](human_surface/compositor_and_seat.md) | Partial | Partial |
| Scoped input delivery, representations, targets, and mappings | [Input delivery and interaction](human_surface/input.md) | Partial | Partial |
| Logical input channels, stable identity, and scoped discovery | [Input channels and discovery](human_surface/input_channels.md) | Partial | None |
| Exclusive focus-group control, recursive local selection, and input transitions | [Focus groups and routes](human_surface/focus_routes.md) | Partial | Partial |
| Owner-managed placement, rendering demand, scoped fullscreen, and backends | [Rendering and presentation](human_surface/rendering.md) | Partial | Partial |
| Authorized image versions, local/remote backing, and safe reclamation | [Rendering resources](human_surface/rendering_resources.md) | Partial | Partial |
| Shared-buffer playback, policy hierarchy, and final mixing | [Audio playback](human_surface/audio.md) | Partial | None |

## Owned but unwritten subjects

This table assigns specification owners. An empty page is not a contract. It
covers the frozen-semantics subjects from the
[governance design](../design/part_7_governance/04_governance_and_extension_boundaries.md)
and the active hardware frontier.

| Subject | Intended specification owner | Current design owner | Implementation state |
| --- | --- | --- | --- |
| Capability meaning, delegation, attenuation, redemption, and revocation | `spec/authority/capabilities.md` | [Capability model](../design/part_1_authority/00_capability_model.md) and [lifecycle](../design/part_1_authority/01_capability_lifecycle.md) | Not started |
| Package closure and component manifest | `spec/packages/package_and_manifest.md` | [Package system](../design/part_5_lifecycle/00_package_system.md) | Not started |
| Driver contract | `spec/devices/drivers.md` | [Driver model](../design/part_5_lifecycle/02_driver_model.md) | Hardware fact packages only |
| Checker and installation admission | `spec/admission/checker.md` | [Kernel architecture](../design/part_5_lifecycle/04_kernel_architecture.md) | Partial Omega admission path |
| x86-64 page-table, exception, interrupt, and timer bootstrap policy | `spec/architecture/x86_64_bootstrap.md` | [Hardware foundation profile](../design/part_0_foundations/03_hardware_foundation_profile.md) | Pure policy and validation helpers; not yet installed |

## Adding or changing a contract

1. Audit existing specification owners and machine-readable contracts.
2. For an accepted rule, update the specification before or alongside its
   implementation.
3. If a requirement exposes an unresolved semantic, compatibility, or trust
   choice, record it in [`OWNER_QUESTIONS.md`](../../OWNER_QUESTIONS.md).
4. Put candidate behavior in [proposals](../proposals/README.md).
5. Link conformance evidence without making generated build output normative.

Specification pages do not carry open-ended design questions, though they may
note exclusions or unestablished claims. Keep alternatives and research in
design docs, proposals, or drafts.
