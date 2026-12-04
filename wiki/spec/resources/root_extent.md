# Initial root extent

## Scope

This contract defines the authority established by the boot path after a
successful [UEFI boot-services ownership
transition](../boot/uefi_boot_services.md): the image and initial-storage roots
handed to kernel memory initialization. It defines only those initial grants,
not the full physical-memory or allocator contract. Omega owns the generic rules
for [authority establishment](https://github.com/CathedralOS/Omega/blob/main/wiki/spec/resources/authority.md)
and [extents](https://github.com/CathedralOS/Omega/blob/main/wiki/spec/resources/extents.md);
this page narrows how boot uses those facilities without redefining Omega
qualification semantics.

## Carrier and qualification

The runtime carrier is one linear `Extent` holding a base address and a `u64`
byte length. Those fields are only geometry; constructing, copying, or
rebuilding equal fields grants no authority or qualification.

The UEFI bootstrap grants `Extent in Granted` only through the selected,
admitted `ExtentRootProvider::grant` route. The provider may return the same
runtime carrier because the qualification comes from the admitted route and its
receipt, not from a runtime tag or mutated fields. Calling a matching
implementation outside that admitted call site does not grant the qualification.

Admission of this route never implies that caller-constructed geometry has
backing or ownership. The physical-memory handoff must preserve the exact
correspondence across physical entry, UEFI calls, firmware exit, classification,
and custody required by the
[UEFI entry-handoff contract](../boot/uefi_entry_handoff.md).

## Root-establishment rules

For the UEFI bootstrap:

1. A fresh memory-map transaction must select and audit one eligible span.
2. `ExitBootServices` must succeed with that transaction's key.
3. The initial-storage carrier must use the exact selected physical base and the
   checked byte length derived from its page count. The image carrier starts at
   the admitted LoadedImage base and ends at the checked start of the retained
   private stack and context. The boot path validates both ranges before exit.
4. Successful firmware handoff establishes two roots: the checked image prefix
   and the selected initial-storage extent. The image root excludes the retained
   private stack and context suffix.
5. Both roots and every surviving storage descendant stay owned across the
   receiving kernel memory subsystem. Later firmware-table and virtual-space
   grants are separate admitted operations, not extra handoff roots.

No failed table admission, map read, descriptor audit, or firmware exit
establishes a root, so a failure park never carries a `Granted` extent.

An implementation may produce the exact carrier from an authorized adapter or
directly on an installed semantic-entry parameter. Fusing or inlining a
single-consumer adapter keeps its logical identity and evidence; the consumer
does not become a general-purpose minter.

## Claims not established by this grant

The `Granted` qualification alone establishes none of the following. Consumers
obtain the operations they need through separate checked transformations and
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

The adapter transfers both roots as linear claims to the receiving kernel
memory subsystem. Splitting, merging, allocating, and mapping descendants must
pass these linear claims through each continuation and retain the image and
every surviving storage descendant without minting an extra claim by copying
numeric fields.

Split, merge, mapping, and allocation must preserve content and provenance, not
only numeric lengths. Separate Omega contracts govern those operations; this
page specifies only the initial grants.
