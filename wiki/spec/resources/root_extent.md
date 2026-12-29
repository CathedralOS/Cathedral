# Initial boot memory roots

The [UEFI handoff](../boot/uefi_entry_handoff.md) transfers two linear resources
to the kernel. Both refer to mappings already present in the active virtual
address space. The firmware adapter relies on the selected x86-64 platform's
identity mapping during handoff. Neither root installs page tables.

| Root | Omega carrier | Rights and limits |
| --- | --- | --- |
| Installed kernel image | `BackedRange<Access::ReadOnly>` | Backed, occupied image prefix. No vacant witness. The private stack and context suffix stays with the loader. |
| Initial storage | `AcquiredRegion<ActiveVirtual, Access::ReadWrite, UnknownFill, Ticket>` | Backed, vacant conventional RAM. The initial bytes are unspecified. Each value needs initialization before use. |

## Establishment

1. [Build](../../../source/kernel/boot/uefi/build.omg) selects the firmware
   table mapping, firmware evidence provider, image mapping and storage
   acquisition. The hosted fixture belongs to a separate product.
2. [Discovery](../../../source/kernel/boot/uefi/firmware/loaded_image/report.omg)
   takes the active session and Boot Services table. A successful
   `HandleProtocol` lookup supplies one linear permit for the exact table
   address. The firmware profile and field policy allow stable reads.
   The report binds the handle, image coordinates and compiler-owned
   retained suffix. Its domain disallows writes.
3. [Audit](../../../source/kernel/boot/uefi/firmware/memory_map/audit.omg)
   walks the map at its reported stride, chooses eligible conventional RAM
   and checks all descriptors against the selection. It checks the whole
   installed image for overlap before removing the retained suffix.
   A stale map key discards the old choice and requires a fresh audit.
4. [Admission](../../../source/kernel/boot/uefi/firmware/post_exit/admission.omg)
   requires the exited session and consumes the finalized snapshot. It
   checks the image handle and map buffer identity, repeats the audit on
   the final bytes and seals the four resulting coordinates. The firmware
   adapter must keep the buffer intact from acquisition through admission.
5. [Root issuance](../../../source/kernel/boot/policy/geometry/roots.omg)
   consumes this evidence. The two erased permits are indexed by the exact
   base and byte length and have distinct domains. Each selected provider
   consumes its own permit. Geometry alone cannot establish either domain.
   Failed exit, rejected evidence or failed mapping cannot yield a pair.

## Custody

The loader retains the runtime and exit receipts. The kernel receives the
two mappings and a separate typed boot inventory. Serial output must preserve
both mappings even if the UART stalls. The inventory describes the machine
and carries no memory authority.

Establishment moves the image mapping’s single backed witness into the
range and discards the empty mapping ticket. The PE header reader borrows
this range under the Build-selected firmware profile. It must reject a
short or misaligned range before reading. The access mode is a constant
from Omega’s closed `Access` declaration. It cannot create a mapping,
issue vacancy or authorize a write.

The first page comes from `split_vacant`. The
[word check](../../../source/kernel/boot/policy/geometry/word.omg) exercises
empty, interior and full cuts, initializes one word, borrows it, moves it
out and merges the vacant bytes with their tail. Every split and merge must
conserve both backed and vacant intervals. A numeric address, length, map
key or copied ticket cannot replace a consumed witness.

The [page check](../../../source/kernel/boot/policy/allocation/page.omg)
ends its exclusive loan after writing and borrows the live resident again
for a shared read. Only after that loan ends can extraction restore
vacancy. This sequence keeps the typed resident separate from the
[firmware observation policy](../../../source/kernel/boot/policy/observation/root.omg).

See the [canaries](../../tools/checks/canaries.md) for the hosted and
UEFI checks and the [handoff log](../../../TASKS_RUST.md) for integration status.
