# UEFI physical entry and Cathedral semantic handoff

| Field | Value |
| --- | --- |
| Contract status | Current |
| Specification coverage | Partial |
| Implementation coverage | Partial |
| Last reviewed | 2026-12-03 |

## Scope

This contract separates the standard UEFI application entry from Cathedral's
authority-bearing boot handoff. UEFI owns the physical ABI and firmware service
semantics. Cathedral owns its boot loader, memory-map policy, and kernel
continuation. An explicit boundary connects arrival to checked Cathedral code
without extending the UEFI ABI or turning raw addresses into authority.

This page specifies that separation and evidence flow. It does not yet fix the
complete Cathedral kernel boot-record schema, final image and bootstrap-storage
rights, UEFI Runtime Services policy, or the full post-exit machine inventory.

## Two distinct boundaries

The physical boundary is the UEFI application entry defined by the selected UEFI
profile (`uefi_x86_64::PhysicalEntry`, ratified under Omega's
`uefi-physical-entry-session` decision on 2026-12-03). On x86-64 its wire ABI is
UEFI 2.11 §4.1 `EFI_IMAGE_ENTRY_POINT` under the Microsoft x64 calling
convention (`RCX` image handle, `RDX` EFI System Table pointer, `RAX` EFI
status). Its source-visible contract takes a linear `EfiBootSession in
Active`, an `@EfiSystemTable in FirmwareArrival` whose embedded pointer fields
stay inert `address`/`Ptr<T>` values, and returns `EfiReturn in PreExitReturn`.
Its emitted code and behavior must conform to the UEFI specification; Cathedral
must not add semantic resource arguments to this physical ABI.

The semantic boundary is Cathedral's kernel entry contract. When Cathedral's
UEFI loader and kernel compile in the same Omega program, the loader binds
`uefi_x86_64::PhysicalEntry` directly with `Build::bind`, validates firmware,
completes `ExitBootServices`, establishes qualified storage roots, and calls the
kernel continuation directly with typed arguments (image and initial-storage
roots, final memory map, and post-exit boot inventory). It does not serialize
boot metadata across a fixed two-root `ProgramStorageEntry` seam. A separately
composed loader and kernel may still define an explicit semantic handoff
contract, as long as ABI compatibility alone never grants a semantic resource.

## Authored and external firmware providers

An Omega-authored UEFI implementation may satisfy the semantic handoff using
resource authority it already holds. Its checked code must move, loan, or
attenuate those exact claims into the Cathedral entry; calling a boundary trait
does not mint them.

When authored firmware invokes Cathedral as a separately built standard EFI
image, it must also exercise the standard physical entry path. A direct
whole-program semantic call provides useful evidence, but it does not prove the
emitted EFI image interoperates over the UEFI ABI.

An external UEFI implementation provides only the standard physical call. The
receiving policy may admit narrow external premises required by the chosen UEFI
profile—live pointer correspondence, service lifetime, loaded-image
correspondence, and successful allocation or handoff custody. Those premises
attach only to the exact installed invocation; they never grant ambient
authority to Cathedral code.

Firmware that violates an admitted premise commits a trust violation. Runtime
checks can reject malformed tables, bad status codes, or invalid geometry, but
passing those checks cannot prove that firmware owns or exclusively controls the
hardware it describes.

## Adapter responsibilities

The physical arrival path has two parts:

1. A generated target shell implements only the selected entry symbol, calling
   convention, register and private stack-switch plan, and result mapping.
2. Cathedral's checked loader bound to `uefi_x86_64::PhysicalEntry` validates
   and queries UEFI structures, collects runtime geometry and exact operation
   results, completes `ExitBootServices`, establishes qualified storage
   carriers, and enters the kernel continuation.

The loader must use standard UEFI mechanisms—the image handle, protocol
discovery, allocation calls, and the memory-map transaction—with no vendor
extensions or modified calling conventions. `build.omg` admits transitive
service reach and `terminates?` as an ordinary external root rather than
capping them through a closed physical-adapter trait ceiling in `system`.

The loader cannot grant a resource from naked geometry. Every qualified carrier
must trace back to one of:

- authority moved or loaned by a checked authored firmware provider;
- an exact admitted external operation and its occurrence-scoped receipt; or
- an exact installed entry parameter occurrence authorized by the
  resource-domain owner, keeping the preceding correspondence intact.

Checked arithmetic can prove that `base` and `length` faithfully project an
admitted allocation or image, but without that source evidence it cannot prove
backing, custody, rights, or freshness.

Inlining or fusing the loader with its sole kernel consumer may erase the
runtime call, but it must not erase or widen the logical establishment route.
Reports and independent replay still identify the external premise or checked
source claim, the exact correspondence, and the installed consumer occurrence.
Fusion does not turn the consumer into a general resource minter.

## Firmware access during the boot phase

Cathedral restricts access to the firmware function tables exposed through the
incoming System Table to the exact physical call and three linear boot-session
phases:

1. **`EfiBootSession in Active`** (from physical entry until the first
   `ExitBootServices` attempt): allows full Boot Services and boot-phase UEFI
   protocols (borrowing `@'p EfiBootSession in Active`), or returning to
   firmware by consuming `Active` into `EfiReturn in PreExitReturn`.
2. **`EfiBootSession in ExitRetry`** (after a failed `ExitBootServices` attempt,
   such as a stale map key): firmware may already have partially shut down
   non-memory-allocation services (UEFI 2.11 §7.4). Only UEFI Memory Allocation
   Services (`GetMemoryMap`, `AllocatePages`, `FreePages`, `AllocatePool`,
   `FreePool`) and a retry of `ExitBootServices` are allowed. Neither arbitrary
   Boot Services nor returning to firmware (`PreExitReturn`) is allowed;
   exhaustion or an unrecoverable error halts, resets, or aborts.
3. **`BootServicesExited in Exited`** (after `ExitBootServices` succeeds): Boot
   Services are permanently consumed. Neither Boot Services calls nor firmware
   return can compile. Any retained Runtime Services access requires a separate
   post-exit contract rather than reusing Boot Services through equal pointer
   bits.

Raw pointer fields inside `EfiSystemTable` stay inert (`address`/`Ptr<T>`). Any
boundary trait that describes firmware calls or turns a firmware-table pointer
field into a checked borrow must be explicitly admitted by `build.omg` under
Omega's foreign-storage view contract; raw address bits or a null check never
grant authority.

## Resource carriers and qualifications

UEFI calls return status codes and raw geometry, not an Omega
`Extent in Granted`. They typically return a status and write an address while
the caller tracks the page count, or expose separate base and size fields
through a protocol. Data that describes a range is not qualified by itself.

After verifying the geometry, the adapter may build an `Extent` carrier. If
Cathedral uses `Extent` as its transferable resource representation, an
authorized establishment route may attach the applicable qualification to that
exact carrier. The qualification adds no runtime tag, yet its provenance stays
compiler-visible and cannot be reconstructed from matching field values.

No qualification may claim more than its evidence supports:

- loaded executable-image storage is not automatically unrestricted writable
  physical memory;
- a Boot Services firmware allocation keeps its stated firmware-phase lifetime
  and return obligations;
- a memory-map descriptor is only descriptive data until the matching
  firmware-exit transaction succeeds; and
- post-exit reclaimable memory must exclude retained firmware, runtime, device,
  active bootstrap, and other non-transferred ranges.

An opaque linear resource type could encode origin through nominal construction
instead of qualifying a transparent `Extent`. That representation choice does
not change the required external premise, correspondence proof, or conservation
rules.

## Implementation-selected semantic schema

The exact source-visible carriers for the first complete adapter are deferred
until that implementation makes their dataflow and lifetimes concrete. This is a
specification-coverage gap, not an owner-level question, and it does not relax
any rule above.

The implementation may pick qualified `Extent` values, opaque linear resource
values, direct semantic-entry parameters, or a mix. It must choose the narrowest
representation that preserves lifetime, rights, custody, conservation, and
return obligations:

- firmware calls used across multiple operations need one scoped boot-phase
  carrier or an equivalently checked borrow;
- a range delegated for independent splitting, mapping, or transfer needs an
  authority-bearing range value;
- memory not yet delegated must stay tracked by a linear inventory or equivalent
  custody ledger; and
- a single-consumer adapter may establish exact semantic-entry parameters
  directly, while keeping its provenance if the call is fused or inlined.

The change that first implements the adapter must document its exact semantic
entry signature, establishment subjects, qualifications or opaque-resource
invariants, failure returns, and terminal dispositions in this page and the
machine-readable contracts. Implementation coverage cannot advance past
`Partial` without that specification update. Escalate to `OWNER_QUESTIONS.md`
only if implementation reveals two viable shapes with different user-visible
authority or compatibility semantics.

## Current implementation boundary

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

## Conformance evidence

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
