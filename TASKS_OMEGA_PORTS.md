# Omega ports from the rust-osdev ecosystem

> **Status:** ready for agent pickup.  This queue deliberately separates
> mechanical translation from Cathedral integration.  A translated unit may
> land before Omega can compile it, but its status must say exactly what has
> and has not been verified.

For runnable Rust OS implementation work, use [TASKS_RUST.md](TASKS_RUST.md).
This queue translates Rust upstreams into **Omega**, under `source/`.
The overall work index is [TASKS.md](TASKS.md).

## Goal

Build a broad Omega corpus from the permissively licensed
[`rust-osdev`](https://github.com/rust-osdev) ecosystem while the language and
compiler mature.  Preserve useful ABI shapes, hardware facts, pure algorithms,
quirk knowledge, and tests now; defer live authority, device access, and boot
integration until the required Omega mechanisms exist.

This is not a request to reproduce Rust's `unsafe`, pointer, volatile, locking,
or ambient-I/O APIs.  Those become explicit Omega boundary and authority seams.
The code on either side of such a seam can still be translated and tested.

## Pinned starting snapshots

These pins make independent agents translate the same source.  Updating a pin
is a separate reviewed task, never an incidental part of a port.

| Project | Upstream revision |
|---|---|
| [`uefi-rs`](https://github.com/rust-osdev/uefi-rs) | `c0facddf9ba42b74906a37fca2869e6cdbc8da6a` |
| [`x86_64`](https://github.com/rust-osdev/x86_64) | `cc35c876d3badb57df54a66e22f7768a52be95f2` |
| [`acpi`](https://github.com/rust-osdev/acpi) | `257aa561aa190f1cfe2de5d1a4f0af9d09ff1db5` |
| [`pci_types`](https://github.com/rust-osdev/pci_types) | `eff856b6bab81adbe1bda0ab750009f3786cb8d3` |
| [`virtio-spec-rs`](https://github.com/rust-osdev/virtio-spec-rs) | `ad565bd701e93fa47bc288d45701e1ae53ac3c12` |
| [`uart_16550`](https://github.com/rust-osdev/uart_16550) | `653455f17e92c67a67e44b4c4b6eaba22411e57b` |
| [`pic8259`](https://github.com/rust-osdev/pic8259) | `136052bcbf081b9382fc3d72ba04b83b30f664b4` |

The projects above offer MIT or Apache-2.0 licensing.  The setup task below must
verify that fact at each pinned revision and retain the applicable notices;
this table is not a substitute for the license files.

### Phase 5 pins

The [license audit](THIRD_PARTY_NOTICES.md) covers these additional inputs.

| Project | Upstream revision |
|---|---|
| [`ps2-mouse`](https://github.com/rust-osdev/ps2-mouse) | `68803c8dba7c2008eb3b95c47452d51305227ff7` |
| [`xhci`](https://github.com/rust-osdev/xhci) | `f2254c86d5ba12754259bf0ae483c6c8dc821aad` |
| [`vga`](https://github.com/rust-osdev/vga) | `b91c2286cbd06ac4b618420037e1951975518877` |

Two other snapshots are excluded from derivative translations under the
current dual-license policy. `rust-osdev/apic` at
`c662e70370c3e946118b76509d152f5efd9c8adc` has no license grant in the
tree. `rust-osdev/usb` at `75e219179df7e0961aa42e18774beb8878765341`
has an MIT-only grant. Use separately licensed APIC and USB sources.

## Rules for every port

1. Clone studied Rust into the gitignored `reference_code/` reading room.  Do
   not commit a Rust vendor tree.
2. Record the upstream URL, exact revision, upstream paths, license, source-file
   mapping, and deviations in a `PORT.md` beside the translated package.
3. Preserve `MIT OR Apache-2.0` for substantially translated code unless the
   repository owner makes a different compatible choice.  Retain notices and
   identify modified files.
4. Put translated code in its eventual Cathedral ownership layer, but do not
   add an untypeable package to a production build root.  `PORT.md` must report
   its current state as one of:
   `inventoried`, `transcribed`, `typechecked`, `tested`, or `integrated`.
5. Translate upstream unit tests alongside behavior.  When Omega cannot yet
   compile a test, retain the test case as a clearly labelled fixture or vector
   and record the exact compiler blocker.  Never mark it as passing.
6. Use comments of the form
   `PORT-BLOCKED[omega:<short-name>]: <required behavior>` at an unresolved
   seam.  Do not guess language semantics merely to make a translation look
   complete.
7. Pure parsing, validation, layout, encoding, and state-transition logic must
   remain separate from authority-bearing calls.  Parsing bytes never grants
   port I/O, MMIO, physical-memory ownership, firmware-service authority, or
   permission to execute an instruction.
8. Treat upstream `unsafe` as a review marker, not something to transliterate.
   State the invariant it relied on, then either prove it in ordinary Omega or
   leave an explicit boundary seam.
9. Prefer primary specifications for numeric hardware and ABI facts.  Cite the
   relevant specification section and use upstream as a cross-check.  Preserve
   upstream provenance for copied organization, algorithms, tests, and prose.
10. Do not fold Cathedral policy into a generic port.  Cathedral adapters and
    authority attenuation are later, separately reviewed integration work.

## Common definition of done for a translation slice

- Every upstream file in the claimed slice is mapped to a translated file,
  deliberately omitted with a reason, or recorded as blocked.
- Public constants, representations, and operations have an inventory check;
  silently missing symbols fail the slice.
- Layout-sensitive types have expected size, alignment, field-offset, enum,
  flag, and GUID/status vectors as applicable.
- Pure algorithms carry normal, boundary, malformed-input, and overflow tests
  derived from upstream tests and the governing specification.
- The port does not manufacture authority or hide raw access behind a harmless-
  looking helper.
- `PORT.md` distinguishes source review, transcription, compilation, testing,
  hardware execution, and Cathedral integration.
- Existing affected Cathedral canaries still pass.  If the new source is not
  yet in a build, say so explicitly instead of claiming compiler coverage.
- The task checkbox and port status are updated in the same commit as the work.

## Phase 0 — establish the licensed-port lane

- [x] **PORT-000 — Align the repository policy.** Update
  `wiki/architecture/prior_art_and_hardware_facts.md`,
  `wiki/architecture/repository_layout.md`, and ADR 0001 where they currently
  say committed third-party-derived ports do not exist.  Preserve the useful
  split between primary-source facts, licensed derivative translations, and
  clean Cathedral integration code.
- [x] **PORT-001 — Add licensing records.** Add `THIRD_PARTY_NOTICES.md` and the
  necessary MIT and Apache-2.0 license texts.  List every pinned project and its
  chosen/preserved licensing.  Document how a later pin update is audited.
- [x] **PORT-002 — Add the `PORT.md` template.** It must contain upstream pin,
  license, source map, status, translated tests, Omega blockers, deliberate
  deviations, integration status, and verification commands.
- [x] **PORT-003 — Add an inventory checker.** Provide host-side tooling that
  compares a checked-in symbol/source manifest with the claimed upstream slice.
  It may inspect `reference_code/`, but must fail clearly when that optional
  checkout is absent rather than silently passing.
- [x] **PORT-004 — Add layout-vector plumbing.** Define a checked-in,
  deterministic format for upstream size/alignment/offset/value vectors and a
  way to compare those vectors with Omega inspection output once supported.
  Landing vectors before their Omega consumer is acceptable; label that state.

Phase 0 evidence: [port tooling and commands](https://github.com/CathedralOS/Cathedral/blob/f44fa2571184605842b40e997c5cc015eda2bc39/tools/ports/README.md),
[retained licenses](THIRD_PARTY_NOTICES.md), and the checked header source/vector
fixtures. Host inventory and comparator tests pass; expected-vector validation
is not Omega ABI comparison. The current Omega observation adapter remains
unimplemented as explicitly permitted by PORT-004.

## Phase 1 — complete the raw UEFI contract

The immediate target is the `uefi-raw` crate within `uefi-rs`.  Raw UEFI ABI
belongs under `source/contracts/uefi/`.  Higher-level safe wrappers and
Cathedral's authority-bearing boot policy do not belong in this phase.

- [x] **UEFI-000 — Reconcile the existing subset.** Map current
  `uefi.omg` and `boot_services.omg` declarations to the pinned `uefi-raw`
  source and the UEFI specification.  Record collisions, missing fields, local
  policy, and ABI deviations before adding declarations.
- [x] **UEFI-001 — Port scalar foundations.** Status values, GUIDs, handles,
  revisions, time, capsules, memory types/attributes, common enums, and base
  aliases.  Add exact-value and representation vectors.
- [x] **UEFI-002 — Port table foundations.** Table header, system table,
  configuration table entries, and the complete boot-services and runtime-
  services table shapes in specification order.  Include function-slot and
  field-offset vectors; calling a slot remains a boundary concern.
- [x] **UEFI-003 — Port console and image-loading protocols.** Text input/output,
  serial I/O, loaded image, device path, load-file, and shell parameter shapes.
- [x] **UEFI-004 — Port storage protocols.** Simple file system, file, block I/O,
  disk I/O, ATA, SCSI, NVMe, firmware volume/storage, and firmware-management
  raw representations.
- [x] **UEFI-005 — Port display, bus, and machine protocols.** Graphics output,
  PCI/root bridge, USB, IOMMU, RNG, ACPI, memory-protection, and miscellaneous
  protocol shapes and GUIDs.
- [x] **UEFI-006 — Port network protocols.** SNP, PXE, DHCPv4, IPv4/config,
  TCPv4, HTTP, and TLS representations.  This is ABI transcription only, not a
  Cathedral network stack.
- [x] **UEFI-007 — Port HII protocols.** HII database, forms/IFR, strings,
  fonts, images, popup, browser, and configuration representations.  Split this
  into multiple commits if needed, retaining a complete source map.
- [x] **UEFI-008 — Port measured-boot protocols.** TCG v1/v2 raw structures,
  event/log shapes, constants, and GUIDs.  Do not interpret their presence as
  trusted boot or mint Cathedral attestation authority.
- [x] **UEFI-009 — Complete raw-contract conformance.** Close every mapped
  `uefi-raw/src` omission, run all available compile/layout/value checks, and
  produce an explicit list of tests still blocked by Omega.
- [x] **UEFI-010 — Add producer/consumer fixtures.** Build inert table images
  and mock service functions usable by both an Omega-authored UEFI producer and
  a Cathedral consumer.  Tests must demonstrate identical raw layouts; they do
  not grant service authority or perform `ExitBootServices` integration.
  The [hosted native fixture](wiki/history/hardware/uefi/table_images.PORT.md)
  checks the selected 45-field layout geometry, all 376 fixed-image bytes and
  pure mock behavior. Separately compiled x86-64 PE producer and consumer
  DLLs exercise the relocated FreePages slot with valid, invalid and reversed
  arguments under Wine. A changed producer returns the expected failure code.

Phase 1 evidence: the isolated [raw corpus](wiki/history/hardware/uefi-contracts/raw/PORT.md)
records status per slice. Scalar helper tests execute in Omega's semantic
evaluator with a failing assertion control. These checks do not establish
native execution, firmware behavior, or emitted foreign-layout agreement.
The [whole-crate audit](wiki/history/hardware/uefi-contracts/raw/CONFORMANCE.md) covers all 65
pinned raw source files and 4,194 expected measurements. Combined source and
semantic checks pass on a fresh build of Omega `eaa7993`; exact reflection,
projection, union/tail and native-boundary limitations remain recorded there.

## Phase 2 — small, high-yield hardware packages

- [x] **PCI-000 — Port `pci_types`.** Land PCI configuration headers, BDFs,
  command/status flags, BAR encodings, bridge headers, capability walking, and
  extended-capability facts.  Keep byte parsing pure; config-space access is an
  unresolved authority seam.  Add malformed-list, alignment, and overflow
  tests.
- [x] **UART-000 — Audit `uart_16550` against existing facts.** Do not duplicate
  `source/platform/drivers/facts/uart_16550.omg`.  Add omissions and upstream tests, then
  map constructor/read/write behavior into pure plans plus explicit port-I/O
  boundaries.
- [x] **PIC-000 — Audit `pic8259` against existing facts and plans.** Reconcile
  offsets, masks, initialization order, EOI behavior, and existing Cathedral
  tests.  Preserve Cathedral's explicit `PortIo` authority model.
- [x] **X86-000 — Inventory `x86_64` against Cathedral.** Classify every module
  as already represented, generic fact/layout work, instruction boundary,
  policy-bearing Cathedral work, or deliberate rejection.
- [x] **X86-001 — Port missing pure x86 representations.** Addresses, page-table
  encodings, descriptor tables, selectors, registers, flags, MSRs, and
  instruction operands.  Extend existing files rather than introduce parallel
  types.
- [x] **X86-002 — Translate pure x86 algorithms and tests.** Canonical-address
  checks, index extraction, frame/page arithmetic, descriptor construction, and
  table walking.  Actual register access and instructions remain boundaries.

PCI-000 evidence: [PCI port record](wiki/history/hardware/pci/PORT.md), complete
six-file inventory, pinned in-memory Rust witnesses, and ten Omega semantic
behavior groups with ten body-mutating negative controls. Configuration access
remains an explicit authority seam.

UART-000 evidence: [UART audit](wiki/history/hardware/drivers/uart_16550/PORT.md), additive
existing facts, 168 pinned values/ordinals, 45 Rust tests, translated Omega
behavior and body-mutating controls. The existing fact canary passes; live
port-I/O/MMIO and polling remain explicit owner boundaries.

X86-001 representation evidence and X86-002 algorithm evidence: [address arithmetic](wiki/history/hardware/x86_64/paging/addresses.PORT.md)
passes 110 Omega numeric cases, 102 actual pinned Rust witnesses, finite stepping
relations and three body-mutating controls. The [register slice](wiki/history/hardware/drivers/facts/x86_registers.PORT.md)
adds 177 observed constants and 31 tested helpers, including checked STAR
underflow handling. The [descriptor slice](wiki/history/hardware/drivers/facts/x86_descriptors.PORT.md)
adds semantic descriptor cases, complete byte codecs, GDT append and bitmap
plans, four Rust tests and four body mutations; native imported-layout limits
are recorded. Pure representation and detached algorithm tasks are complete
at the documented boundaries; live instruction/provider integration remains separate. The [PTE codec slice](wiki/history/hardware/x86_64/paging/page-entries.PORT.md)
reuses the canonical entry schema: 151 Omega scenarios, 143 actual Rust
witnesses and three body mutations pass. The modernized layout canary demands
all fourteen fields through the existing bit policy; native ABI is not measured.
The [detached table slice](wiki/history/hardware/x86_64/cpu/tables.PORT.md) adds full-array
operations and captured translation: 42 actual Rust mapper calls, 43 Omega
translation scenarios, six table/address fixtures and six body mutations pass.
Complete map/unmap/update routes are covered by the later slice below; live
ownership/invalidation integration remains open.
The [page/frame slice](wiki/history/hardware/x86_64/paging/pages.PORT.md) passes 267 numeric
scenarios, 253 actual Rust witnesses, 15 upstream Rust tests, range/overflow
extras and three body mutations. Checked canonical-gap range deviations are explicit.
The [mapping-decision slice](wiki/history/hardware/x86_64/mapping/mapping-plans.PORT.md) passes
112 actual Rust child/leaf operations and matching Omega decisions, nine extra
assertions and four body mutations. Partial writes on failure are retained;
the later route slice completes this captured mapper orchestration; live
invalidation settlement remains separate.
The [interrupt slice](wiki/history/hardware/drivers/facts/x86_interrupts.PORT.md) passes 73 Rust
observations/target assertions, four Rust tests, Omega option/frame/gate checks,
complete 4096-byte table encode/decode/rejection fixtures and six body mutations.
Canonical gate fields and placements are preserved; imported generated-field
privacy remains an explicitly reproduced layout-consumer limitation.
The [TLB operand slice](wiki/history/hardware/x86_64/cpu/tlb-operands.PORT.md) passes
43 exact-source Rust observations, six actual upstream target assertions, four
Rust tests and Omega semantic checks with four body mutations. Pinned and
AMD-defined range-count recipes are separate; no TLB instruction or invalidation
settlement is claimed.
The [CPUID predicates](wiki/history/hardware/x86_64/cpu/instruction-observations.PORT.md)
complete the remaining RDRAND/SMAP observation helpers: 68 Rust/Omega bit cases
and two body mutations pass. These functions consume supplied register values.
The [cleanup branch slice](wiki/history/hardware/x86_64/cleanup/cleanup-branch.PORT.md) passes
112 actual Rust/Omega singleton-range scenarios, five additional fixtures and
three body mutations. It retains non-present nonzero entries, checks all 512
entries for sibling occupancy and records deepest-first retirement requests.
The [cleanup range cursor](wiki/history/hardware/x86_64/cleanup/cleanup-ranges.PORT.md) adds
bounded, resumable inclusive-range traversal: 13 whole-range Rust witnesses,
18 Omega steps, six additional fixtures and four body mutations pass, including
high-bit and maximum budgets. Exhaustion
retains the exact next page; actual custody, invalidation and reclamation remain
separate integration work.
[Recursive cleanup](wiki/history/hardware/x86_64/cleanup/recursive-cleanup.PORT.md) adds
20 pinned private-body whole-tree witnesses and 40 Omega cases with 40 body
mutations. The recursive self-link participates in occupancy and is never
traversed or retired; no live recursive mapper is constructed.

The [complete route slice](wiki/history/hardware/x86_64/mapping/mapping-routes.PORT.md) passes
208 actual Rust/Omega scenarios, four additional fixture groups and four body
mutations, including partial edits, allocation failures and capture mismatches.
[Mapper conveniences](wiki/history/hardware/x86_64/mapping/mapper-conveniences.PORT.md) add
actual trait-default witnesses, three Omega fixtures and four body mutations.
The [remaining pure-work audit](wiki/history/hardware/x86_64/remaining-pure.RECONCILIATION.md)
now records completion of its twelve historical families.
[Recursive routes and translation](wiki/history/hardware/x86_64/mapping/recursive-routes.PORT.md)
pass 232 route and 90 translation cases against adapted pinned Rust bodies, four
additional checks and nine body mutations. Child allocation, non-present/huge
ancestor rules and partial writes retain the recursive mapper's distinct order.
Subsequent slices below complete the cross-feature algorithm compositions.
[Owned GDT storage](wiki/history/hardware/x86_64/cpu/gdt-storage.PORT.md) now passes 16
actual Rust/Omega scenarios, malformed-input/reset checks and four body mutations,
including full 8192-word import and failed system appends without partial writes.
[Register operand recipes](wiki/history/hardware/x86_64/cpu/register-operands.PORT.md) add
1,323 exact pure-body Rust observations, 14 Omega batches, four rejection cases
and seven body mutations, covering reserved bits, XCR0 validation, CR3/CR8 and
STAR/CET/APIC composition. [MSR word transport](wiki/history/hardware/x86_64/cpu/msr-words.PORT.md)
adds 136 Rust-derived observations, 130 Omega round trips and two body mutations.
No live register methods or instructions execute.
[Numeric mapper topology](wiki/history/hardware/x86_64/mapping/mapper-topology.PORT.md) adds
3,131 Rust numeric witnesses, 3,139 Omega assertions in 22 fixtures and 22 body
controls for offset addition, recursive coordinates and constructor observations.
All 512 recursive indices are covered; pointer/custody operations stay external.
[Explicit memory-encryption state](wiki/history/hardware/x86_64/encryption/memory-encryption.PORT.md)
passes 133 Omega profiles against 1,315 actual Rust observations, an additional
reconfiguration regression and four body mutations. Repeated-mask accumulation
and both bit polarities are preserved; existing captured walkers remain explicitly
on their default physical profile.
[Explicit-profile translation](wiki/history/hardware/x86_64/encryption/encrypted-translation.PORT.md)
adds 330 actual Rust/Omega observations, seven boundary assertions and nine body
mutations for generic mapped translation and captured child identities.
Virtual page-range iterator transitions are covered by the final slice below;
the closure audit retains their exact source anchors.
[Encryption-aware register expressions](wiki/history/hardware/x86_64/encryption/encrypted-registers.PORT.md)
pass 100 Rust reference rows, 800 Omega calls and twelve body controls, preserving
strict CR3 rejection versus APIC truncation and typed-frame operand admission.
[Profile-aware address projection](wiki/history/hardware/x86_64/encryption/encrypted-projection.PORT.md)
adds 240 actual Translate-default/Rust–Omega cases and eight body controls,
including an offset inside a huge frame that reaches the configured bit.
[Profile-aware recursive translation](wiki/history/hardware/x86_64/encryption/encrypted-recursive-translation.PORT.md)
adds 330 adapted Rust-body/Omega observations, one invalid-input check and eight
body controls, preserving recursive whole-word checks and leaf-HUGE errors.
[Profile-aware mapper routes](wiki/history/hardware/x86_64/encryption/encrypted-mapping.PORT.md)
pass 318 checked-interpreter route cases, direct leaf checks, five additional
policies and ten controls. Rust evidence includes 159 actual public mapped calls
and 159 adapted recursive-body observations across eleven configurations.
[Profile-aware cleanup](wiki/history/hardware/x86_64/encryption/encrypted-cleanup.PORT.md)
passes 384 Rust tree references, 430 checked-interpreter bodies and nine controls,
plus a representative const pair. It preserves raw occupancy, decoded retirement
addresses, partial effects and recursive-slot exclusion.
[Profile-aware constructor observations](wiki/history/hardware/x86_64/encryption/encrypted-constructor.PORT.md)
pass 610 adapted Rust-check/Omega cases, ten controls and two const pairs. Virtual
geometry, current-bit frame admission and accumulated-mask entry decoding keep
the pinned order; no recursive page-table object is constructed.
[Profile-aware physical frames](wiki/history/hardware/x86_64/encryption/encrypted-frames.PORT.md)
pass 7,048 cases in 156 checked groups with 156 controls and six const pairs.
The 7,008 public Rust observations span thirteen isolated profiles; forty
additional cases cover invalid geometry. PFNs, arithmetic, range selection and
physical iterator cursor updates preserve current-bit admission and failure
ordering, with checked multiplication overflow as an explicit policy.
The full-source closure review found no remaining pure representation family:
X86-001 is complete at the documented numeric/schema boundary. Native layout,
instruction/provider and proof limits remain separate.
[Virtual page iterator transitions](wiki/history/hardware/x86_64/paging/page-iterators.PORT.md)
pass 1,630 checked cases, 51 body controls and one direct const pair, against
1,626 actual public Rust observations. The
[final closure audit](wiki/history/hardware/x86_64/closure-review.json) checks all 41
source hashes, 27 library and three fact inventories, twelve historical families
and 71 translated anchor overlays plus one represented generic parameter.
X86-002 is complete for the documented 64-bit usize/canonical48/physical52 and
coherent explicit-encryption profiles; no native or universal-proof claim follows.

X86-000 evidence: [full source reconciliation](wiki/history/hardware/x86_64/PORT.md)
classifies all 41 Rust files, 1,307 lexical anchors, 124 supplemental anchors
and 85 test/proof scenarios. Pending rows are reviewed implementation work;
confirmed instruction-catalog gaps are limited to their exact live operations.

## Phase 3 — VirtIO protocol corpus

- [x] **VIRTIO-000 — Port transport-neutral specification types.** Device IDs,
  status bits, feature negotiation, common configuration, notification, ISR,
  and device-specific configuration structures.
- [x] **VIRTIO-001 — Port split virtqueue representations.** Descriptor,
  available, and used rings; event-index arithmetic; validation; wraparound;
  and upstream tests.  DMA ownership is deliberately absent.
- [x] **VIRTIO-002 — Port packed virtqueue representations.** Descriptor/event
  structures, wrap counters, notification data, validation, and tests.
- [x] **VIRTIO-003 — Port transport shapes.** PCI capability and MMIO transport
  representations.  Leave discovery, MMIO access, DMA grants, interrupts, and
  queue activation behind named seams.
- [x] **VIRTIO-004 — Add a pure queue simulator.** Exercise negotiation and ring
  transitions without hardware or DMA.  This is the unit-test target for later
  driver integration.

VIRTIO-000/001 evidence: [protocol and split-queue port](wiki/history/hardware/virtio/PORT.md)
retains 343 expected vectors, 255 actual Rust UEFI-target measurements, 20 upstream
allocation cases, and eight Omega behavior groups with eight body-mutating
controls. All 24 policy declarations check separately; combined fixture/layout
import exposes a recorded compiler diagnostic. No DMA or native ABI claim.

VIRTIO-002 evidence: [packed queues](wiki/history/hardware/virtio/packed.PORT.md)
passes five semantic groups/five body-mutating controls, actual Rust bitfield
checks and 14 Rust UEFI-target layout measurements. Four policy declarations
check independently; wrap/event predicates confer no DMA or ordering authority.

VIRTIO-003 evidence: [transport shapes](wiki/history/hardware/virtio/transport.PORT.md)
retains PCI capabilities, all 30 MMIO and 23 PCI common field descriptions,
and inert ordered access plans. Seven semantic groups and seven body mutations
pass; 28 Rust target geometry measurements agree. Five layout declarations
check independently. Discovery, access and activation remain named owner seams.

VIRTIO-004 evidence: [pure queue simulator](wiki/history/hardware/virtio/simulator.PORT.md)
passes six lifecycle groups and six body-mutating controls for negotiation,
split/packed submission, completion/reuse, wrap and event suppression. Its
eight-slot direct-buffer profile is explicit; asynchronous DMA is not modeled.

## Phase 4 — ACPI tables, then AML

- [x] **ACPI-000 — Inventory and partition `acpi`.** Separate byte/table facts,
  pure table discovery/parsing, platform-topology results, AML parsing, AML
  execution, handler callbacks, and allocator/concurrency assumptions.
- [x] **ACPI-001 — Port table headers and checksums.** RSDP, RSDT/XSDT, SDT
  headers, signatures, lengths, revisions, checksums, and strict bounded-input
  validation.
- [x] **ACPI-002 — Port fixed table parsers.** At minimum FADT, MADT, MCFG, HPET,
  and the tables consumed by the first Cathedral hardware-discovery path.  Add
  valid and malformed byte fixtures.
- [x] **ACPI-003 — Port topology extraction.** Produce inert typed descriptions
  of CPUs, interrupt controllers, timers, and PCI configuration regions.
  Discovery conveys facts, not MMIO or interrupt authority.
- [x] **ACPI-004 — Port AML syntax and namespace construction.** Keep parsing and
  namespace building deterministic and bounded.  Do not attach live operation-
  region handlers yet.
- [x] **ACPI-005 — Port the AML interpreter core.** Arithmetic, values, methods,
  control flow, packages, fields, and upstream semantic tests.  Represent
  operation-region access as an explicit unresolved service boundary.
- [x] **ACPI-006 — Add AML resource limits.** Bound input, namespace growth,
  recursion, method work, and returned data.  Fail closed on unsupported or
  exhausted behavior. Tested for the current bounded Program
  profile; see [scope and evidence](wiki/history/hardware/acpi/pipeline/resource-limits.PORT.md).
- [x] **ACPI-007 — Define the later Cathedral adapter.** Specify—but do not yet
  integrate—the attenuation from discovered regions to separately granted
  physical/MMIO/I/O capabilities.

### Current AML verification

ACPI-004 and ACPI-005 cover the [bounded AML core](wiki/history/hardware/acpi/PORT.md#bounded-aml-core).
All 320 anchors across the six pinned AML source files have dispositions.
The [dispatch checks](wiki/history/hardware/acpi/interpreter/execution/PORT.md#bounded-dispatch)
verify the 64 fixed operation layouts at both widths. Both Linux x86-64
Omega builds (51901d1fca68 and 7c4e09cba19) pass the native method suite.
The release build also passes the operator, loader, resource, lock and
hosted EDU checks.

The Rust test inventory records 63 native translations, one Rust-only
omission and two pending uACPI cases. One BIOS asset awaits redistribution
rights. Live providers and concurrent interpreter access remain separate.
The historical notes below report the scope at each checkpoint.

### AML implementation history

The [headerless loader](wiki/history/hardware/acpi/pipeline/PORT.md#headerless-table-loading)
constructs an interpreter from a DSDT revision. Raw table calls allocate
distinct source units before device initialization. The test helper checks
an optional MAIN and retains the resulting namespace for assertions.

The [PCI_Config word protocol](wiki/history/hardware/acpi/pipeline/PORT.md#pci-configuration-field-locations)
now covers one-, two- and four-byte accesses including a partial Preserve
write spanning two words. The interpreter still needs a provider to
complete each access. No live operation-region handler is installed.

The [method and table frame checks](wiki/history/hardware/acpi/interpreter/execution/PORT.md#method-and-table-frames)
cover argument binding, span limits, nested operations, scope restoration
and loop reentry. Table entry rejects a method context before changing the
runtime. [Pending operations](wiki/history/hardware/acpi/interpreter/execution/PORT.md#pending-operations)
share one constructor. Seven-argument calls and variable Package sizes match
ACPIExec at both widths.

ACPI-004 and ACPI-005 now [check the entire installed table set](wiki/history/hardware/acpi/PORT.md#checked-definition-blocks)
before running the first module in the hosted runner. The [copied platform
loader](wiki/history/hardware/acpi/pipeline/PORT.md#copied-platform-tables)
derives width from the DSDT, shares the module budget across tables and
publishes the native namespace only after the entire set loads. Repeating
an identical SSDT in the stream no longer repeats its module effects.

ACPI-005 now checks [direct object reads](wiki/history/hardware/acpi/aml/operators/object-conversions.PORT.md#direct-object-reads)
and pinned Object buffer and integer conversions in the native operator suite.
Type errors report the expected and actual raw kinds before reference lookup.

ACPI-004 now has an opt-in [native identity](wiki/history/hardware/acpi/pipeline/PORT.md#native-identity)
before module loading. The native `_OSI` requires one String, including
through an alias. The device walk records initialized paths, so a
profile can report a missing required device without retrying initialization.
No interface groups or live providers are enabled.

The [raw opcode fixture](wiki/history/hardware/acpi/PORT.md#raw-opcode-tests)
constructs MAIN around the original stray One test at both AML widths.
Its PkgLength encoder covers all four widths and rejects overflow.

The [three ignored Rust tests](wiki/history/hardware/acpi/PORT.md#test-partitions-and-evidence-limits)
were run explicitly. The indexed region case passed at the pin. The two
reference cases failed there. The native suite checks the original SSDT,
the selected byte, field binding and an invalid index at both widths.

ACPI-005 now tests [five differences from the Rust pin](wiki/history/hardware/acpi/PORT.md#five-tests-with-different-reference-results)
at both AML widths. The method suite checks changed BufferField values
through explicit references and the first unmatched transaction in each
of two original IndexField handler sequences.

All four pinned [package name tests](wiki/history/hardware/acpi/PORT.md#package-names-and-string-lookup)
now have native fixtures. Both Integer widths preserve the declaration scope
of nested package elements and perform a single lookup for String operands.

The native suite covers [seven uACPI README examples](wiki/history/hardware/acpi/PORT.md#uacpi-readme-examples)
from the Rust pin. Fourteen control results agree with ACPICA 20250404,
including both local values after rebinding a reference.

The [Global Lock model](wiki/history/hardware/acpi/ADAPTER.md#facs-global-lock-exchange)
tracks nested ownership and separates local contention from a pending
firmware release. Native tests cover simulated exchanges and retries.
The [original AML fixture](wiki/history/hardware/acpi/PORT.md#global-lock-test-origin)
checks serialization and firmware acquisition requests at both widths.
The [single-caller simulation](tools/checks/acpi/method/synchronization/global_lock_execution.omg)
runs both serialized methods and all four acquisitions and releases. MAIN
returns zero, or eight with the one-byte change to CHEK's success result.
Direct CHEK calls verify the original failure message and return value
at both widths without changing the acquisition timeout.
The [threaded handoff](tools/checks/acpi/lock/main.omg) checks the pinned
two-thread schedule with a simulated FACS word. The live synchronization
provider and concurrent AML execution remain open.

The [hosted adapter path test](tools/checks/acpi/method/fixtures/adapter_path.omg)
covers the Rust adapter's filename replacement and byte limits. It does
not run the external uACPI suite.

ACPI-005 now verifies [saved Index references](wiki/history/hardware/acpi/interpreter/execution/PORT.md#saved-index-references)
after changes to a Buffer, String or Package member. It also checks that
replacing the local itself leaves the selected byte intact.
[Store through a saved reference](wiki/history/hardware/acpi/interpreter/execution/PORT.md#store-through-a-saved-reference)
uses the destination's conversion rules and evaluates a computed package
index once. Tests include named and private values, bytes and package elements.
The [indirect result tests](wiki/history/hardware/acpi/interpreter/execution/PORT.md#indirect-result-destinations)
cover Add, both Divide outputs and ToBuffer. Value operands and read-modify-write
targets retain separate rules.

Direct [FieldUnit description](wiki/history/hardware/acpi/aml/operators/object-concat-described.PORT.md)
now yields `[Field]` per ACPI 6.6 Table 19.31. Evaluating a named Field in
an AML method still requires an explicit read completion.

Pending normal, banked and indexed Field stores retain the evaluated String
or Buffer before its declaring method retires. The runner reports the source
and target registers at both AML widths. [Execution and fixtures](wiki/history/hardware/acpi/interpreter/execution/PORT.md)

The full-table AML reader now traverses DataTableRegion declarations whose
signature, OEM ID and OEM table ID are literal Strings. It returns the complete
declaration when requested and continues to later names and methods. The
native test checks nested and root declarations together with truncation,
duplicate names and unsupported identifier expressions.
[Static lookup and bounds](wiki/history/hardware/acpi/aml/PORT.md) · [Namespace fixture](tools/checks/devices/edu-register/namespace/static_name_checks.omg)

ACPI-004 normalizes ordered AML name components and shares the one-segment
search predicate across namespace, interpreter and routing lookups.
[242 pinned Rust path results](wiki/history/hardware/acpi/aml/PORT.md#component-path-normalization)

All five inline Rust object tests run in the operator suite and as AML methods.
The source inventory maps their original buffer constants to the runnable
fixtures. [Object methods and comparison results](wiki/history/hardware/acpi/PORT.md#five-inline-aml-object-tests)

Three pinned numeric BufferField DerefOf tests now run at both widths with
explicit-reference controls. [Reference and Integer operands](wiki/tools/checks/acpi/method-upstream.md#root-main-methods)

If and While convert String and Buffer predicates at the DSDT integer width.
Method and table-scope checks cover skipped Else arms and predicate reevaluation.
[Branch results and pin differences](wiki/history/hardware/acpi/interpreter/execution/PORT.md#integer-conversion-in-if-and-while-predicates)

Two original uACPI local-reference examples now have permanent module and method
checks, alongside direct-increment and double-dereference controls.
[Cathedral, Rust and ACPICA results](wiki/history/hardware/acpi/PORT.md#uacpi-readme-examples)

The native method suite runs four original upstream MAIN tables for Buffer comparisons, conversions, logical negation and nested Packages. The hosted runner can select members of a returned Package through eight indices. [Test inputs and result checks](wiki/tools/checks/acpi/method-upstream.md#root-main-methods)

Ten pinned host-handler tests now check command and response ordering. Two
firmware methods also expose the expected port read and Store at both Integer
widths. [Hosted trace checks](wiki/history/hardware/acpi/PORT.md#hosted-command-and-response-traces)

The static loader distinguishes recognized opcodes from reserved encodings. Its lexer matches 768 pinned Rust token streams and the empty stream. [Opcode coverage](wiki/history/hardware/acpi/aml/PORT.md#opcode-vocabulary)

The AML NameString decoder maps its three wire prefixes to the pinned source. Tests cover 76 encoded names, including every supported MultiName segment count. [Paths and cursor checks](wiki/history/hardware/acpi/aml/PORT.md#namestring-wire-forms)

PCI_Config regions expose their scope-local AML address properties with individual absence flags and one shared evaluation budget. The original PCI region DSDT identifies 0004:03:02.1. [Source mapping and field boundary](wiki/history/hardware/acpi/pipeline/PORT.md#pci-configuration-region-address-metadata)

Table initializers retain the unresolved Field request when a primary or secondary
definition block rolls back, including nested AML Loads. [Request and rollback checks](wiki/history/hardware/acpi/pipeline/PORT.md#field-requests-during-table-initialization)

Notify retains its resolved receiver and event value, including private method
names and failed definition blocks. [Receiver snapshots](wiki/history/hardware/acpi/interpreter/execution/PORT.md#notification-receivers-at-the-service-boundary)

Stall, Sleep and Fatal expose their evaluated requests to the caller after method
or table-initializer failure. [Argument units and native checks](wiki/history/hardware/acpi/interpreter/execution/PORT.md#arguments-at-the-timing-and-fatal-service-boundary)

A shared Serialized method reports the declaration path and SyncLevel of the
implicit mutex it needs before entry, including during nested table loads.
[Method-entry checks](wiki/history/hardware/acpi/interpreter/execution/PORT.md#shared-serialized-method-entry)

An AML Wait that needs the scheduler reports its Event name and finite or
indefinite timeout, including after table rollback. [Wait behavior and pinned results](wiki/history/hardware/acpi/interpreter/execution/PORT.md#event-signals-and-waits)

SMBus Fields expose the slave address and protocol for all seven accessors.
Buffer Stores retain the input bytes while waiting for the controller.
[SMBus commands and reference checks](wiki/history/hardware/acpi/pipeline/PORT.md#smbus-field-protocols-and-buffers)

Resource-template concatenation preserves embedded 0x79 payload bytes and removes
validated EndTags. [Pinned interpreter and ACPICA results](wiki/history/hardware/acpi/resource_composition/PORT.md#endtags-in-complete-aml-methods)

GenericSerialBus Fields expose the protocol, command byte and optional read
length for all ten ACPI accessors. [Command calculation and reference results](wiki/history/hardware/acpi/pipeline/PORT.md#genericserialbus-protocols-and-command-values)

GenericSerialBus Buffer writes retain the transaction input and its connection
when a method stops at the service boundary. [Store sources and reference results](wiki/history/hardware/acpi/interpreter/execution/PORT.md#genericserialbus-store-input)

GPIO Field requests select the requested pins within each connection group.
[Group bounds and ACPICA comparison](wiki/history/hardware/acpi/aml/namespace/field-namespace.PORT.md#pins-selected-by-a-gpio-field)

Connected Field requests now expose the validated GPIO pin list or I²C
address and speed from a single resource descriptor.
[Decoder and source comparison](wiki/history/hardware/acpi/resources/PORT.md#resource-descriptors-on-connected-field-requests)

GPIO and GenericSerialBus Field requests preserve named and inline connection
Buffers before private AML names retire. [Source ownership and verification](wiki/history/hardware/acpi/aml/namespace/field-namespace.PORT.md#connection-buffers-at-the-field-service-boundary)

EmbeddedControl Fields now describe byte offsets up to 255. The six methods
in the original thermal-zone DSDT retain their required controller reads
or Store. [Offsets, initializer bounds and ACPICA results](wiki/history/hardware/acpi/pipeline/PORT.md#embedded-controller-field-offsets)

Normal SystemMemory and x86 SystemIO fields expose their checked native address interval and bit masks. Three pinned Rust handler tests provide the word, byte and partial-word reference cases. [Results and range limits](wiki/history/hardware/acpi/pipeline/PORT.md#systemmemory-and-systemio-field-addresses)

An unresolved integer Store into a named normal Field retains its declaring OperationRegion and operand. Arithmetic result destinations report the first required read or write, including Divide’s ordered remainder and quotient. The original method-local region test reports the supplied base even after the method drops its private namespace. [Reference results](wiki/history/hardware/acpi/interpreter/execution/PORT.md#normal-field-requests-at-the-region-boundary)

A named BankField request retains the selector Store and the following payload read or Store, including both declaring regions. [Original recording-handler comparison](wiki/history/hardware/acpi/interpreter/execution/PORT.md#bank-selection-at-the-field-service-boundary)

IndexField reads and integer Stores retain both register declarations and the aligned logical byte indices. The five original recording-handler tests and an aligned DWord control cover the data widths and selector bounds. [IndexField requests](wiki/history/hardware/acpi/interpreter/execution/PORT.md#indexed-field-requests)

The DSDT runner seeds the standard scopes, predefined revision and typed Global Lock before table loading. [Namespace bounds and reference results](wiki/history/hardware/acpi/pipeline/PORT.md#initial-firmware-namespace)

The four upstream namespace-path tests and two name-search DSDTs have source-level mappings. [Native assertions and original fixture results](wiki/history/hardware/acpi/aml/PORT.md#pinned-namespace-regression-tests)

Raw AML name formatting now preserves the original components, including interior
prefixes. [Source and bounded cases](wiki/history/hardware/acpi/aml/namespace/name-text.PORT.md#ordered-component-text)

Name and entry construction now shares the same segment and alias representation in the loader and field parser. [Source coverage](wiki/history/hardware/acpi/aml/PORT.md#constructing-namespace-names-and-entries)

The [native ACPI identity policy](wiki/spec/boot/firmware_compatibility.md) is settled.
Installing the host objects and testing firmware branches remain
[adapter work](wiki/history/hardware/acpi/ADAPTER.md#firmware-identity).

A supplied OEM catalog is visible during DSDT initialization. Module-level LoadTable misses return Zero. A matching catalog block or a checked Load Buffer can initialize further tables within the shared source and work limits. [Catalog fixtures](tools/checks/acpi/method/tables/catalog_loads.omg)

The module loader installs checked secondary definition blocks transactionally and retains source ranges across tables. Its source ledger recognizes the same SSDT across host table streams and AML Buffers. OEM catalog loads retain their own checked headers. [Cross-table calls, budgets and rollback](wiki/history/hardware/acpi/pipeline/PORT.md#loading-secondary-definition-blocks)

Fatal evaluates its argument before requesting the host service. The recording Rust handler and the two-width Cathedral fixture verify operand order and argument side effects. [Fatal service boundary](wiki/history/hardware/acpi/interpreter/execution/PORT.md#service-boundary-and-integration)

Signal, Reset and immediately decidable Wait operations now run on the Program's Event objects. Blocking waits require a scheduler. [Counter semantics and reference results](wiki/history/hardware/acpi/interpreter/execution/PORT.md#event-signals-and-waits)

Timer reads and BreakPoint statements expose their pending host operation.
The hosted runner can explicitly select debugger-service mode. [Clock units and debugger profiles](wiki/history/hardware/acpi/interpreter/execution/PORT.md#timer-reads-and-debugger-stops)

The debugger-service profile retains Integer, String, Buffer and nested Package values presented to Debug, including method-private bytes after their declaring frame retires. [Debug writes and interpreter comparisons](wiki/history/hardware/acpi/interpreter/execution/PORT.md#values-written-to-debug)

Shared mutex and Global Lock Acquire and Release expose a typed request
while waiting for an external synchronization provider. [Receiver and timeout](wiki/history/hardware/acpi/interpreter/execution/PORT.md#shared-mutex-requests)

Method-private mutexes and Serialized methods share SyncLevel ordering. Directly nested Serialized calls acquire on entry and release on return. [Bounds and original interpreter results](wiki/history/hardware/acpi/interpreter/execution/PORT.md#method-private-mutexes)

Notify resolves the target identity and evaluates the value before requesting OS delivery. [Target types and ACPICA notification trace](wiki/history/hardware/acpi/interpreter/execution/PORT.md#notify-operand-evaluation)

Device initialization runs the root and system-bus methods before the device walk and preserves children of functioning bridges. A stopped initializer returns its pending Field, connection bytes or host request with the failing path. [Ordering, status rules and reference traces](wiki/history/hardware/acpi/pipeline/PORT.md#device-initialization)

[Named evaluation](wiki/history/hardware/acpi/pipeline/PORT.md#optional-named-evaluation)
reports the requested path for a missing required object. Optional queries
return absence for that leaf. Both preserve failures inside a method.

Four original uACPI README examples now have a pinned MIT source, compiled fixtures and three-way results. [Provenance and observations](wiki/history/hardware/acpi/PORT.md#uacpi-readme-examples)

Eight conversion, concatenation and slicing operators now accept computed package or byte destinations. Both widths preserve the full expression result across a one-byte target write. [Method fixtures and reference results](wiki/history/hardware/acpi/interpreter/execution/PORT.md#computed-result-targets)

The Index and CondRefOf operators can retain a reference in a computed package slot. [Aliasing and conditional-target checks](tools/checks/acpi/method/objects/references/indexed_references.omg)

DefLoad now evaluates the destination and checks the named source before requesting a region reader or the running Program's installer. [Buffer and region cases](wiki/history/hardware/acpi/interpreter/execution/PORT.md#load-source-and-destination)

The namespace cursor traverses levels in NameSeg byte order and supports
skipping a subtree. Five complete visit sequences match the pinned Rust
traversal. [Cursor semantics and checks](wiki/history/hardware/acpi/aml/PORT.md#namespace-level-traversal)

Namespace binding now reports the first missing containing level through its
checked lookup. [Parent-level coverage](wiki/history/hardware/acpi/aml/PORT.md#containing-namespace-levels)

The AML region descriptor preserves the declaring scope, 64-bit base and length,
and all 256 region-space bytes. The pinned interpreter comparison covers every
ID. [OperationRegion source map and verification](wiki/history/hardware/acpi/aml/namespace/operation-regions.PORT.md)

DataTableRegion evaluates all three String selectors before reaching the
external table-provider boundary. [Pinned and ACPICA behavior](wiki/history/hardware/acpi/aml/namespace/operation-regions.PORT.md#datatableregion)

Table-level OperationRegion operands now use the method evaluator. Computed
addresses, lengths, and the pinned indexed-buffer-field initializer match
ACPICA's descriptors. [Computed offsets and lengths](wiki/history/hardware/acpi/aml/namespace/operation-regions.PORT.md#computed-offsets-and-lengths)

Table-scope CreateField and fixed-width buffer fields now evaluate their
operand expressions and retain the resulting names. [Backing and bit-range checks](wiki/tools/checks/acpi/method-upstream.md#computed-buffer-field-declarations)

DefLoadTable now evaluates its six inputs in order before requesting an external table catalog. [Method and module checks](wiki/history/hardware/acpi/pipeline/resource-limits.PORT.md#requests-for-secondary-tables)

Stall and Sleep evaluate their durations before deferring to the timing service. [Operand order, conversions and module failures](wiki/history/hardware/acpi/interpreter/PORT.md#timing-operands)

ACPI-005 now evaluates computed BankField selectors during table initialization.
The top-level and conditional fixtures retain each field across later methods.
[Bank selector metadata and upstream comparison](wiki/history/hardware/acpi/aml/namespace/field-indirect.PORT.md#computed-bank-selectors-during-table-initialization)

ACPI-005 executes method-local IndexField and BankField declarations. The
bank selector is evaluated once per execution of the declaration, including
each loop iteration. Indexed reads and banked writes still require a region
handler. [ACPICA comparisons and limits](wiki/tools/checks/acpi/method.md#method-local-indexfield-and-bankfield)

ACPI-004/005 now initialize module-level Store, Increment and Decrement at
the DSDT Integer width, sharing interpreter fuel with calls inside each
initializer. Four original upstream tables reproduce the expected scalar
and buffer changes. [Tables and checks](wiki/tools/checks/acpi/method-upstream.md#module-initialization)

Module If/Else and While now share the same bounded interpreter as method
control flow. The pinned while.asl fixture matches ACPIExec across four
module variables. [Control-flow observations](wiki/tools/checks/acpi/method-upstream.md#module-control-flow)

Executed conditional blocks now retain ordinary namespace declarations and
method definitions. A field and method declared in a taken branch reproduce
ACPICA's buffer bytes and result at both Integer widths.
[Conditional checks](wiki/tools/checks/acpi/method-upstream.md#persistent-declarations-in-conditional-blocks)

Conditional declarations can enter and reopen namespace scopes. The native
fixtures cover nested relative lookup, a method declared inside a Device,
and restoration on Break and Continue. [Scope and depth checks](wiki/tools/checks/acpi/method-upstream.md#scopes-inside-module-control-flow)

The width-aware module loader snapshots named Integer sizes for Buffer and
VarPackage declarations. The pinned package.asl reproduces both package
sizes and all 15 members around a Store to the size object. Computed sizes
in table Names also execute under the table’s work budget and preserve the
namespace and source transaction on failure.
[Original table and bounds](wiki/tools/checks/acpi/method-upstream.md#named-sizes-in-module-declarations)

All 19 pinned AML assets have recorded verification outcomes. The original
multi-table fixture loads both source units transactionally and the full
PC BIOS routing table matches ACPIExec on all 128 rows.
[Coverage and limits](wiki/tools/checks/acpi/method-upstream.md#remaining-pinned-tables)

For ACPI-004 the bounded loader now applies namespace search rules to the
source of an Alias, with [nested-scope checks](wiki/history/hardware/acpi/aml/PORT.md#alias-source-lookup).
The canonical loader retains iASL's constant-false External declarations as
import metadata and the full-table scanner traverses the same blocks. A q35 DSDT with two externals preserved both routing packages and
the local GSIF alias. [External declaration fixtures](wiki/history/hardware/acpi/aml/PORT.md#external-declarations-in-full-tables).

The full-table scanner also traverses Noop and Name objects with literal-count VarPackage
initializers. [Full-table package checks](wiki/history/hardware/acpi/aml/PORT.md#noop-and-varpackage-declarations-in-full-tables)

The bounded loader installs the five fixed-width Create*Field declarations
from named source Buffers and literal offsets. The fixture exercises an alias,
an enclosing-scope lookup and the final valid byte. Its six field values and
two ObjectType results agree with ACPICA. [Buffer field declarations](wiki/history/hardware/acpi/aml/PORT.md#fixed-width-buffer-field-declarations)
The full-table reader now traverses these declarations and includes their
names in scope lookup. Three selected routes survived a q35 DSDT variation
with all five opcodes. [Full-table field checks](wiki/history/hardware/acpi/aml/PORT.md#fixed-width-buffer-fields-in-full-tables)
CreateField declarations with literal bit ranges now produce Buffer reads of
the declared width, including one-bit fields. Fixed fields larger than the
active Integer width also return Buffers. [32-bit and 64-bit method checks](wiki/tools/checks/acpi/method.md#variable-width-buffer-fields)

Methods can declare temporary BufferFields from evaluated source, index and
width operands. Names retire on return, error and work exhaustion. The caller
retains its own fields across a nested invocation. [Method-local field checks](wiki/tools/checks/acpi/method.md#fields-declared-inside-a-method)

Executable OperationRegion evaluates base and length, and method-local Field
installs descriptors over temporary or previously declared regions. The first
attempted region read or write reports UnresolvedRegion. [Method and lifetime checks](wiki/tools/checks/acpi/method.md#operationregion-and-field-inside-methods)

Nested Package initializers now evaluate register-sized Buffer and VarPackage
members. The hosted runner executes the unmodified complex_package method
through its Debug write with no debugger attached and returns zero. [Corpus run and control](wiki/tools/checks/acpi/method-upstream.md)

Methods can open existing namespace scopes and create Device, Processor,
PowerResource and ThermalZone blocks. Two DSDTs exercise repeated calls,
nested names and cleanup. [Checks and independent results](wiki/tools/checks/acpi/method.md#namespace-scopes-inside-methods)

A running method can declare and call a nested Method. The runtime checks
its declaration-time scope, flags and source span on invocation.
[Calls and namespace lifetime](wiki/tools/checks/acpi/method.md#methods-declared-inside-a-method)

Method-local Alias declarations share their source object. Returning or
failing removes the alias name and preserves its source. [Invocation and lifetime checks](wiki/tools/checks/acpi/method.md#aliases-inside-methods)

Method-local Mutex and Event declarations share the table decoder and retire
on method exit. Signaling an event reaches the synchronization service boundary.
[Object types, flags and cleanup](wiki/tools/checks/acpi/method.md#mutex-and-event-declarations-inside-methods)

The interpreter can now execute method-local Name declarations. Returned
data survives namespace retirement. Two unmodified embedded String Store
examples match ACPIExec. [Name declaration checks](wiki/tools/checks/acpi/method.md#name-declarations-inside-methods)

ACPI-000 evidence: [partitioned inventory](wiki/history/hardware/acpi/PORT.md)
classifies 52 Rust files, 1,581 anchors, 66 Rust tests and 19 ASL/AML assets.
The pinned Rust workspace ran all default tests on Linux x86-64: 63 passed
and three carried upstream ignore attributes. The named-method runner also
compared the original touchpad _CRS Buffer byte for byte with ACPIExec.
[Pinned verification](wiki/history/hardware/acpi/PORT.md#pinned-rust-verification)
The native suites retain 18 of the 19 standalone AML/ASL assets. Seven
original tables exercise module control flow, method calls, object types,
scopes, power state and Buffer fields. The captured PC BIOS ASL retains its
separate provenance review. The exact field requests and conversion outcomes
of the other four tables have [native assertions](tools/checks/acpi/method/fixtures/tables/original_field_and_conversion_tables.omg). [Original initializer checks](wiki/tools/checks/acpi/method-upstream.md#original-table-initializers)

ACPI-001 evidence: [bounded header parser](wiki/history/hardware/acpi/tables/headers.PORT.md)
checks RSDP revisions 0/2 and SDT/root entries in a 4096-byte input profile,
with strict lengths and checksums and raw OEM bytes. All 65 semantic scenarios
and three body-mutating controls pass; 88 wire vectors and 65 pinned signatures
are audited. The native slice API now validates the complete 8,309-byte q35 DSDT,
including its checksum, before the EDU routing queries. ACPI-004 now locates
the static routing package by its absolute AML path, including when another
declaration moves it within the table. The [firmware routing canary](wiki/tools/checks/devices/edu-register.md#check-the-raw-routing-package) checks all 128 entries.
The [EFI witness](wiki/tools/checks/devices/edu-register.md#firmware-bar-discovery) also
reads OVMF's ACPI 2.0 RSDP, follows its XSDT to the unique FADT and reads
the complete DSDT through the FADT address. Each physical read is bounded by
the live EFI descriptor map. The three table checksums passed in four boots,
and changing the final byte of the DSDT copy failed its checksum each time.
The EFI configuration entry supplies an address for the RSDP. The reader
now checks all 36 bytes against the same acquired descriptor map as the
XSDT, FADT, MADT and DSDT before accessing that address. The portable q35
controller check consumes a copied MADT in the ACPI library.
The host AML Program executes the captured root `_PIC` with both interrupt models
and observes the corresponding namespace writes on the original and relocated DSDTs.
The same Program executes the PCI root `_PRT` control flow and suspends at
the named return. Both selected packages are read from the original table.
All 256 device/pin/model selections agree with independent ACPICA method
evaluations. The EFI witness now executes both methods on OVMF’s live table
and checks each model’s INTA link for EDU slots 1, 2 and 3. For the APIC links, the canary also resolves the selected Device, checks
its hardware ID and decodes its current interrupt descriptor from the DSDT.
Both method calls now use the integer width declared by the DSDT revision.
The fixed loader and the full-table declaration scanner share literal decoding.
The sized reader produced ACPICA’s 32-bit and 64-bit results for Ones and
a high-bit QWord and rejected a truncated QWord in the bounded fixture.
The q35 endpoint query now checks all 128 APIC rows using Device bindings from
the DSDT. A nearer PCI0 interrupt link overrides the system-bus link. Integer
and Field bindings at that path stop the lookup. The declaration walker
recognizes Field members through the bounded Field decoder.
ACPICA independently returned GSIs 16 through 23. Interrupt delivery to an
admitted userspace driver remains open.

ACPI-002 evidence: [fixed parsers](wiki/history/hardware/acpi/tables/fixed.PORT.md) cover GAS,
FADT, all 17 pinned MADT entry kinds, MCFG and HPET. All 291 Omega scenarios and
three body mutations pass; 236 compiled Rust declaration layout facts and 30
pinned flag getter observations provide separate reference evidence.
The hosted [MADT boundary fixture](tools/checks/devices/edu-register/tables/madt_bounds.omg)
also reads the last two-byte entry in a full 4 KiB snapshot and checks a
shorter declared extent, truncation, end of table and invalid offsets.

ACPI-003 evidence: [topology extraction](wiki/history/hardware/acpi/tables/topology.PORT.md)
passes 77 Omega scenarios and three body mutations. Ordered typed CPU/controller
facts, timer descriptions and checked PCI-region queries retain unknown entries
and separate observed boot identity from table order. ECAM uses bus-0-relative
addressing. The native q35 topology reader and EFI witness now traverse the
complete MADT reached from OVMF's XSDT. One- and two-CPU guests confirmed
the I/O APIC, its GSI base and the effective local APIC address. Broader native
coverage, NUMA extraction and hardware activation remain open.

ACPI-007 evidence: [adapter contract](wiki/history/hardware/acpi/ADAPTER.md) specifies
discovery snapshots, named source custody, device-scoped requests, conserved
attenuation, complete transfer/page footprints, mediated versus placed lifetimes,
and teardown/rejection obligations. This is a specification milestone; no grants,
provider integration or adapter execution tests are claimed.

The native method canary also runs AML `ToBuffer` on Integer, String and Buffer
operands and checks named-target replacement and failed Package conversion.
The [fixture and ACPICA results](wiki/tools/checks/acpi/method.md#explicit-buffer-conversion)
record the bytes and retained target.

The same interpreter runs `ToDecimalString` and `ToHexString` against the
[pinned numeric formats and ACPICA fixtures](wiki/tools/checks/acpi/method.md#explicit-numeric-string-conversion),
including bounded expansion and a named target.
The [ToString fixture](wiki/tools/checks/acpi/method.md#bounded-tostring-conversion)
checks source and length coercion, early NUL, zero length and target preservation
after an invalid ASCII byte.

Explicit field references retain their identity through AML method returns. Ordinary operands
read the field at the DSDT Integer width. [Field reference checks](wiki/tools/checks/acpi/method.md#explicit-field-references)

Method-created PCI routing packages can now resolve link Devices through
aliases and use the canonical device’s current IRQ resource.
[Decoder and verification](wiki/history/hardware/acpi/pci_routing/PORT.md#device-references-returned-by-a-routing-method)

Computed Packages retain references to all eight non-data namespace types.
A FieldUnit used as package data reports its required read.
[Namespace node and quota checks](wiki/tools/checks/acpi/method.md#non-data-namespace-references-in-method-packages)

Packages constructed by methods capture named BufferField values, including aliases and
width-dependent QWord fields. [Package field fixture](wiki/tools/checks/acpi/method.md#named-fields-in-method-created-packages)

VarPackage now evaluates runtime count expressions within the AML envelope. The shared
work budget covers surplus initializer validation. [Runtime count cases](wiki/tools/checks/acpi/method.md#runtime-varpackage-counts)

Arithmetic writes now update named BufferField backing, including both Divide destinations.
[Increment, Decrement and arithmetic target cases](wiki/tools/checks/acpi/method.md#arithmetic-writes-to-named-fields)
Arithmetic targets also accept an Index into a Package, String or Buffer.
[Index target readbacks](wiki/tools/checks/acpi/method.md#arithmetic-writes-through-index)

Runtime Buffer size expressions share the same bounded TermArg evaluation as VarPackage.
[Buffer construction and ACPICA observations](wiki/tools/checks/acpi/method.md#runtime-buffer-sizes)

Nested Buffer and VarPackage sizes resolve named objects and aliases in their
declaring scope. A method or arithmetic expression used as a nested size shares
the caller’s work budget. Region-backed sizes return a detached Field read request.
[Named size inputs and outcomes](wiki/tools/checks/acpi/method.md#sizes-inside-nested-package-initializers)

FromBCD and ToBCD run through the method executor with a null, named or
local destination. All sixteen width/method combinations matched ACPICA on
the value or rejection. [BCD source map and method results](wiki/history/hardware/acpi/interpreter/values/bcd-methods.PORT.md)

Nine original Rust cases for object conversion and namespace paths have native
Omega equivalents. The namespace query checks the starting scope before
searching enclosing levels. [Cases and limits](wiki/history/hardware/acpi/aml/PORT.md#pinned-object-and-path-tests)

The native method suite also executes 32 arithmetic and logical methods at both DSDT widths. All 64 results match ACPICA. [Pinned interpreter comparison](wiki/history/hardware/acpi/interpreter/PORT.md#arithmetic-and-logical-methods)

The object metadata query now preserves raw reference types, while the AML ObjectType opcode resolves their targets. [Pinned Rust type map and native checks](wiki/history/hardware/acpi/aml/objects/object-queries.PORT.md#raw-types-and-resolved-objecttype)

The FACS Global Lock word transitions match 40 observations from the pinned implementation. Atomic FACS access and firmware notification require the provider. [Exchange contract](wiki/history/hardware/acpi/ADAPTER.md#facs-global-lock-exchange)

Revision now has the same value in declarations, package elements and executing methods. [Revision checks](wiki/history/hardware/acpi/interpreter/execution/byte-literals.PORT.md#revision-in-method-operands)

Seventeen complete conversion, Mid and SizeOf methods match ACPICA at both DSDT Integer widths. [Conversion comparisons](wiki/history/hardware/acpi/interpreter/PORT.md#full-method-conversion-comparisons)

ACPI-005 native coverage includes the integer opcode dispatcher at 32 and 64 bits, divide-by-zero, width-limited shifts and BCD boundaries. See the [scalar cases](tools/checks/acpi/operator/scalar_checks.omg).
The [native method canary](wiki/tools/checks/acpi/method.md) also loads and
executes a 214-byte AML term list through the public program API. Native SizeOf
reports named Buffer and Package sizes and local and argument String sizes.
The integer case retains the pinned port behavior documented in the canary. Five results
cover immediate return, Add with method arguments, both arms of an If, and
nested calls. All match ACPICA. Wrong arity and exhausted work return no value.
The same canary executes inline String and Buffer literals, slices String and
named Buffer objects with Mid, and checks result quotas and zero padding through
the retained object store. The complete AML syntax, interpreter corpus and
firmware integration stay open.

ACPI-005 partial evidence: [integer/byte helpers](wiki/history/hardware/acpi/interpreter/PORT.md)
pass 150 Omega scenarios and three body controls, including five translated
upstream object-test scenarios. Width-aware arithmetic, BCD, bit copying and
bounded conversions preserve explicit primary-spec corrections. Method/context,
namespace/target and generic object operations were outside that helper slice.
The [string/number helpers](wiki/history/hardware/acpi/interpreter/values/string_numbers.PORT.md)
add 200 checked-interpreter pairs and four constant-evaluation pairs, with 116
actual Rust parser observations and 76 labelled formatting mirrors. Strict versus
pinned ASCII parsing and atomic bounded output are explicit; generic conversion
opcodes remain pending.
[Bounded byte comparisons](wiki/history/hardware/acpi/interpreter/values/byte_comparison.PORT.md)
add 81 checked-interpreter pairs, four const pairs and 62 public Rust observations.
Primary lexicographic versus pinned length-first Buffer ordering is explicit;
generic logical opcode conversion/dispatch remains pending.
[Resource-template composition](wiki/history/hardware/acpi/resource_composition/PORT.md)
adds 25 checked-interpreter pairs and four focused const pairs, with 23 labelled
private Rust result-block mirrors and nine accepted-profile byte agreements.
Complete input preflight precedes writes; all 4096 output bytes are checked.
The [native ConcatRes fixture](wiki/tools/checks/acpi/method.md#concatenaterestemplate)
now executes opcode 0x84, checks a Local and an equal-extent named Buffer, and
preserves the named target on malformed inputs and output overflow.
[Same-type concatenation](wiki/history/hardware/acpi/interpreter/values/byte_concat.PORT.md)
adds 63 checked-interpreter pairs and three const pairs, checking all 256 output
bytes for integer, Buffer and ASCII String results. Reference evidence separates
49 private append-expression observations from 162 public conversion/access
calls. Generic implicit conversion and Concatenate opcode/target integration
remain pending.
The [integer method executor](wiki/history/hardware/acpi/interpreter/execution/PORT.md)
now passes 79 actual Omega checked-interpreter cases and 79 changed-body controls.
It executes integer method bytes, nested calls, existing named/alias targets and
bounded If/Else/While/Break/Continue with shared fuel. Current frame-admission
constant proof and its mutation control also pass; full bytecode evidence is the
distinct checked-interpreter stage. Definition observations preserve original
scope across aliases/rebinding. Generic values, fields,
packages, dynamic declarations and multi-unit source management remain pending.
Unresolved region/synchronization/service results grant no live access.
An additional [public Rust interpreter probe](https://github.com/CathedralOS/Cathedral/blob/f44fa2571184605842b40e997c5cc015eda2bc39/tools/ports/acpi/aml-public-execution/README.md)
records 49 finite loader/evaluator cases, including 24 successful value/state
agreements. Other errors/differences and thirty explicit exclusions remain
recorded; no device/time/synchronization callback occurs.
The same public harness also retains 94 generic object observations: 85 values,
six evaluator errors and three caught panics. Reference-wrapper identity,
argument assignment, package sharing, byte copying and conversions expose
documented pin/spec differences; generic Omega integration is still pending.
The [loader-to-executor pipeline](wiki/history/hardware/acpi/pipeline/PORT.md) now
captures method observations during declaration, rolls them back with failed
loads and owns a single initialized source snapshot. All 22 pipeline pairs,
27 original parser pairs, 79 executor pairs and 18 unchanged field-parser pairs
pass the current checked-interpreter regression. Earlier parser and
frame-admission const proofs retain their original hashes as historical evidence
after the additive reference-model change. Multi-unit dispatch and full AML semantics remain pending;
ACPI-004/005/006 stay open.

[Canonical object references](wiki/history/hardware/acpi/aml/objects/object-references.PORT.md)
add full/transparent unwrap, stable-ID reference allocation, payload copy and
complete package-chain selection. All 160 checked pairs, five const pairs and
116 public immutable Rust observations pass. Generic opcode integration remains ordinary implementation work.

[Owned byte storage](wiki/history/hardware/acpi/aml/storage/byte-storage.PORT.md) adds canonical
Source/Owned String and Buffer cases, stable indexed fields and affine Program
ownership. All 138 storage/composition pairs, 306 existing regression pairs, eight
const pairs and 21 labelled Rust observations pass. Mutations validate and stage
their complete result before publishing; failures preserve the entire store.
Current model-migration regression receipts live under
`tools/ports/acpi/aml/owned-bytes/regressions/`; earlier receipts keep their
original hashes as historical evidence. Generic opcode dispatch and complete
AML resource accounting remain pending.

[Pinned name resolution](wiki/history/hardware/acpi/aml/objects/object-queries.PORT.md#pinned-name-resolution)
checks the eight-iteration boundary separately from the shared 64-object
limit. The resolver stops immediately at a terminal value or failure.

[Canonical object queries](wiki/history/hardware/acpi/aml/objects/object-queries.PORT.md) add
mixed name/reference resolution under one inspection budget, numeric ObjectType
and validated SizeOf components. All 96 checked pairs, 306 regression pairs,
three const pairs and 44
public Rust observations pass; 41 numeric results agree, while two explicit
errors and one load panic remain recorded pin differences. Namespace get/bind
maximum-ID guards now use staged u64 comparisons. Generic opcode integration
and absent Object variants remain pending.

[ASL textual name conversion](wiki/history/hardware/acpi/aml/namespace/name-text.PORT.md) adds
canonical path parse/format, case folding, bounded prefix/segment grammar and
fully initialized output. Its 150 checked pairs (including 35 name-guard cases),
three const pairs and 84 public Rust observations pass. Text conversion does not
complete runtime DerefOf, namespace lookup or generic opcode integration.

[Method and device-status facts](wiki/history/hardware/acpi/aml/objects/object-metadata.PORT.md)
adds pure metadata decoding, verified against 448 actual public Rust observations
in 56 checked pairs and one constant pair. It does not implement synchronization
or device-enumeration policy.

[Byte literal preflight](wiki/history/hardware/acpi/interpreter/execution/byte-literals.PORT.md)
adds bounded String and constant-size Buffer parsing/admission, with active-block
limits, source identity and 32/64-bit BufferSize normalization. Its 75 checked
pairs, three constant pairs and 47 actual public Rust observations retain exact
source hashes. It allocates no caller object and does not yet wire executor
decode/retirement, dynamic BufferSize or Package evaluation.

The [native static loader check](wiki/history/hardware/acpi/aml/PORT.md#native-static-loader-verification) exercises integer declarations, method observations, term budget exhaustion and transactional rollback after truncation.

The static declaration walker also traverses PowerResource and ThermalZone scopes.
A nested iASL 20250404 fixture checks the two complete declarations, the
PowerResource header and the initializer of its child Name. ACPICA returns 7
for that child. Truncated headers and a request for the wrong container kind
are refused. [Static AML namespace coverage](wiki/history/hardware/acpi/aml/PORT.md)

Static declaration lookup recognizes Event and Mutex objects by kind and
returns their complete encoded spans. An iASL fixture with both objects and a
trailing Name matched ACPICA namespace types and the value 42. The native
scanner checks name collisions, truncated definitions and wrong-kind lookups.

Static namespace lookup also walks named members of IndexField and constant-bank
BankField packages. On three iASL-compiled extensions of the captured q35 DSDT,
unrelated field names preserved the slot 1 route to GSI 21. A local GSIF in
either declaration hid the outer interrupt-link Device. Both the native scanner
and ACPICA 20250404 found the trailing TAIL integer. Dynamic BankValue terms
still require evaluation.

ACPI-004 native verification covers bounded NameString decoding, relative path resolution, alias identity on rebinding and rollback on missing levels. Nested Scope reopening also matches [three ACPICA reads](wiki/history/hardware/acpi/aml/PORT.md#reopening-an-existing-scope). See the [native verification commands](wiki/history/hardware/acpi/aml/PORT.md#native-namestring-and-namespace-verification).

ACPI-004 partial evidence: [static AML syntax and namespace](wiki/history/hardware/acpi/aml/PORT.md)
passes 27 Omega scenarios with 27 body mutations and an 18-file source check.
It covers NameString/package framing, literal/package values, static declarations,
retained method bodies, stable aliases, scoped lazy references and transactional
loader errors under explicit capacities/budgets.
[Namespace-level removal](wiki/history/hardware/acpi/aml/namespace/namespace-removal.PORT.md)
adds validated transactional subtree removal with same-path object/alias and
stable-ID preservation. All 44 checked pairs, two constant pairs and 12 public
Rust observations pass. This pure operation does not implement AML Unload or
object reclamation.
[Field declaration metadata](wiki/history/hardware/acpi/aml/fields/PORT.md) adds 18
semantic cases, 18 body mutations and a 19-file source check for Field, IndexField,
BankField and all five FieldList forms. Dynamic BankValue/BufferSize bodies remain
explicitly unparsed or opaque. Those original parser receipts are historical after
the shared metadata owner moves into the AML package.
[Normal Field namespace installation](wiki/history/hardware/acpi/aml/namespace/field-namespace.PORT.md)
adds staged installation into the canonical object/namespace store, complete
access/connection metadata, stable region identity and whole-load rollback.
All 38 checked loader pairs, one constant pair, 20 metadata/consumer pairs and
three selected upstream protocol owner-migration pairs pass in the recorded
isolated worktree. The original parser/protocol receipts remain historical.
Two additional complete DSDTs cover reserved offsets, access attributes, both
connection forms and normal, index and bank object identities. All four
ObjectType queries agree with ACPICA. [FieldList checks](tools/checks/acpi/method/fields/field_list_controls.omg)
[BankField/IndexField namespace installation](wiki/history/hardware/acpi/aml/namespace/field-indirect.PORT.md)
adds explicit canonical register identities and extends the same transaction.
All 100 loader pairs, six unresolved-boundary pairs and three shared-comparator
pairs pass in the recorded isolated worktree. Dynamic BankValue and full interpreter behavior remain
ordinary implementation work; ACPI-004 stays open. The separate integer executor does not
complete these syntax/resource-limit milestones.
[Normal Field geometry](wiki/history/hardware/acpi/field_access/PORT.md) adds aligned
access footprints, bounded chunk plans and scalar extract/merge arithmetic, with
451 checked pairs, three constant pairs and 362 public synthetic-memory
observations. Lock and Preserve-read requirements are inert facts. Complete
field execution and evaluator/provider integration remain pending.
[Detached Bank/Index sequencing](wiki/history/hardware/acpi/field_protocol/PORT.md)
adds validated selector/data geometry, aligned Index byte selectors and ordered
read/write actions. All 204 checked pairs, three constant pairs and 60 public
Rust observations pass; the public comparison preserves 32 explicit differences.
Register widths remain independent, selector overflow rejects before a recipe,
and lock requirements stay unmet. Payload transfers, namespace installation,
synchronization and provider/opcode execution remain pending; ACPI-005 stays
open and aggregate source counts are unchanged.
The ACPI resource inventory accounts for all 87 source anchors, including its
five original Rust tests. Native checks cover all 256 DMA flags.
[Flag counts and reproduction](wiki/tools/checks/acpi/resource.md#dma-flag-coverage)

[Resource descriptor parsing](wiki/history/hardware/acpi/resources/PORT.md) adds 210
checked-interpreter pairs, four const pairs and 187 actual public Rust observations,
including 64 normalized supported-result agreements.
It checks bounded envelopes, strict EndTag/checksum behavior, IRQ/DMA/I/O,
FixedMemory32, address, ExtendedIRQ, GPIO and I²C descriptors. Aggregate dispatch
covers every pin-supported family; other defined families retain explicit
unsupported spans. Numeric connection facts grant no hardware or namespace
authority. Runtime resource integration remains pending; ACPI-004/006 stay open.
The [public PCI routing probe](https://github.com/CathedralOS/Cathedral/blob/f44fa2571184605842b40e997c5cc015eda2bc39/tools/ports/acpi/pci-routing/README.md) adds 101
original AML/resource fixtures using the pinned public loader and routing APIs.
It records 74 successful decodes and 69 successful routes, with errors/panics
separated and zero forbidden callbacks.
The [detached PCI routing kernel](wiki/history/hardware/acpi/pci_routing/PORT.md) now
passes 117 checked pairs for strict four-member `_PRT` rows, complete output
validation, captured link-level lookup, `_CRS` requests and physical SourceIndex
selection after complete resource-template validation. It reuses canonical AML
storage and resource types. Shared name/namespace guards stage unsigned counts
before comparison; maximum-count regressions and fresh 96 query/27 parser pairs
pass, while prior source-bound receipts remain historical. Evaluating the supplied objects and installing
interrupts remain separate caller boundaries; generic AML integration stays open.

[Implicit String-to-Integer conversion](wiki/history/hardware/acpi/interpreter/values/implicit-integer.PORT.md)
adds the primary hexadecimal prefix rule with 8/16-digit stopping, distinct from
the explicit decimal/hex parser. The 630 checked pairs and three const pairs
cover all first bytes, widths and malformed extents. This is a pure helper;
implicit operand/target dispatch and the ACPI-005 aggregate remain pending.

[Primary Integer/Buffer-to-String conversion](wiki/history/hardware/acpi/interpreter/values/implicit-strings.PORT.md)
adds fixed-width hexadecimal Integer text and spaced byte pairs. Its 334 checked
pairs and three const pairs verify complete initialized output and bounded
capacity. Direct conversion selection is supplied by the adapter below; runtime
operand and target dispatch stay pending.

[Canonical object conversion preflight](wiki/history/hardware/acpi/aml/operators/object-conversions.PORT.md)
adds direct ObjectStore conversion with semantic results, complete byte validation
and named String policies. All 207 checked pairs and three const pairs pass,
with 100 public Object calls and 66 explicit Interpreter observations. Generic
reference/context/target integration remains pending. The opt-in
[pinned Integer rule](wiki/history/hardware/acpi/aml/operators/object-conversions.PORT.md#pinned-integer-conversion)
also converts wide BufferFields after checking the complete field.

[Detached normal Field read assembly](wiki/history/hardware/acpi/field_values/PORT.md)
constructs complete Integer/Buffer data from exactly counted numeric words after
recomputing geometry. All 301 checked pairs, three const pairs and 259 public Rust
read observations pass, including the explicit pinned Buffer allocation correction.
Lock/provider authority, Bank/Index and evaluator integration remain pending.

[Primary implicit conversion dispatch](wiki/history/hardware/acpi/aml/operators/implicit-conversions.PORT.md)
selects all nine direct Integer/String/Buffer conversions with 239 checked pairs
and three constant pairs. Complete source validation and semantic destination
cases are preserved. Existing-target extents, reference/Field resolution, object
installation and Store execution remain pending; ACPI-005 stays open.

[Detached BufferField reads](wiki/history/hardware/acpi/aml/storage/buffer-field-values.PORT.md)
complete bounded read_buffer_field data translation with 281 checked pairs,
three constant pairs and 136 actual public Object observations. Full field bounds,
zero output tails and the primary 32/64-bit shape rule are enforced. One source
anchor closes; reference/context dispatch and wider-field conversion stay open.

[Detached normal Field write assembly](wiki/history/hardware/acpi/field_writes/PORT.md)
produces complete single-pass write records from an already-converted field-sized
bit vector. The 454 checked pairs, three constant pairs and 126 actual public Rust
probes pass, including early/late missing Preserve values and full zero tails.
Source conversion and repeated Buffer writes, provider/lock authority, Bank/Index
and Store execution remain pending; no aggregate source anchor closes.

[Selected normal Field write chunks](wiki/history/hardware/acpi/field_writes/chunks.PORT.md)
add one native-word recipe with complete geometry admission and the same shared
extraction/merge as bulk assembly. All 175 new chunk pairs and 454 retained bulk
pairs pass, with exact source/binary verification and 126 public Rust replays.
Provider ordering, acknowledgment and
partial-effect handling remain future interpreter work; ACPI-005 stays open.

[Direct object comparisons](wiki/history/hardware/acpi/aml/operators/object-comparison.PORT.md)
add primary right-hand conversion selected by the left object's type, with 278
checked pairs and three constant pairs. Complete validation precedes unsigned
Integer or lexical byte ordering. Native controls also check the pinned
same-type comparison with length-first Buffer ordering and full-width Integers.

[Field source sequencing](wiki/history/hardware/acpi/field_sources/PORT.md) prepares one normalized Integer payload,
ordered Buffer pieces, or individual String characters for a normal Field.
All 315 checked pairs, three constant pairs and 38 public Rust observations pass;
the observations retain the pin's single-pass and String-rejection differences.

Empty-source and terminator choices are documented primary-profile interpretations.
Repeated execution, provider/lock access and Store integration remain pending;
aggregate source counts are unchanged.

[Inline Integer Field payloads](wiki/history/hardware/acpi/field_sources/inline.PORT.md)
reuse the same conversion path without a temporary object slot. All 168 scalar
pairs and 315 original object-source pairs pass with exact source and binary
verification. Field-write retirement and providers remain pending.

[Single-payload Field write sequencing](wiki/history/hardware/acpi/field_writes/transfer.PORT.md)
retains one admitted payload and orders each Preserve read immediately before
its native write. All 102 continuation pairs and eight unchanged assembly
regressions pass with exact source/binary checks. Rejected responses preserve
the entire continuation; terminal failures retain acknowledged effect counts.
AML retirement and actual providers remain pending; ACPI-005 stays open.

[Direct basic-data Concatenate](wiki/history/hardware/acpi/aml/operators/object-concat.PORT.md) composes all Integer/String/Buffer
pairings with primary right-hand conversion, little-endian integer encoding and
complete admission before combined capacity checks. All 314 checked pairs and
three constant pairs pass. Other-object descriptions, reference/field policies,
object installation and opcode retirement remain pending; aggregate counts are
unchanged.

[Atomic BufferField byte writes](wiki/history/hardware/acpi/aml/storage/buffer-field-writes.PORT.md) stage already-converted payloads,
validate the full field and backing, and publish only after String encoding checks.
All 189 whole-store behavior/control pairs, three representative constant pairs
and 89 actual public Object method observations pass. One bounded source anchor
closes; source conversion, target handling and Store execution remain pending.

[Direct Buffer/String Mid](wiki/history/hardware/acpi/aml/operators/object-mid.PORT.md) validates complete canonical backing,
preserves the source type and slices without overflowing index + requested length.
All 315 checked pairs and three constant pairs pass, including malformed tails
before empty selection and full zero output tails. Parameter evaluation,
reference policy, target writes and opcode retirement remain pending; aggregate
source counts are unchanged.

[Mid opcode execution](wiki/history/hardware/acpi/interpreter/execution/mid.PORT.md) adds scalar/byte operand conversion, independent owned
expression results and staged target publication. All 116 new and 199 retained
regression pairs pass with exact source/binary verification. The 64 public Rust observations
retain 33 value/state agreements and explicit pin differences. This remains
a partial ACPI-005 component.

[Direct Buffer ToString](wiki/history/hardware/acpi/aml/operators/object-to-string.PORT.md) admits complete backing before selecting the
ASCII prefix ending at NUL or the requested maximum. All 195 checked pairs and
three constant pairs pass. The 44 public Rust observations retain 33 agreements
and 11 documented NUL/UTF-8 differences. Reference evaluation, target writes and
opcode execution remain pending; aggregate source counts are unchanged.

[Explicit numeric String composition](wiki/history/hardware/acpi/aml/operators/object-numeric-strings.PORT.md) handles direct Integer, String
and Buffer sources for decimal/hexadecimal formatting. All 255 checked pairs,
three constant pairs and 102 actual public opcode observations pass; the public
record retains 100 String results and two pinned literal-construction panics.
Explicit formatting and width/capacity differences are documented. Operand
resolution, target writes and opcode retirement remain pending; counts are unchanged.

[Direct String-name lookup](wiki/history/hardware/acpi/aml/namespace/string-lookup.PORT.md) joins canonical String admission, textual
ASL name parsing and scoped namespace search, returning an object ID and path.
All 97 checked pairs and three constant pairs pass, including scope validation,
error precedence and all initialized path segments. Target evaluation, reference
policy and full DerefOf execution remain pending; aggregate counts are unchanged.

[Positive-extent Buffer preparation](wiki/history/hardware/acpi/aml/storage/buffer-target-values.PORT.md) prepares Integer/nonempty String bytes for a caller-supplied
Buffer extent, preserving that extent through truncation and zero padding. All
204 checked pairs, three constant pairs and 54 public replacement observations
pass; the public record distinguishes seven agreements, 25 differences and 22
excluded-policy observations. Zero extent, empty String and Buffer sources remain
outside this profile. Target provenance, mutation and Store execution are pending;
aggregate source counts are unchanged.

[Direct logical results](wiki/history/hardware/acpi/aml/operators/object-logic.PORT.md) compose primary Integer truth conversion and
left-directed relational comparison over canonical basic values. All 346 checked
pairs and three constant pairs pass, including exact 32/64-bit Boolean results,
full right admission and malformed-tail errors. Operand/reference evaluation and
context retirement remain pending; aggregate source counts are unchanged.

[Direct object descriptions](wiki/history/hardware/acpi/aml/objects/object-descriptions.PORT.md)
supply twelve nonbasic Concatenate labels without evaluating object payloads.
Native checks cover all fourteen type labels, including the two available
only as metadata, plus the pinned string resolver and FieldUnit operands.

[Direct arithmetic results](wiki/history/hardware/acpi/aml/operators/object-maths.PORT.md) admit canonical Integer/String/Buffer
operands before width-normalized mathematics. All 506 checked pairs and three
constant pairs pass, including separate quotient/remainder results and semantic
conversion, divide-by-zero and BCD failures. Target writes, operand/reference
evaluation and opcode retirement remain pending; aggregate counts are unchanged.

[Package Index construction](wiki/history/hardware/acpi/aml/storage/package-index.PORT.md) validates the advertised member chain and
allocates one fresh RefOf wrapper preserving the selected element's identity.
All 65 complete-store checked pairs, three bounded constant pairs and 19 public
Index observations pass. Source evaluation, target Store and opcode retirement
remain pending; aggregate counts are unchanged.

[Direct BufferField source writes](wiki/history/hardware/acpi/aml/storage/buffer-field-store.PORT.md) compose Integer/Buffer/String
admission with atomic backing updates. All 226 complete-store checked pairs,
three representative constant pairs and 116 public Store observations pass.
The public record retains ten width differences and 24 String-source panics;
shared source/backing identity is checked safely in Omega. Target/reference
policy and opcode retirement remain pending; aggregate counts are unchanged.

[Expanded canonical byte Index validation](wiki/history/hardware/acpi/aml/storage/byte-index.PORT.md) checks the existing byte_storage constructor without adding a second implementation.
All 117 complete-store checked pairs, three bounded constant pairs and 44 actual
public Index observations pass, covering two-slot allocation, failure preservation,
transparent references and fresh field/reference identities. Source evaluation,
target Store and opcode retirement remain pending; source counts are unchanged.

[Description-aware Concatenate](wiki/history/hardware/acpi/aml/operators/object-concat-described.PORT.md) composes the eleven represented nonbasic labels with canonical basic-data conversion.
The historical corpus covered 472 checked pairs, three constant pairs and 52 pinned opcode observations.
Integer followed by a described object now concatenates two width-sized Integers.
The second is zero under the standard implicit hexadecimal conversion.
Aggregate source counts are unchanged.

[Pinned object replacement](wiki/history/hardware/acpi/aml/storage/named-value-store.PORT.md#pinned-object-replacement)
checks all nine primitive type pairs and preserves the destination on failure.

[Atomic named-value Store](wiki/history/hardware/acpi/aml/storage/named-value-store.PORT.md) admits existing direct Integer/String/Buffer destinations, prepares canonical conversion,
and publishes only after success. All 305 whole-store checked pairs, three constant
pairs and 297 actual public Store observations pass. Destination identity and links
are retained; full-value byte storage is reset or replaced atomically. The bounded
Buffer exclusions remain partial; subsequent executor integration is described
below. These component receipts retain their original scope and source counts.

[Generic method execution](wiki/history/hardware/acpi/interpreter/execution/generic.PORT.md) transports preloaded Integer/String/Buffer/Package/reference data through methods,
Return, Store and CopyObject using stable ObjectStore IDs and private bindings.
At checkpoint `c4a8b03`, canonical replay passed 55 generic, 79 unchanged integer and 22 unchanged pipeline
pairs, plus 103 boundary pairs and one constant-evaluator pair.
[CopyObject now detaches nested Package data](wiki/history/hardware/acpi/interpreter/execution/generic.PORT.md#package-copies)
before publishing the target. The native suite matches ACPIExec for writes to
named, Local and reference-argument copies at both AML widths.
[Package Store](wiki/history/hardware/acpi/interpreter/execution/generic.PORT.md#store-into-a-package)
also detaches observable members, including indexed destinations. A new
Local can take ownership of a private literal or immediate method result
within the existing 64 slots. The named Store expression result follows
the documented destination rule and differs from ACPIExec. ACPI-005 remains
in progress.

[Scalar named Store](wiki/history/hardware/acpi/aml/storage/named-value-store-scalar.PORT.md) adds current-store destination admission and an inline Integer entry without
a temporary object allocation. All 504 checked pairs and six constant pairs pass,
including the unchanged 305 object-source cases and complete-store failure
preservation. Existing target types and positive Buffer extents are retained.
Generic named-target routing is implemented in the subsequent
[executor integration](wiki/history/hardware/acpi/interpreter/execution/named-store.PORT.md);
the scalar receipts retain their original scope and source counts are unchanged.

[Named Store executor integration](wiki/history/hardware/acpi/interpreter/execution/named-store.PORT.md) composes the canonical conversion kernels into Store and arithmetic named targets,
preserving destination types and atomic failure behavior. Named Store expressions
now contribute converted stored data, following ACPI 6.6 §19.6.132. All 255
checked behavior/control pairs pass: 44 bytecode, 30 complete-state bridge, 25
target-dispatch, 55 generic, 79 integer and 22 pipeline pairs. CopyObject and
Local/Arg bindings retain their existing contracts. Broader bytecodes, field
evaluation and resource accounting remain pending; ACPI-005 and aggregate source
anchors stay open.

[Equal-extent named Buffer Store](wiki/history/hardware/acpi/aml/storage/named-buffer-store.PORT.md) admits Buffer sources when both logical extents match, including zero, self-store
and source padding. All 97 new and 504 retained complete-state behavior/control
pairs pass in the recorded isolated worktree, with 12 public Rust observations.
Those exact production and fixture hashes match the integrated source at
`ea4557d`; this is retained worktree evidence, not a canonical-path rerun.
Unequal Buffer extents need a narrow compatibility choice between resize and
fixed-extent behavior; this does not block other ACPI-005 implementation work.
Aggregate source anchors remain pending.


[Zero-length Buffer conversion](wiki/history/hardware/acpi/aml/storage/zero-buffer-store.PORT.md)
extends direct named Store and preparation to existing empty Buffers with fully
admitted Integer/String sources. Focused isolated evidence covers 86 checked
behavior/control pairs and six actual pinned public observations; earlier receipts
remain historical. Empty String into a positive Buffer still needs the narrow
precedence decision between the conversion table's empty-result special case and
existing-target padding rule. Unequal Buffer-copy geometry remains its separate
compatibility decision; ACPI-005 and aggregate source counts stay open.

[Returned object graph quotas](wiki/history/hardware/acpi/aml/objects/result-graph.PORT.md) apply one shared object/byte budget at the public Program boundary. Nested byte
backing and Package member chains are validated without evaluating references,
resolving names or copying the graph. The 49 pure-kernel, 27 Program and three supplemental behavior/control pairs
pass in the recorded isolated worktree. Rejected results expose no
value while preserving prior execution effects and diagnostics. The completed
[ACPI-006 resource audit](wiki/history/hardware/acpi/pipeline/resource-limits.PORT.md) records the precise bounded Program profile
and low-level API boundary. No upstream source anchor is promoted by this
original composition.

[ObjectType execution](wiki/history/hardware/acpi/interpreter/execution/object-type.PORT.md)
inspects names, Local/Arg bindings and Debug through the canonical metadata helper,
including pure Scope lookup and method noninvocation. Its isolated checkpoint `5bbaf37`
passed 53 bytecode and 12 complete-state decoder pairs, with 37 public Rust
observations. [Explicit ToInteger
execution](wiki/history/hardware/acpi/interpreter/execution/to-integer.PORT.md) converts
through the canonical kernel and replaces the destination type while preserving target
binding rules. Its source-bound checkpoints passed 43 bytecode and 25 complete-state
retirement pairs. General reference constructors, field evaluation and the wider
interpreter remain open; these milestones do not complete ACPI-005.

The bounded interpreter now executes Concatenate (0x73) on immediate and
object operands. It commits the target after conversion and the 256-byte
size check. [ACPICA comparisons and rollback fixture](wiki/tools/checks/acpi/method.md#concatenate).

DerefOf (0x83) now reads bounded string names in the running method's scope
and follows explicit references, including byte-index fields. The native
method suite checks root and nearest bindings, single lookup of a named
string, and rejected operands. [ACPICA comparisons](wiki/tools/checks/acpi/method.md#derefof)

Index (0x88) constructs a reference to a package element or byte field and
stores it in its optional destination. ACPICA and the native suite observed
the same member values, updates through the original backing object,
and rejection of a named Integer destination. [Method comparisons](wiki/tools/checks/acpi/method.md#index)

Store accepts an Index destination for package members and individual String or
Buffer bytes. The method suite compares package type replacement, byte conversions,
expression results, optional destinations and bounds against ACPICA.
[Indexed Store methods](wiki/tools/checks/acpi/method.md#indexed-store-destinations)

The interpreter reads named fixed-width BufferFields in Return and arithmetic
expressions. The public method suite checks aliases, nested declarations and
changes to the backing Buffer. [Named field operands](wiki/tools/checks/acpi/method.md#named-buffer-field-operands)
Named Store destinations now write through the backing Buffer, including
through an alias. Ten method results cover Integer, Buffer and String inputs,
bit preservation, the original expression result and a rejected Package.
[Named field stores](wiki/tools/checks/acpi/method.md#named-buffer-field-store-destinations)
The runtime also constructs inline literal Package graphs with stable member
identities, nested data, omitted elements and constant VarPackage counts.
[Runtime package checks](wiki/tools/checks/acpi/method.md#inline-package-operands)
Relational method opcodes now apply the first operand's comparison type to
the second operand, using the canonical Integer, Buffer and String conversions.
[Comparison methods](wiki/tools/checks/acpi/method.md#relational-operands)
Match now searches bounded packages from a supplied index with independent
per-predicate conversions and all six AML comparison codes.
[Package Match](wiki/tools/checks/acpi/method.md#package-match)
Declared packages capture the initial values of named BufferFields during
Program preparation, including fields referenced inside nested packages.
[Native width and capacity checks](tools/checks/acpi/method/fields/buffers/static_field_members.omg)

RefOf (0x71) now retains named, Local and Arg locations across subsequent
stores. The native run and ACPICA agree on aliasing and on writes to an
argument passed by reference. [Method comparisons](wiki/tools/checks/acpi/method.md#refof)

CondRefOf (0x5B12) tests named and frame locations. A missing name leaves
the destination intact. A successful lookup can retain a reference that follows
subsequent writes to the original object. [ACPICA and native controls](wiki/tools/checks/acpi/method.md#condrefof)

SizeOf now evaluates reference expressions, including the unchanged pinned
upstream package_sizeof regression. [SizeOf methods](wiki/tools/checks/acpi/method.md#sizeof-reference-expressions)

ObjectType now accepts RefOf, DerefOf and Index as operands. The native
interpreter agrees with ACPICA on byte-field and package-element types,
destination publication and an out-of-bounds index.
[Reference-expression fixture](wiki/tools/checks/acpi/method.md#objecttype-of-reference-expressions)

The [canonical interaction suite](https://github.com/CathedralOS/Cathedral/blob/f44fa2571184605842b40e997c5cc015eda2bc39/tools/ports/acpi/interpreter/component-integration/README.md) passed 14 additional behavior/control pairs at both Integer widths with
normal Field installation, ObjectType and ToInteger combined. It covers type
replacement, Field metadata without region access, Field-target rejection,
Owned Local sources and seeded RefOf/Index argument redirection. Component
receipts retain their original source identities.

An initialized Program can install a checked SSDT from an AML Buffer. The loader retains only the declared TermList. [Limits and fixture](wiki/history/hardware/acpi/pipeline/PORT.md#loading-a-definition-block-from-an-aml-buffer)

A running AML method can load a Buffer-backed SSDT and call its methods in the same invocation. The source, namespace and result target commit together under the caller's remaining budget. Both widths cover nested private names, computed destinations, duplicate loads and rollback. [Fixture and limits](wiki/history/hardware/acpi/pipeline/PORT.md#loading-a-definition-block-from-an-aml-buffer)

The Field planner now uses the pinned alignment helper across its 64-bit domain. The native canary also checks the resulting first chunk at all four native access widths. [Source and verification](wiki/history/hardware/acpi/field_access/PORT.md#alignment-verification)

Normal PCI_Config fields expose their complete, bounded native configuration byte interval and address through the detached Program query. [Pinned field and end-of-function cases](wiki/history/hardware/acpi/pipeline/PORT.md#pci-configuration-field-locations)

The ACPI-005 native method suite exercises all 13 original region and field
methods with scripted replies at both AML Integer widths. Eleven reproduce
the pinned Rust accesses. For two IndexField methods Cathedral follows ACPICA
on data width and selector repetition. Ordinary execution still stops at the
unresolved region boundary without a provider.
[Normal fields](tools/checks/acpi/method/fields/transfers/normal_method_fields.omg) ·
[Banked and indexed fields](tools/checks/acpi/method/fields/buffers/indirect_field_traces.omg) ·
[PCI configuration](tools/checks/acpi/method/fields/controllers/pci_method_words.omg)

ACPI-005 now resumes [arithmetic Field accesses](wiki/history/hardware/acpi/interpreter/execution/PORT.md#resuming-arithmetic-field-accesses)
through the final write, including a Divide with two Field targets.
Copied SDTs can supply the read for Increment and Decrement. The write
still needs a provider.

ACPI-005 checks [conversion and byte result destinations](wiki/history/hardware/acpi/interpreter/execution/PORT.md#conversion-and-byte-result-destinations)
against BufferField readbacks and scripted region writes at both AML widths.
The result object is allocated only after the final acknowledgement.

ACPI-004 and ACPI-005 support [initializers reading a copied SDT](wiki/history/hardware/acpi/pipeline/PORT.md#initializers-reading-a-copied-sdt).
The opt-in walk shares one budget across all methods. The normal entry still
reports its first unresolved region request.

ACPI-004 checks [object ownership](wiki/history/hardware/acpi/aml/PORT.md#object-ownership)
at the allocation boundary. Aliases within a Program see the same changes.
Copied Programs keep independent byte storage. The source map now accounts
for all entries in the pinned AML object module.

ACPI-005 now shares [operand roles and RefOf destination rules](wiki/history/hardware/acpi/interpreter/execution/PORT.md#operand-roles-and-refof-destinations)
between decoding and execution. Both Divide destinations can be explicit
references. RefOf in a value position still returns a reference.

ACPI-005 now exercises the [Global Lock](wiki/history/hardware/acpi/PORT.md#global-lock-test-origin)
with and without a simulated FACS. The two ownership modes remain distinct
until final release. The provider still controls the mutex and any hardware access.

A method can now load an explicitly supplied OEM definition block by signature, OEM ID and table ID. [Catalog, namespace root and parameter handling](wiki/history/hardware/acpi/pipeline/PORT.md#loading-an-oem-definition-block-by-name)

DataTableRegion binds checked SDT identities to their supplied physical ranges during module and method execution. [Memory-map requirements and reference comparisons](wiki/history/hardware/acpi/aml/namespace/operation-regions.PORT.md#supplying-an-sdt-location)

For normal SystemMemory, SystemIO and EmbeddedControl Stores, the caller can
now plan each source pass and complete its native requests against explicit
responses. A partial Preserve write requests the previous word first.
[Normal Field write verification](wiki/history/hardware/acpi/field_writes/PORT.md#beginning-a-store-from-an-evaluated-field)

A caller can decode a pending normal Field read from the supplied, checksummed
SDT even when the OperationRegion begins before the table. Aligned, partial
and multiword reads matched ACPICA at both Integer widths. Every aligned
native access must fit in the copy. [Snapshot reads](wiki/history/hardware/acpi/aml/namespace/operation-regions.PORT.md#reading-a-field-from-a-copied-table)

## Phase 5 — only after the corpus above is healthy

- [x] Port selected pure pieces and tests from APIC, xHCI, USB, PS/2, VGA, and
  comparable rust-osdev projects, one independently reviewable package at a
  time.
  - [x] [PS/2 mouse packets](wiki/history/hardware/drivers/ps2-mouse/PORT.md)
    preserve the last complete sample, signs and per-axis overflow.
    All nine upstream cases and the native byte sweeps passed.
  - [x] [VGA text colors](wiki/history/hardware/drivers/vga/PORT.md)
    encode all 256 attributes and preserve the complete default palette.
    Both native builds and all three upstream tests passed.
  - [x] [xHCI transfers and completions](wiki/history/hardware/drivers/xhci/PORT.md)
    encode Normal and Isoch TRBs and decode Command Completion events.
    The three upstream cases and exhaustive type checks passed.
  - [x] [USB setup and receive data](wiki/history/hardware/uefi/usb.PORT.md)
    use the dual-licensed uefi-rs pin. Both upstream cases and native
    control, bulk, interrupt and language-table checks passed.
  - [x] [APIC model](wiki/history/hardware/acpi/tables/topology.PORT.md#apic-model)
    uses the licensed ACPI pin to summarize copied MADT records and
    match an observed boot CPU. Both native builds passed.
- [x] Port higher-level `uefi` conveniences only where they survive Omega's
  ownership and authority model.  Do not preserve Rust ergonomics as an API
  requirement.
  - [x] [Latin-1 and UCS-2 characters and terminated input](wiki/history/hardware/uefi/text.PORT.md)
    use checked values and caller-owned storage. Native checks cover the
    complete 16-bit range and packed strings at odd byte offsets.
  - [x] [Device paths](wiki/history/hardware/uefi/device_paths.PORT.md)
    support checked node and instance walks, exact or prefix framing and
    file path extraction into caller-owned text storage.
  - [x] [Memory map inspection](wiki/history/hardware/uefi/memory_maps.PORT.md)
    decodes strided snapshots and returns the physical-address order
    while preserving the original descriptors and their extensions.
  - [x] [Partition information](wiki/history/hardware/uefi/partitions.PORT.md)
    decodes copied MBR and GPT records, checks inclusive block counts
    and retains the complete attributes word.
  - [x] [File paths](wiki/history/hardware/uefi/file_paths.PORT.md)
    validate exact strings, compare component ranges and join into
    caller storage. The full pinned Rust library passed 135 tests.
    The selected Omega helpers here and in USB use initialized data.
    Live protocol dispatch and firmware-owned allocations remain separate.
- [ ] Build an Omega-authored UEFI implementation against the same raw contracts
  and producer fixtures used by the Cathedral consumer.
  Start from [QEMU q35 reset](wiki/spec/boot/uefi_entry_handoff.md#qemu-q35-reset-authority).
  The checked reset target, firmware `build.omg` bindings and platform
  providers for initial memory and device authority remain to be implemented.
  - [x] [CalculateCrc32 and table checksums](wiki/history/hardware/uefi/table_images.PORT.md#checksum-implementation)
    use the raw polynomial. The hosted producer seals the complete table,
    and the consumer checks its body before accepting a mock operation.
  - [x] [Publish x64 headers and detach boot services](wiki/history/hardware/uefi/table_images.PORT.md#publishing-x64-tables)
    on caller-initialized tables. The boot target's byte validator checks
    all three images and the post-exit System Table.
  - [x] [GetMemoryMap and ExitBootServices state](wiki/history/hardware/uefi/table_images.PORT.md#map-generation-and-exit)
    supports buffer negotiation, stale keys, retry and one successful
    transition on a caller-provided map.
  - [x] [Protocol discovery and exit retry](wiki/history/hardware/uefi/table_images.PORT.md#protocol-discovery-and-exit-retry)
    produce the x64 Loaded Image record and match ESP and graphics
    handles only before the first exit attempt. Firmware entry, live
    memory management and service binding remain open.
  - [x] [Publish linked service tables](wiki/history/hardware/uefi/table_images.PORT.md#publishing-linked-service-tables)
    at one revision. Hosted map, exit and discovery operations check
    the same table set, including its links and required slots.
- [ ] Run the same Cathedral EFI image and conformance suite against OVMF and
  the Omega-authored UEFI implementation.
  Use the independent q35 boot for the authored run. Report hosted service
  tests and boots through a separate initializer independently.
  - [x] [Paired smoke check](wiki/tools/hosted/boot.md#comparing-firmware-runs)
    compares the complete staged EFI files and checks both logs. Two OVMF
    control boots passed. The second firmware is still required.
- [ ] Integrate PCI discovery, ACPI topology, VirtIO, and real device access only
  through separately reviewed Cathedral grants and lifecycle policy.
  - [x] The [q35 EDU topology check](wiki/history/hardware/acpi/tables/topology.PORT.md#apic-model)
    shares the copied MADT model's extension rules.
  - [x] The [isolated network lab](wiki/tools/network/lab.md#queue-compatibility)
    uses the PCI BAR decoder under the existing fixed-slot policy. Both
    queue sizes are checked against VirtIO split layouts and exercised
    through the existing device grant and reset path.
  The [ACPI adapter contract](wiki/history/hardware/acpi/ADAPTER.md)
  separates these fixtures from general device issuance. Live grants,
  mapping custody, DMA confinement and interrupt retirement remain open.

## Explicit non-targets

- Do not port `bootloader` wholesale.  Cathedral is UEFI-first, and that crate's
  Rust-kernel boot contract is not Cathedral's contract.  Extract individual
  tests or algorithms only when a named Cathedral task needs them.
- Do not port `volatile`, allocators, spin locks, or memory barriers as ambient
  primitives.  They are replaced by Omega layout/access plans, owned extents,
  concurrency semantics, and checked instruction boundaries.
- Do not claim that source transcription proves ABI correctness, that unit tests
  prove hardware behavior, or that either one completes Cathedral integration.
- Do not modify Omega merely to make a port compile as part of this queue.
  Record a minimal, general Omega blocker for the language team instead.

## Suggested first handoff

Give one agent **PORT-000 through PORT-004**, then assign **UEFI-000 through
UEFI-002** in small commits.  That establishes the rules and produces the most
valuable shared contract before parallelizing the remaining independent UEFI
protocol groups.
