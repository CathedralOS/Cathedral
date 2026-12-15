# Early ownership charters

Historical implementation record. Use the [current architecture](../../architecture/repository_layout.md) for active paths.

## Early contract scope

[Source](../../../source/contracts/)

**Scope.** The frozen ABI everything targets: capability vocabulary, the
kernel/syscall surface, IPC wire schemas, the boot handoff, the component +
manifest format, the checker's admission contract. Foreign ABIs Cathedral must
match at a boundary (the UEFI hand-off, later PCI/ACPI shapes) also live here —
transcribed from primary specs or licensed upstream representations as plain
`data` given byte layout by a layout policy at the use site. Licensed translations
retain a `PORT.md` source map and notices under the
[porting policy](../../architecture/prior_art_and_hardware_facts.md).

**Depends on.** Nothing. `contracts/` is a root of the reach graph — everything
depends on it; it depends on nothing.

**Non-goals.** No executing behavior beyond the definitions themselves; no
implementations (those live in `core/`, `services/`, `drivers/`). Contracts are
*what everyone agrees on*, not *what anyone does*.

**Evolution.** Changes only by the versioned-interface discipline (additive +
migrated, never redefined in place). A change here redefines the platform.

The [update contract](../../spec/execution/updates.md) separates installation
from activation. Update-control requests use ordinary supplied IPC/notification
rights, not a new privileged update signal. Their eventual wire format must
distinguish notification submission, component readiness and kernel lifecycle
observations without requiring universal live-adoption acknowledgements. Kernel
contracts expose enforcement; service contracts own orchestration and its failures.

**Status (2026-07-02).** In-progress: `uefi/` (the milestone-1 boot hand-off ABI).

## Early boot scope

[Source](../../../source/kernel/boot/)

**Scope.** The firmware seam, below `core/`. Per-firmware loaders that receive
control from firmware and construct the machine state `core/` expects. `uefi/` is
the Omega UEFI application (the milestone-1 entry). Boot code lives in a
different reality — pre-capability, different memory rules, possibly a restricted
subset of Omega — so it stays out of `core/` and never pollutes the proved
kernel's invariants.

**Depends on.** Shared `contracts/` and `foundation/`, plus explicitly selected
kernel providers. The current UEFI build selects `kernel/core`'s checked extent
provider. Boot composes the machine state promised by the handoff; it does not
make kernel mechanisms firmware-dependent. The handoff contract remains owned
by the core side and implemented by boot.

The [firmware compatibility contract](../../spec/boot/firmware_compatibility.md)
keeps AML outside boot and the kernel. The [UEFI adapter](../../../source/kernel/boot/uefi/firmware/acpi/q35_tables.omg)
can retain a bounded table copy alongside the PCI source observed before
firmware exit. The [handoff](../../architecture/kernel/boot.md#retained-boot-record) carries inert bytes.
Only a separately granted userspace driver evaluates firmware methods.

**Non-goals.** No device drivers (those are `drivers/`), no capability-holding
service logic. Boot's job ends the moment control transfers to `core/` with the
capability world constructed — the single most important documented boundary in
the repository.

**Status (2026-08-12).** In-progress: `uefi/` boots the Omega image under
QEMU/OVMF, obtains and validates the runtime-strided memory map, refreshes the
whole map/key transaction once when `ExitBootServices` rejects a stale key,
admits one receipt-backed root extent after success, reports it through the
16550, and parks while retaining the root. Its fixed 64-KiB bootstrap storage
advertises 16 KiB first and grows once on exact `EFI_BUFFER_TOO_SMALL`, without
allocation or authority creation. The byte view has an explicit 8-byte
alignment anchor, and map acceptance requires an aligned stride and exact
descriptor count before typed traversal, as well as the exact supported UEFI
descriptor revision. Before any Boot Services dispatch, the enclosing system
table and Boot Services table must carry their standard signatures, agree on a
well-formed UEFI revision at or above the x86-64 profile's 2.0 floor, advertise
headers covering every field Cathedral reads, and keep the common reserved
header field zero; malformed table metadata parks without a firmware call.
Whole-table CRC validation remains outstanding.
The serial report is exact through 99,999 MiB and emits the honest bounded form
`99999+ MiB` for larger roots, so its five-digit formatter cannot wrap into
non-digit bytes. Page-to-MiB conversion saturates at 100,000 rounds because no
larger exact value affects that report. Each FIFO-readiness wait is capped at
1,000,000 status reads; exhaustion abandons the optional report and parks while
retaining the root.
Repeated stale-key rejection fails closed rather than looping indefinitely.
Before exiting firmware it excludes runtime-marked, hot-pluggable, and
specific-purpose descriptors and rejects an empty, unaligned,
page-count-overflowing, or non-representable conventional span. A second
full-map pass also requires every descriptor to have aligned, representable
physical and virtual geometry and a valid standard/OEM/OS-loader memory type,
permits only revision-1 standard/ISA attribute bits, requires
ISA-specific bits to carry their validity flag, and requires every other
physical range to be disjoint from the selected span. The exact
validated length then flows into the admitted grant. The generated target-entry
bridge, physical-entry-to-semantic adapter, occurrence-scoped
external-custody receipt, physical-space/right/backing facts, and actual
handoff into the proved core remain outstanding. The current
`ExtentRootProvider::grant` over checked geometry is a transitional
qualification milestone, not the final UEFI ownership-transfer contract.

## Shared kernel core

[Source](../../../source/kernel/core/)

Core owns firmware- and ISA-neutral enforcement. Its intended scope includes
memory ownership, scheduling, IPC, admission and task lifetime; most of that
still exists only in the Rust reference. Do not infer implementation from this
charter. Component update and recovery policy belongs to the component owner,
following the [ownership contract](../../spec/execution/updates.md#enforcement-and-orchestration).

The boot and interrupt builds import the memory and timing packages independently.

- [memory/extent.omg](../../../source/kernel/core/memory/extent.omg) supplies the explicitly selected
  `ExtentRootProvider`; [boot geometry policy](../../../source/kernel/boot/policy/geometry/geometry.omg) checks separation of
  boot image/storage candidates before the firmware owner grants them.
- [timing/wake.omg](../../../source/kernel/core/timing/wake.omg) records an observed time, publishes a
  coalescing wake and lets an ordinary task claim it. It does not capture the
  hardware clock, install an interrupt or run a scheduler.

Core has no package dependency on firmware, ISA, board or distribution code.
Numeric geometry is not backing authority. The boot build selects the root
provider and remains responsible for firmware provenance and successful handoff.
The [timer wake canary](../../tools/checks/canaries.md#timer-ownership-and-wake-delivery) checks
publication, coalescing, and consumption on the host. The [boot qualification](../../boot/omega_uefi_qualification.md) records installed interrupt delivery separately.

Current Omega refuses the memory package at `CathedralExtentRootProvider::grant`
because the checker cannot establish `Extent::Granted` on the returned value.
On Omega `115110a7f27762f672e95686aca36d03cfb464f6`, reproduce from the
Cathedral root with `omega packages update --project source/kernel/core/memory --target uefi_x86_64`.
The same adapter fails in an application that explicitly selects and admits the
provider. The [older extent canary](../../tools/checks/canaries.md#memory-and-firmware)
records the receipt evidence required at this boundary.

CPU translation encoding, interrupt ABI/stack policy and fatal exception records
belong to [arch/isa/x86_64](../../architecture/kernel/machines.md#x86-64-mechanisms). PIC/PIT setup belongs to
[arch/board/pc](../../architecture/kernel/machines.md#pc-board-mechanisms). The [architecture history](architecture.md#architecture-prototype-history)
preserves the older implementation/proof notes; current verification is recorded
in [the handoff](../../../TASKS_RUST.md).
