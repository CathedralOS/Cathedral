# Initial root extent

| Field | Value |
| --- | --- |
| Contract status | Current |
| Specification coverage | Partial |
| Implementation coverage | Partial |
| Last reviewed | 2026-09-19 |

## Scope

This contract defines the narrow authority established by Cathedral's current
boot path after a successful [UEFI boot-services ownership
transition](../boot/uefi_boot_services.md): the image and initial-storage roots
passed into the Omega memory lab. It is not yet the full physical-memory or
allocator contract.

## Carrier and qualification

The runtime carrier is one linear `Extent` holding a base address and a `u64`
byte length. Those fields are only geometry; constructing, copying, or
rebuilding equal fields grants no authority or qualification.

The current bootstrap grants `Extent in Granted` only through the selected,
admitted `ExtentRootProvider::grant` route. The provider may return the same
runtime carrier because the qualification comes from the admitted route and its
receipt, not from a runtime tag or mutated fields. Calling a matching
implementation outside that admitted call site does not grant the qualification.

This route is a transitional milestone, not the final physical-memory handoff.
Its admission never implies that caller-constructed geometry has backing or
ownership. The final route must preserve the exact correspondence across
physical entry, UEFI calls, firmware exit, classification, and custody required
by the [UEFI entry-handoff contract](../boot/uefi_entry_handoff.md).

## Root-establishment rules

For the current UEFI bootstrap:

1. A fresh memory-map transaction must select and audit one eligible span.
2. `ExitBootServices` must succeed with that transaction's key.
3. The initial-storage carrier must use the exact selected physical base and the
   checked byte length derived from its page count. The image carrier starts at
   the admitted LoadedImage base and ends at the checked start of the retained
   private stack and context. The boot path validates both ranges before exit.
4. Successful firmware handoff establishes two roots: the checked image prefix
   and the selected initial-storage extent. The image root excludes the retained
   private stack and context suffix.
5. Both roots and every surviving storage descendant stay owned through the
   memory lab and its idle state. Later firmware-table and virtual-space grants
   are separate admitted operations, not extra handoff roots.

No failed table admission, map read, descriptor audit, or firmware exit
establishes a root, so a failure park never carries a `Granted` extent.

An implementation may produce the exact carrier from an authorized adapter or
directly on an installed semantic-entry parameter. Fusing or inlining a
single-consumer adapter keeps its logical identity and evidence; the consumer
does not become a general-purpose minter.

## Claims not yet established

The `Granted` qualification alone establishes none of the following. The memory
lab obtains the operations it needs through separate checked transformations and
admitted providers:

- physical address-space identity;
- readable, writable, executable, or device-access rights;
- RAM backing and backing containment;
- frame allocation or storage initialization;
- virtual mapping, placement, or TLB installation;
- splitting, merging, or allocating descendants; or
- transfer into a running kernel memory manager.

Each requires its own checked transformation and specification clause. Numeric
containment, alignment, or disjointness checks never mint them.

## Conservation

The adapter transfers both roots to the memory lab. The lab splits and reunites
initial storage, allocates resident and table pages, and temporarily maps a
checked allocation. Its final idle state retains the image and every surviving
storage descendant. The code passes these linear claims through each
continuation and never mints an extra claim by copying numeric fields.

Split, merge, mapping, and allocation must preserve content and provenance, not
only numeric lengths. Separate Omega contracts govern those operations; this
page specifies only the initial grants.

## Conformance evidence

- The Cathedral provider adapter is
  [`source/kernel/core/memory/extent.omg`](../../../source/kernel/core/memory/extent.omg).
- The admitted invocation and lifetime live in
  [`source/kernel/boot/uefi/firmware/ownership/ownership.omg`](../../../source/kernel/boot/uefi/firmware/ownership/ownership.omg).
- Omega owns the generic rules for
  [authority establishment](https://github.com/CathedralOS/Omega/blob/main/wiki/spec/resources/authority.md)
  and [extents](https://github.com/CathedralOS/Omega/blob/main/wiki/spec/resources/extents.md).

This specification narrows how the current boot path uses those generic
facilities without redefining Omega qualification semantics.
