# Early IDT Handoff

> How x86 boot moves from a UEFI-loaded Cathedral image to Cathedral-owned
> exception and interrupt handlers. The underlying language rules live in the
> [hardware-foundation profile](../design/part_0_foundations/03_hardware_foundation_profile.md).

## The short version

UEFI verifies and loads Cathedral's PE/COFF image. At build time, Omega already
checked the kernel, generated the interrupt entry stubs and IDT writer, and
recorded the admitted handler roots. Once UEFI places the image in memory and
Cathedral fixes the page tables it will keep, the generated writer populates an
unpublished IDT. A separate privileged installer records the roots and runs
checked `lidt`. Only then can external interrupts be unmasked.

```text
build
    -> signed PE/COFF image containing kernel + stubs + writer + plans
UEFI LoadImage/StartImage
    -> relocated running Cathedral image
Cathedral reserves mapped/pinned IDT and stack storage
    -> unpublished placement
generated writer + exact admitted-root resolver
    -> MaterializedIdt
prepare root records + visibility + IdtControl + checked lidt
    -> InstalledIdt
complete exception floor
    -> timer and other maskable interrupts may be enabled
```

## What exists before the machine boots

The built image contains:

- checked kernel and early-boot code;
- generated exception and interrupt entry stubs;
- the generated IDT writer and narrow installer;
- normalized layout, calling, and machine-state plans;
- the admitted external-root manifest and validation evidence;
- ordinary native relocations; and
- zero-initialized storage or reservations for the IDT, TSS, and early stacks.

The exception-vector fact table records whether each standard exception pushes a
hardware error code and marks optional AMD slots 28–30 as CPU-profile-dependent.
Cathedral's exception-floor policy preserves that category and checks each gate
against it, leaving profile-dependent slots for stub generation to resolve from
the target CPU profile before picking their stack-normalization path.

UEFI knows PE/COFF, not Omega. Under Secure Boot it checks the signature, loads
and relocates sections, and jumps to the entry point. It does not check Omega
proofs, choose handlers, patch split IDT offsets, or grant interrupt authority.
That signed initial image is Cathedral's boot trust root.

## What Cathedral establishes while UEFI still exists

Using the typed firmware handoff, Cathedral:

1. finds the loaded image address and fetches the firmware memory map;
2. fixes final virtual addresses for the kernel, entry stubs, IDT, TSS, and interrupt stacks;
3. reserves mapped, pinned, writable unpublished storage for the IDT;
4. sets up exception and interrupt stacks from bounded owned storage;
5. runs the generated writer with a sealed resolver limited to the admitted roots; and
6. validates the finished table, producing `MaterializedIdt` and its receipt.

When possible, all six steps finish before `ExitBootServices`. Never install
the IDT until every address inside it is stable under the page tables Cathedral
will keep.

## The critical handoff

After the final memory-map transaction, Cathedral calls `ExitBootServices`. Boot
Services are now gone. With maskable interrupts still disabled, Cathedral:

1. switches to final mappings and its own stack where needed;
2. ensures the IDT bytes are visible to the CPU;
3. writes and commits the external-root ledger records;
4. passes `MaterializedIdt` and CPU-scoped `IdtControl` to the installer;
5. runs checked `lidt`; and
6. finalizes `InstalledIdt` and the installation receipt.

Ledger records go in before hardware can reach the handlers. Cathedral may
briefly list a prepared root that cannot fire yet, never one hardware can enter
without a ledger entry.

This window is accepted as software-fault-free because the table and stack are
mapped, pinned, writable, and sized; every layout access is validated; every
privileged instruction is admitted; and the path does fixed bounded work with
no allocation, blocking, suspension, dynamic dispatch, or unapproved
instructions. NMI, machine checks, and hardware faults remain platform
assumptions.

## Why policies cannot turn the compiler into an exploit

A package can author a layout or calling policy, but that only proposes a
candidate plan.

- Layout checks verify bounds, overlap, fragment tiling, and exact destination geometry.
- Cathedral's IDT validator also checks admitted root identity, selector, gate type, privilege, IST slot, reserved bits, and canonical descriptor limits.
- Calling and state checks verify the handler signature, entry/return mechanism, saved registers, and allowed instructions.
- Emitted bytes are re-checked after placement.

Today's pure Cathedral validator derives the slot policy internally and checks
the policy-owned fields before placement: vector number, IST slot, delivery
category, fatal flag, present/ring-0 interrupt-gate attributes, and reserved
zeroes. A second validator checks a full 32-entry table and returns consistency
only if every slot passes, blocking sparse or half-checked exception floors. Its
`PolicyConsistent` result is plain candidate data, not an installation receipt;
exact handler identity and code selector checks wait for the admitted resolver
and boot segment seam. The legacy timer uses the same split: its source
validator checks the route/rate record, shared IST, interrupt-gate attributes,
and reserved zeroes, leaving entry identity and selector to that later seam.

The writer gets no raw address operations and cannot run `lidt`. The installer
gets no arbitrary writable table and cannot invent handlers. Both take sealed
values that ordinary packages cannot forge.

Registry and build rules block privileged transitive reach for ordinary
packages. Cathedral's boot package is allowed to reach the narrow
interrupt-installer service, but build approval does not mint the capability:
the authenticated platform provider passes CPU-scoped `IdtControl`. Direct
checked assembly carries the same reach and cannot bypass these checks.

The defense works in layers:

```text
compiler-derived reach
    -> build-policy admission
    -> explicit scoped capability grant
    -> sealed validated input
    -> checked operation
    -> auditable receipt
```

There is no OS escape hatch for arbitrary IDT writes or raw jumps.
