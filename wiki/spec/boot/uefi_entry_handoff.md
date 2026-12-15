# UEFI physical entry and Cathedral semantic handoff

## Scope

This contract separates the standard UEFI application entry from Cathedral's
authority-bearing boot handoff. UEFI owns the physical ABI and firmware service
semantics. Cathedral owns its boot loader, memory-map policy, and kernel
continuation. An explicit boundary connects arrival to checked Cathedral code
without extending the UEFI ABI or turning raw addresses into authority.

Omega owns the generic
[UEFI entry and firmware handoff](https://github.com/CathedralOS/Omega/blob/main/wiki/spec/build/uefi_entry.md),
[authority establishment](https://github.com/CathedralOS/Omega/blob/main/wiki/spec/resources/authority.md),
and [extent](https://github.com/CathedralOS/Omega/blob/main/wiki/spec/resources/extents.md)
rules. This page specifies Cathedral's separation and evidence flow. It does not
specify the complete Cathedral kernel boot-record schema, final image and
bootstrap-storage rights, UEFI Runtime Services policy, or the full post-exit
machine inventory.

## Two distinct boundaries

The physical boundary is the UEFI application entry defined by the selected UEFI
profile (`uefi_x86_64::PhysicalEntry`). On x86-64 its wire ABI is UEFI 2.11
§4.1 `EFI_IMAGE_ENTRY_POINT` under the Microsoft x64 calling convention (`RCX`
image handle, `RDX` EFI System Table pointer, `RAX` EFI status). Its
source-visible contract takes a linear `EfiBootSession in Active`, an
`@EfiSystemTable in FirmwareArrival` whose embedded pointer fields stay inert
`address`/`Ptr<T>` values, and returns `EfiReturn in PreExitReturn`. Its
emitted code and behavior must conform to the UEFI specification; Cathedral must
not add semantic resource arguments to this physical ABI.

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

## QEMU q35 reset authority

The first independent Omega firmware boots from **QEMU q35 reset**. Its
firmware `build.omg` must bind the target's physical reset entry, select the
platform providers and explicitly accept the platform assumptions they rely
on. Those assumptions identify the machine configuration, initial CPU state,
executing firmware image, accessible configuration interfaces and the rules
for establishing RAM and boot-device custody. The Cathedral EFI application's
`uefi_x86_64::PhysicalEntry` occurs later, after firmware loads it.

The installed reset entry establishes protected authority scoped to that
invocation. Selecting a provider or calling the entry as an ordinary machine
cannot recreate it. Provider operations must require the relevant held authority
and use Omega's domain, ownership and loan rules to derive specific rights
with bounded lifetimes. Reset grants no blanket access to physical addresses.

For example, a board description can identify candidate RAM. Before issuing
a usable range, the provider must establish its backing and custody under the
accepted platform contract, exclude reserved and already committed storage,
and prevent duplicate exclusive grants. A pointer, copied table or hardware
observation alone grants no rights. Firmware must establish stack storage
before using it and account for the live stack and image through handoff.

Omega firmware owns board initialization, the transition to long mode,
resource discovery and UEFI services. The compiler checks general entry,
machine-state, instruction and authority obligations. Board-specific rules
and UEFI semantics stay in Omega source.

Qualification requires the same unmodified Cathedral EFI binary and
conformance suite on OVMF and on the independent q35 firmware, both through
the standard UEFI ABI. Record runs with a separate board initializer,
including OVMF launching the Omega provider, as staged tests. They retain
that initializer's trust assumptions and cannot qualify the independent boot.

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
   return can compile.

`EfiBootSession` transitions must be non-bypassable: the raw `ExitBootServices`
function-table leaf stays private to the owning session-transition boundary (or
consumes the exact linear `EfiBootSession` token directly) so neither direct
calls nor Build selection can invoke `ExitBootServices` while leaving
`EfiBootSession in Active` live.

Memory-map acquisition and firmware exit form one linear chain: `GetMemoryMap`
produces a transaction-bound `EfiMemoryMapSnapshot` pairing the map bytes,
descriptor stride, descriptor revision, and `MapKey`; `ExitBootServices`
consumes both the live `EfiBootSession` (`Active` or `ExitRetry`) and that exact
`EfiMemoryMapSnapshot`—retiring the snapshot and yielding
`EfiBootSession in ExitRetry` on failure, or producing
`BootServicesExited in Exited` paired with the finalized snapshot on success.
Post-exit physical RAM grants (`Extent in Granted`) require both
`BootServicesExited` and that matching finalized snapshot rather than bare
`(base, length)` integers or an uncoupled `MapKey`.

Raw pointer fields inside `EfiSystemTable` stay inert (`address`/`Ptr<T>`).
Turning an embedded firmware-table pointer (such as `boot_services`,
`console_out`, `runtime_services`, or `configuration_table`) into a checked `@T`
view routes through Omega's freestanding table-view path—an admitted,
domain-gated `Extent in Granted` backed by the validated table field and
projected with `|access|::view_extent`—without `PointerFieldBinding`,
target-specific compiler builtins, or `Unsafe` in `system`. Raw address bits or
a null check never grant authority.

Unlike `EfiBootServicesTable` (which lives in `EfiBootServicesData` and is
reclaimed at `ExitBootServices`), `EfiSystemTable` and `EfiRuntimeServicesTable`
live in `EfiRuntimeServicesData` (UEFI 2.11 §4.3, §7.4, §8.4). Physical-mode
views of `EfiSystemTable` and Runtime Services therefore survive
`ExitBootServices` only until `RuntimeServices::SetVirtualAddressMap` runs.
`SetVirtualAddressMap` is a one-shot linear phase boundary that consumes
physical-mode runtime table authority into a post-relocation virtual-mapping
phase, invalidating pre-relocation physical borrows and preventing a second
relocation call. Any retained Runtime Services access follows that separate
post-exit contract rather than reusing Boot Services through equal pointer bits.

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

This contract does not mandate one source-visible carrier shape for the semantic
handoff, without relaxing any rule above. An adapter may use qualified `Extent`
values, opaque linear resource values, direct semantic-entry parameters, or a
mix. It must choose the narrowest representation that preserves lifetime,
rights, custody, conservation, and return obligations:

- firmware calls used across multiple operations need one scoped boot-phase
  carrier or an equivalently checked borrow;
- a range delegated for independent splitting, mapping, or transfer needs an
  authority-bearing range value;
- undelegated memory must stay tracked by a linear inventory or equivalent
  custody ledger; and
- a single-consumer adapter may establish exact semantic-entry parameters
  directly, while keeping its provenance if the call is fused or inlined.

Any concrete adapter must specify its semantic entry signature, establishment
subjects, qualifications or opaque-resource invariants, failure returns, and
terminal dispositions. One replayable evidence chain must join the selected
physical entry, adapter operations, external or checked-provider premises,
semantic carriers, failure returns, and resource-establishment occurrences.
