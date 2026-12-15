# Cathedral specification

This directory holds Cathedral's target contracts, grouped by subject. Pages
state definitions, rules, state transitions, authority boundaries, and failure
outcomes. Remaining implementation work lives in [`TASKS.md`](../../TASKS.md)
and [`TASKS_RUST.md`](../../TASKS_RUST.md); archived historical status notes
live in [deprecated specification notes](../drafts/deprecated/README.md).

Unwritten subjects are unspecified even when a design chapter outlines an
intended direction. Each specification page is normative for the rules it
states. Implementation guides live under [architecture](../architecture/repository_layout.md).

## Find a contract

| Subject | Implementation guide |
| --- | --- |
| [Boot and resources](#boot-and-resources) | [Kernel entry and resource owners](../architecture/kernel/index.md) |
| [Storage](#storage) | [Platform storage stack](../architecture/platform/storage.md) and [distribution documents](../architecture/distribution/documents.md) |
| [Execution and communication](#execution-and-communication) | [Kernel runtime](../architecture/kernel/runtime.md), [platform protocol bindings](../architecture/platform/protocols.md) and [Matrix process](../architecture/distribution/workspace.md) |
| [Desktop, input and rendering](#desktop-input-and-rendering) | [Platform providers](../architecture/platform/index.md) and [desktop composition](../architecture/distribution/index.md) |

A contract can involve several owners. The guide links identify where the
current implementation makes each decision. They do not change the rules.
See [unwritten subjects](#owned-but-unwritten-subjects) for open coverage.

### Boot and resources

| Subject | Specification |
| --- | --- |
| UEFI physical entry and Cathedral semantic handoff | [UEFI physical entry and Cathedral semantic handoff](boot/uefi_entry_handoff.md) |
| UEFI boot-services ownership transition | [UEFI boot-services ownership transition](boot/uefi_boot_services.md) |
| Hardware qualification and ACPI identity | [Firmware compatibility](boot/firmware_compatibility.md) |
| Initial root extent | [Initial root extent](resources/root_extent.md) |
| Execution budgets and service work | [Execution budgets](resources/execution_budgets.md) |
| Backing allocation, hierarchical budgets, and allocator delegation | [Memory budgets](resources/memory_budgets.md) |

### Storage

| Subject | Specification |
| --- | --- |
| Realms and objects: copies, paths, and hierarchy metadata | [Realms and objects](storage/realms_and_objects.md) |
| Object-rooted live watches and durable capture on transaction commit | [Change watches](storage/change_watches.md) |
| Explicit revision prerequisites and atomic multi-object mutations | [Atomic storage batches](storage/atomic_batches.md) |
| Reference deletion, retention policy, and scoped cryptographic erasure | [Deletion and erasure](storage/deletion_and_erasure.md) |

### Execution and communication

| Subject | Specification |
| --- | --- |
| Components and matrices: policy ownership and granted authority | [Components and matrices](execution/components_and_matrices.md) |
| Native program images, execution ABI and ELF compatibility | [Native Cathedral executables](execution/executables.md) |
| Independent installation, notification, and component-owned activation | [Installation and activation](execution/updates.md) |
| Hardware program isolation | [Program isolation](execution/isolation.md) |
| Scoped coordination and checked shared-memory IPC | [Coordination and IPC](communication/ipc.md) |
| Capability-controlled signals, waits, and combined signal-and-wait | [Notifications and parking](execution/notifications.md) |

### Desktop, input and rendering

| Subject | Specification |
| --- | --- |
| Replaceable desktop programs and protected outer recovery chrome | [Compositor and seat](human_surface/compositor_and_seat.md) |
| File explorer replacement, discovery and launch | [Files role](human_surface/compositor_and_seat.md#files-role) and [capability requests](execution/components_and_matrices.md#capability-requests) |
| Scoped input delivery, representations, targets, and mappings | [Input delivery and interaction](human_surface/input.md) |
| Logical input channels, stable identity, and scoped discovery | [Input channels and discovery](human_surface/input_channels.md) |
| Exclusive focus-group control, recursive local selection, and input transitions | [Focus groups and routes](human_surface/focus_routes.md) |
| Owner-managed placement, rendering demand, scoped fullscreen, and backends | [Rendering and presentation](human_surface/rendering.md) |
| Authorized image versions, local/remote backing, and safe reclamation | [Rendering resources](human_surface/rendering_resources.md) |
| Shared-buffer playback, policy hierarchy, and final mixing | [Audio playback](human_surface/audio.md) |

## Owned but unwritten subjects

This table assigns specification owners. An empty page is not a contract. It
covers the frozen-semantics subjects from the
[governance design](../design/part_7_governance/04_governance_and_extension_boundaries.md)
and hardware bootstrap.

| Subject | Intended specification owner | Design owner |
| --- | --- | --- |
| Capability meaning, delegation, attenuation, redemption, and revocation | `spec/authority/capabilities.md` | [Capability model](../design/part_1_authority/00_capability_model.md) and [lifecycle](../design/part_1_authority/01_capability_lifecycle.md) |
| Package closure and component manifest | `spec/packages/package_and_manifest.md` | [Package system](../design/part_5_lifecycle/00_package_system.md) |
| Driver contract | `spec/devices/drivers.md` | [Driver model](../design/part_5_lifecycle/02_driver_model.md) |
| Checker and installation admission | `spec/admission/checker.md` | [Kernel architecture](../design/part_5_lifecycle/04_kernel_architecture.md) |
| x86-64 page-table, exception, interrupt, and timer bootstrap policy | `spec/architecture/x86_64_bootstrap.md` | [Hardware foundation profile](../design/part_0_foundations/03_hardware_foundation_profile.md) |

## Adding or changing a contract

1. Audit existing specification owners and machine-readable contracts.
2. For an accepted rule, update the specification before or alongside its
   implementation.
3. Escalate unresolved semantic, compatibility, or trust choices before adding
   them to `spec/`.
4. Put candidate behavior in [proposals](../proposals/README.md).

Specification pages state target behavior and explicit exclusions rather than
open-ended design questions or implementation status. Keep alternatives and
research in design docs, proposals, or drafts.
