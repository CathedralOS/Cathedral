# UEFI physical entry and Cathedral semantic handoff

| Field | Value |
| --- | --- |
| Contract status | Current |
| Specification coverage | Partial |
| Implementation coverage | Partial |
| Last reviewed | 2026-12-03 |

## Scope

This contract separates the standard UEFI application entry from Cathedral's
authority-bearing boot handoff. UEFI owns the physical ABI and firmware
service semantics. Cathedral owns its boot loader, memory-map policy, and
kernel continuation. An explicit boundary contract joins arrival to checked
Cathedral code without extending the UEFI ABI or turning address-shaped data
into authority by construction.

This page specifies the separation and evidence flow. It does not yet fix the
complete Cathedral kernel boot-record schema, the final image and
bootstrap-storage rights, UEFI Runtime Services policy, or the complete
post-exit machine inventory.

## Two distinct boundaries

The physical boundary is the UEFI application entry defined by the selected
UEFI profile (`uefi_x86_64::PhysicalEntry`, ratified under Omega's
`uefi-physical-entry-session` decision on 2026-12-03). On x86-64 its wire ABI
is the UEFI 2.11 §4.1 `EFI_IMAGE_ENTRY_POINT` under the Microsoft x64 calling
convention (`RCX` image handle, `RDX` EFI System Table pointer, `RAX` EFI
status). Its source-visible contract carries a linear `EfiBootSession in
Active`, an `@EfiSystemTable in FirmwareArrival` whose embedded pointer fields
remain inert `address`/`Ptr<T>` values, and an `EfiReturn in PreExitReturn`
result. Its emitted representation and behavior must conform to the UEFI
specification. Cathedral must not add semantic resource arguments to that
physical ABI.

The semantic boundary is Cathedral's kernel entry contract. When Cathedral's
UEFI loader and kernel are built in the same Omega program, the loader binds
`uefi_x86_64::PhysicalEntry` directly via `Build::bind`, completes its
firmware validation and `ExitBootServices` transaction, establishes its
qualified storage roots, and calls its kernel continuation directly with typed
arguments (image and initial-storage roots, final memory map, and post-exit
boot inventory) rather than serializing boot metadata across a fixed two-root
`ProgramStorageEntry` seam. A separately composed loader/kernel boundary may
still expose an explicit semantic handoff contract, provided ABI
compatibility alone establishes no semantic resource.

## Authored and external firmware providers

An Omega-authored UEFI implementation may satisfy the semantic handoff from
resource authority it already holds. Its checked implementation must move,
loan, or attenuate those exact claims into the Cathedral entry. Calling a
boundary trait does not mint them.

When an authored firmware invokes Cathedral as a separately built standard EFI
image, it must also exercise the standard physical entry path. A direct
whole-program semantic call may be useful evidence, but it is not by itself
evidence that the emitted EFI image interoperates through the UEFI ABI.

An external UEFI implementation supplies only the standard physical
invocation. The receiving policy may admit narrowly stated external premises
required by the selected UEFI profile, including live pointer correspondence,
service lifetime, loaded-image correspondence, and successful allocation or
handoff custody. Such premises are attached to the exact installed invocation.
They are not ambient grants to Cathedral code.

Firmware that violates an admitted premise commits a trust violation. Runtime
checks may reject malformed tables, status results, or geometry, but successful
parsing cannot prove that firmware owns or exclusively supplies the described
hardware.

## Adapter responsibilities

The physical arrival path has two parts:

1. A generated target shell implements only the selected entry symbol, calling
   convention, register and private stack-switch plan, and result mapping.
2. Cathedral's checked loader bound to `uefi_x86_64::PhysicalEntry` validates
   and queries the UEFI structures, obtains runtime geometry and exact
   operation outcomes, completes `ExitBootServices`, establishes the qualified
   storage carriers, and enters the kernel continuation.

The loader must use ordinary UEFI mechanisms such as the image handle,
protocol discovery, allocation operations, and the memory-map transaction. It
must not require a vendor extension or a modified UEFI calling convention.
Transitive service reach and `terminates?` are admitted by `build.omg` as an
ordinary external root rather than constrained by a closed physical-adapter
trait ceiling in `system`.

The loader is not authorized to grant a resource from naked geometry. A
qualified carrier must be tied to one of:

- authority moved or loaned by a checked authored firmware provider;
- an exact admitted external operation and its occurrence-scoped receipt; or
- an exact installed entry parameter occurrence authorized by the
  resource-domain owner, with the preceding correspondence retained.

Checked arithmetic may establish that `base` and `length` faithfully project
an admitted allocation or image. It cannot establish backing, custody, rights,
or freshness without that source evidence.

Inlining or fusing the loader with its sole kernel consumer may erase the
runtime call. It must not erase or broaden the logical establishment route.
Reports and independent replay continue to identify the external premise or
checked source claim, the exact correspondence, and the installed consumer
occurrence. The consumer does not thereby become a general resource minter.

## Firmware access during the boot phase

Cathedral scopes access to the firmware-resident function-table interfaces
exposed through the incoming System Table to the exact physical invocation and
the three linear UEFI boot-session phases:

1. **`EfiBootSession in Active`** (from physical arrival until the first
   `ExitBootServices` attempt): permits full Boot Services and boot-phase
   UEFI protocols (borrowing `@'p EfiBootSession in Active`), or returning to
   firmware by consuming `Active` into `EfiReturn in PreExitReturn`.
2. **`EfiBootSession in ExitRetry`** (after a failed `ExitBootServices`
   attempt such as a stale map key): firmware may already have partially shut
   down non-memory-allocation services (UEFI 2.11 §7.4). Only UEFI Memory
   Allocation Services (`GetMemoryMap`, `AllocatePages`, `FreePages`,
   `AllocatePool`, `FreePool`) and retry `ExitBootServices` are permitted.
   Neither arbitrary Boot Services nor returning to firmware (`PreExitReturn`)
   is permitted; exhaustion or an unrecoverable error halts, resets, or aborts.
3. **`BootServicesExited in Exited`** (after `ExitBootServices` succeeds):
   Boot Services are permanently consumed. Neither Boot Services calls nor
   firmware return can compile, and any retained Runtime Services access uses
   a separate post-exit contract rather than preserving Boot Services through
   equal pointer bits.

Raw pointer fields inside `EfiSystemTable` stay inert (`address`/`Ptr<T>`). A
boundary trait describing firmware operations or projecting a firmware-table
pointer field into a checked borrow must be explicitly admitted by `build.omg`
under Omega's foreign-storage view contract rather than treating address bits
or a null check alone as authority.

## Resource carriers and qualifications

UEFI operations return status and geometry, not an Omega `Extent in Granted`.
They commonly return a status and write an address while the caller already
knows a page count, or expose separate base and size fields through a protocol.
Values that can describe a range are not thereby qualified.

The adapter may construct an `Extent` carrier after checking the exact geometry.
If Cathedral chooses `Extent` as its transferable resource representation, an
authorized establishment route may then introduce the applicable qualification
on that exact carrier. The qualification has no extra runtime tag, but its
provenance remains compiler-visible and cannot be reconstructed from equal
fields.

No qualification may promise more than its evidence supports. In particular:

- loaded executable-image storage is not automatically unrestricted writable
  physical memory;
- a firmware allocation during Boot Services retains its stated firmware-phase
  lifecycle and return obligations;
- a memory-map descriptor is descriptive data before the successful matching
  firmware-exit transaction; and
- post-exit reclaimable memory must exclude retained firmware, runtime, device,
  active bootstrap, and other non-transferred ranges.

An opaque linear resource type could encode origin through its nominal
construction instead of qualifying a transparent `Extent`. That representation
choice does not change the required external premise, correspondence proof, or
conservation rules.

## Implementation-selected semantic schema

The exact source-visible carriers for the first complete adapter are deferred
until that implementation makes their required dataflow and lifetime concrete.
This is a specification-coverage gap. It does not license weakening the rules
above, and it is not presently an owner-level question.

The implementation may select qualified `Extent` values, opaque linear
resource values, direct semantic-entry parameters, or an appropriate mixture.
It must choose the narrowest representation that preserves the actual
lifetime, rights, custody, conservation, and return obligations:

- firmware calls that remain available across multiple operations require one
  scoped boot-phase carrier or an equivalently checked borrow;
- a range delegated for independent splitting, mapping, or transfer requires an
  authority-bearing range value;
- memory not yet delegated must remain accounted for by a linear inventory or
  equivalent custody ledger; and
- a single-consumer adapter may establish exact semantic-entry parameters
  directly, while retaining its provenance if the call is fused or inlined.

The change that first implements the adapter must specify its exact semantic
entry signature, establishment subjects, qualifications or opaque-resource
invariants, failure returns, and terminal dispositions in this page and the
machine-readable contracts. Implementation coverage cannot advance past
`Partial` without that same-change specification. The choice is promoted to
`OWNER_QUESTIONS.md` only if implementation exposes two viable shapes with
different user-visible authority or compatibility semantics.

## Current implementation boundary

Pending Omega's `UEFI-PHYSICAL-ENTRY` implementation, Cathedral's current
checked source still selects `CathedralBootstrap` for its local
`UefiPhysicalEntry` trait and binds `Kernel::start(image, initial_storage)` to
the two-root `ProgramStorageEntry` slot, copying the boot record into initial
storage before transferring both roots. Once `uefi_x86_64::PhysicalEntry` and
the three-state `EfiBootSession` land in Omega, `source/kernel/boot/uefi/`
will bind `PhysicalEntry` directly and pass the boot record as typed arguments
into the kernel continuation.

A [fresh QEMU/OVMF image](../../boot/omega_uefi_qualification.md)
reached all fifteen ordered markers, including the post-handoff memory and
mapping checks. The published-compiler repeat also passed. A fresh negative
image with one wrong readback expectation reached `Mapping retired`, omitted
`Mapping checked`, and failed the unchanged harness as required. These runs do
not independently prove every admitted provider premise or qualify real hardware.
The current `ExtentRootProvider::grant` route remains a transitional admitted
boundary, not general authority to grant arbitrary caller-constructed geometry.

Implementation may be called complete only when the selected physical entry,
adapter operations, external or checked-provider premises, semantic carriers,
failure returns, and resource-establishment occurrences are joined in one
replayable evidence chain.

## Conformance evidence

- Cathedral's current physical declarations are in
  [`source/contracts/uefi`](../../../source/contracts/uefi/firmware/uefi.omg).
- The selected physical adapter is
  [`main.omg`](../../../source/kernel/boot/uefi/main.omg),
  and the separate semantic continuation is
  [`lab/memory/main.omg`](../../../source/kernel/boot/uefi/lab/memory/main.omg).
- The current post-entry firmware transition is
  [`source/kernel/boot/uefi/firmware/ownership/ownership.omg`](../../../source/kernel/boot/uefi/firmware/ownership/ownership.omg).
- Omega owns the generic
  [UEFI entry and firmware handoff](https://github.com/CathedralOS/Omega/blob/main/wiki/spec/build/uefi_entry.md),
  [authority establishment](https://github.com/CathedralOS/Omega/blob/main/wiki/spec/resources/authority.md),
  and [extent](https://github.com/CathedralOS/Omega/blob/main/wiki/spec/resources/extents.md) rules.
