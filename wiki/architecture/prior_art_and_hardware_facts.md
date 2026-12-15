# Prior Art & Hardware Facts: how Cathedral learns from existing OS code

> **Status: porting policy (2026-09-20).** Applies the ownership rules in
> [`repository_layout.md`](repository_layout.md) and the licensed translation
> lane in [`TASKS_OMEGA_PORTS.md`](../../TASKS_OMEGA_PORTS.md).
> This method covers studied OS and driver code; permission to translate is
> checked separately for each pinned source and license.

## Three kinds of work

Porting work falls into three buckets, each with its own origin rules.
Cathedral's target implementation is Omega, maintained in this monorepo. We do
not link Rust crates or copy their ambient-authority APIs, but we do allow
properly licensed derivative Omega translations — algorithms, data layouts,
tests, and hardware quirks included. Rewriting code in another language does not
erase where it came from.

Keep these three buckets distinct:

1. **Primary-source facts.** Cite the governing specification edition and
   section for register offsets, bit layouts, table formats, and ABI values. Use
   upstream code to find and cross-check them. Record any disagreement instead
   of silently trusting a crate over the spec. Spec facts never justify copying
   surrounding prose or code without attribution.
2. **Licensed derivative translations.** Keep useful upstream structure,
   algorithms, tests, and comments under the source's license. Record the exact
   source mapping, changes, and notices. Substantial translations from the
   queued rust-osdev projects keep `MIT OR Apache-2.0` unless the repo owner
   picks another compatible license. Mark every modified file and keep the
   upstream notices.
3. **Clean Cathedral integration.** Write separate adapters to choose lifecycle
   policy, narrow authority, and wire translated units into Cathedral. Keep
   policy out of the generic port. Copied integration code is still derivative
   and keeps its upstream attribution; calling it an adapter does not make it
   original.

## `reference_code/`: pinned source, gitignored

`reference_code/` is a gitignored reading room at the repo root for studied
sources. Clone them there:

```
reference_code/
├── rust-osdev/         # uefi-rs, x86_64, uart_16550, acpi, virtio-spec-rs, …
├── edk2/               # optional firmware implementation reference
└── …                   # other sources studied for a named subsystem
```

Do not commit a Rust vendor tree or link it into Cathedral. Host inventory
checks and fixture generators may read or build a pinned checkout; record those
commands and keep their results separate from Omega verification. If an optional
checkout is missing, the check must fail clearly, never pass. Committed Omega
translations live in their final ownership layer. The [hardware archive](../history/hardware/index.md) holds port records,
source/symbol manifests, and translated tests or static vectors. Ignoring
`reference_code/` does not make committed code original.

## The translation workflow

Six steps take a port from pinned source to live integration:

1. **Fix the scope and origin.** Use the queue's exact upstream pin. Check its
   license files and notices, record them in `THIRD_PARTY_NOTICES.md`, and start
   a port record under `wiki/history/hardware/` for the translation.
   Map every upstream file and public symbol in the slice to a translation, an
   omission with a reason, or a named blocker. Updating a pin is a separate
   reviewed change with a fresh inventory and license audit.
2. **Read the contracts first.** Read the destination charter, primary specs,
   and Omega's normative contracts and current implementation limits. Layout
   describes bits; access policy and authority are separate. Check Omega's
   [layout plans](https://github.com/CathedralOS/Omega/blob/main/wiki/spec/layouts/plans.md),
   [authority](https://github.com/CathedralOS/Omega/blob/main/wiki/spec/resources/authority.md), and
   [device custody](https://github.com/CathedralOS/Omega/blob/main/wiki/spec/resources/device_access.md).
3. **Translate the inert part.** Facts, parsing, validation, encoding, and pure
   state machines can land before compiler support is ready. Raw UEFI ABI lives
   in `source/contracts/uefi/`; driver facts live in
   `source/platform/drivers/facts/`; behavior follows the usual layer rules.
   Extend existing types instead of creating parallel copies. Include size,
   alignment, offset, discriminant, flag, and GUID/status vectors whenever
   layout matters.
4. **Name unresolved seams.** Treat Rust `unsafe` as an invariant to check, not
   syntax to copy. Prove it in ordinary Omega or mark a blocker with
   `PORT-BLOCKED[omega:<short-name>]: <required behavior>`. Record the needed
   language feature, spec or implementation evidence, affected symbols and
   tests, and a minimal reproducer when possible. Only a real compiler gap or
   open design question blocks a task; missing code, effort, or local setup is
   just work to do. Do not invent semantics or edit Omega inside this queue.
5. **Preserve tests and report evidence.** Translate upstream unit tests next to
   the code, including boundary, malformed-input, and overflow cases. If a test
   cannot run yet, keep its fixture or vector and mark it unexecuted with the
   exact blocker. Source review, inventory checks, transcription, typechecking,
   test runs, layout checks, hardware runs, and Cathedral integration are
   separate claims. A host vector check does not prove an Omega ABI, and a Rust
   test is not an Omega test.
6. **Integrate separately.** Keep untypeable packages out of production builds.
   Compilable raw contracts and pure code still grant no live authority.
   Integration must wire Cathedral's grants and lifecycle rules, run affected
   canaries, and update the port's evidence. Report failed or unavailable checks
   as failed or unavailable; never treat skipping a package in a build as
   compiler coverage.

`PORT.md` tracks one stage: `inventoried`, `transcribed`, `typechecked`,
`tested`, or `integrated`. That stage applies only to its named slice. Record
per-file stages and remaining work instead of promoting a whole package because
one unit passed. The template sets the minimum evidence for each stage. Update
the task checkbox and port record in the same commit.

## Authority is never a transcription result

Parsing an address, declaring a service slot, transcribing a register map, or
validating bytes never grants port I/O, MMIO, physical memory, firmware calls,
DMA, or privileged instructions. Never hide raw access inside an ordinary-looking
helper. Keep pure logic separate from calls that need authority, and park
unresolved calls behind explicit boundaries. Matching a layout is neither a
grant nor proof of external ABI match.

When noting a hardware quirk, name its source and the invariant it protects.
Test firmware like OVMF is a host-harness dependency in `tools/` with its own
license; booting Cathedral under it does not make it part of Cathedral.

---

## The rust-osdev inventory, sorted by the work it implies

| Crate | Kind | What we do | Lands in |
|---|---|---|---|
| uefi-rs | ABI + logic | Transcribe EFI struct layouts (SystemTable, BootServices, ConOut, memory descriptor, GUIDs, status codes, protocol vtables); read the memory-map/ExitBootServices dance for quirks. The milestone-1 goldmine. | `contracts/` + facts |
| x86_64 | facts + logic | Transcribe page-table / GDT / IDT / CR / RFLAGS / MSR bit layouts (→ `Bits` stated-plans). Translate pure setup planning; instruction execution remains a boundary. | `drivers/facts/`, `core/` |
| uart_16550 | facts | Serial register map; trivial transcribe. | `drivers/facts/` |
| pic8259 / apic | facts + ritual | Port offsets + init sequences (remap-the-PIC, LAPIC setup). | `drivers/facts/`, `core/` |
| pci_types | facts | PCI config-space header, BAR formats, capability lists. | `contracts/`/facts |
| virtio-spec-rs | facts + protocol | Virtqueue descriptor/ring layouts + queue protocol; the first real driver's reference. | `drivers/` |
| acpi (+ AML) | facts + big logic | ACPI table parsing (facts) + the AML interpreter, a licensed translation with declared operation-region boundaries. | `services/` (confined interp) |
| xhci / usb / vga / ps2-mouse | driver logic | One exemplary port per class, later, on the count-budget. | `drivers/` |
| bootloader | boot logic | Reference for the real-mode→long-mode transition we skip by going UEFI-first; read to understand what UEFI does for us. | (study only) |
| multiboot2 / pvh / ieee1275 | alt boot ABIs | Deferred; multiboot2 only for a coreboot-payload reference platform, pvh only for a cloud target. | (deferred) |
| linked-list-allocator | primitive | Reject the ambient model; `Extent` owns backing-range authority and allocation strategies are ordinary packages over qualified extents. Reference the free-list algorithm only. | (subsumed) |
| volatile | primitive | Reject the wrapper; placed views derive sealed field operations from `Extent + LayoutPlan + AccessPlan`, and volatile is an observation contract, not a type qualifier. | (subsumed) |
| spinning_top / mem-barrier | primitive | Subsumed by the concurrency model and checked instruction catalog: atomics/waits are ordinary contracted operations; fences/cache/TLB instructions emit complete target contracts. | (subsumed) |
| ucs2-rs / endian-num | util | UEFI strings are `u16` arrays; endianness is the layout/format machinery. Trivial/subsumed. | (subsumed) |
| ovmf-prebuilt | tooling | Use directly; it is the test firmware (OVMF.fd) we boot under QEMU. | `tools/` |
| bootimage / cargo-xbuild | tooling | Cargo-bound, irrelevant to the `build.omg` toolchain. Reuse only the workflow idea (assemble FAT image → `\EFI\BOOT\BOOTX64.EFI` → OVMF). | (idea only) |

---

## Mapped to the first-boot ladder

- **Milestone 1 (UEFI hello):** uefi-rs EFI ABI shapes → `contracts/uefi/`;
  `ovmf-prebuilt` → `tools/` harness.
- **Milestone 3 (alive after firmware):** x86_64 / uart_16550 / pic8259 / apic
  facts.
- **Later:** acpi + AML (the flagged gap), virtio, pci, then one exemplary
  driver per class.
