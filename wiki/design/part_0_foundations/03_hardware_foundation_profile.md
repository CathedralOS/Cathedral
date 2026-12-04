# Chapter 03: Hardware Foundation Profile

> Cathedral is the first full customer of Omega's generic OS-memory and
> hardware primitives. This chapter states Cathedral policy. It does not add a
> Cathedral-shaped language feature for every device or table.

An address is plain data, not authority. Code reaches hardware and arbitrary memory only through checked operations over capabilities, compiler-checked instruction or plan contracts, or admitted providers with receipts. Omega's OS Memory And Hardware Foundation brief defines the language primitives; this chapter sets Cathedral's policy over them.

## Cathedral's strict starting profile

Cathedral picks conservative defaults even where Omega is more permissive:

- arbitrary hardware timer preemption for fairness;
- fixed, nonmoving WCSU-sized stacks kept across suspension;
- explicit semantic safe points for cancellation, migration, and replacement;
- declared CPU/thread affinity when a resource requires it;
- standard binary32/binary64 semantics under one canonical masked floating-point control state;
- parsed checked assembly only, with no raw-byte escape;
- installation of immutable admitted executable artifacts (no raw byte-to-code or JIT surface), separate from live replacement;
- correct-by-construction page-table updates, with validation used only for imported tables;
- plan-derived field access instead of arbitrary-offset volatile accesses;
- IOMMU-backed DMA isolation; and
- hardware mapping revocation or private copying at untrusted IPC edges.

Cathedral's scheduler satisfies live CPU/thread carry requirements or rejects the start. That is demand-driven admission, not a runtime supply table, and stays Cathedral policy rather than Omega language semantics.

## Memory authority

Cathedral separates three things:

1. `address` is an inert number.
2. `Extent` is authority over one concrete address range, with its address space, rights, provenance, and lifetime.
3. An allocation-strategy package partitions qualified backing extents into package-defined owned storage. No allocator strategy is an Omega primitive.

### Firmware memory-map admission

Boot firmware supplies the first physical extents through Cathedral's platform receipt. The UEFI path calls Boot Services only after verifying that both the EFI System Table and Boot Services table carry valid signatures, agree on a UEFI revision of at least 2.0 (for x86-64), cover every field Cathedral reads, and have a zero reserved header field. Any failure halts before calling Boot Services. Whole-table CRC checks remain open.

The memory map and `MapKey` form one transaction. If `ExitBootServices` rejects a stale key, Cathedral drops all prior descriptor candidates and retries once; a second stale key halts instead of looping. Only a clean exit yields the first root grant.

The map buffer reserves 64 KiB of zero-initialized image storage, starts with a 16 KiB window, and grows once on exact `EFI_BUFFER_TOO_SMALL`. This is a fixed storage cap, not allocator or extent authority; anything larger fails closed.

The descriptor buffer is 8-byte aligned. Before reading descriptors, Cathedral checks that the stride is an 8-byte multiple, the map size is an exact multiple of that stride, and the descriptor revision equals UEFI version 1. Unknown layouts, misaligned strides, and trailing partial descriptors fail closed.

Before leaving boot services, Cathedral requires the chosen conventional RAM span to be nonempty, page-aligned, exactly convertible to bytes, representable through its one-past end, and free of `EFI_MEMORY_RUNTIME`, `EFI_MEMORY_HOT_PLUGGABLE`, and `EFI_MEMORY_SP`. A second pass checks every descriptor in that same map/key transaction for aligned, representable physical and virtual geometry, valid memory types, valid revision-1 standard and ISA attribute masks, and strict physical disjointness from the chosen span. Only after that full-map check succeeds does `ExitBootServices` feed the provider call. These checks filter malformed firmware input; they establish no space, rights, provenance, backing, or ownership facts on their own.

Address-space providers map authorized physical extents into virtual extents. Allocators draw from qualified RAM extents. Device mappings keep device provenance and never turn into RAM just because their virtual address is numeric.

### Extent content algebra

One linear `Extent` holds a runtime base and `u64` length, while domain facts record its address space, rights, provenance, and mapping era. Reconstructing the numeric fields never reproduces those facts.

Content conservation tracks the actual interval linearly rather than just adding lengths. Qualifying a `Granted` extent proves that `base + length` fits the target address space in proof-level natural arithmetic, projecting the claim onto a half-open natural interval whose end may equal the space limit even when that one-past value is not a valid `address`. Splitting requires proving:

```text
content(parent) = content(left) • content(right)
```

where partial composition `•` is defined only for compatible disjoint pieces, so overlapping halves fail even when their lengths sum cleanly. Access obligations and admitted root receipts use this same algebra. Rights are separate: dropping write permission narrows authority without duplicating or retiring bytes.

Merging requires contiguous, compatible descendants of the same grant; adjacent numbers alone do not merge. Subrange access normally borrows and keeps parent polarity. Because independent virtual and physical conservation cannot enforce virtual-to-physical correspondence, owned virtual/physical splitting waits until Omega adds a joint mapping algebra; until then, Cathedral's mapping path uses loans.

Mapping to a fixed address consumes authority over the target virtual range (`address` alone is only a hint), using an owned or borrowed physical source. Unmapping returns reusable ranges only after required shootdowns and quiescence finish. Normal memory accesses pay no generation-table check.

### Page-table entries

Page-table entries store address bits, but mapping operations also consume the frame and mapping authority behind them. Locally built tables prove `Installable` step by step; imported tables are scanned and validated before installation.

The x86-64 entry schema pairs pure facts with a programmable layout policy whose `bool` and ranged integer fields cover all 64 bits, including the 40-bit page-frame number (physical bits 12..51). A checked provider derives that PFN from an aligned physical `address` while holding frame authority; the pure fact package itself confers no memory, mapping, installation, or TLB authority.

Cathedral's four-level bootstrap helpers also operate on plain numeric candidates before any authority is attached:

- **Walk indexes.** One helper splits a canonical 48-bit address into 39/30/21/12 walk indexes and a 12-bit offset; a second recomputes them to catch drift.
- **Walk descriptors and roles.** A walk validator replays the indexes, entry addresses, PFNs, and three inter-table links. A role validator builds on that to require present non-large PML4/PDPT/PD links and a present PT leaf, leaving bit 7 (PAT) and other permission/cache bits uninterpreted.
- **Endpoint intent.** An endpoint record pairs a requested virtual page base and physical frame base with a role-consistent walk, checking zero page offset and exact PT target match without choosing an identity or higher-half layout.
- **Page images.** A page-image validator checks a walk step against a 512-entry page candidate: the selected slot must be present and match field-for-field, and a decreasing-fuel loop verifies that all 511 other entries are all-zero, leaving permission, cache, software, and PAT bits uninterpreted.
- **Detached PTEs.** A detached validator rechecks that a candidate PTE still holds an aligned, in-bounds physical address matching its 40-bit PFN.

All five are pure numeric checks. None of them grants Extent, backing, hierarchy, placement, mapping, TLB, installation, CR3, or machine-control authority.

## Layout, MMIO, and shared pages

Hardware geometry uses Omega's programmable layouts: IDT/GDT gates, page entries, firmware tables, protocol headers, and device blocks are policies over plain `data`, with fragmented placements for split fields.

This layer applies only when imposing structure on an `Extent`. Normal owned RAM uses ordinary construction, references, fields, and value recasts. A Stable placed view on RAM is needed only when RAM still requires per-field access restrictions or placement provenance.

Layout and access stay separate: a layout describes bit geometry, while an access plan says what this backing permits. The same geometry can describe owned RAM, a shared page, or MMIO without pretending they share access rules.

Providers supply an offset-keyed `ResourceProfile` declaring which offsets allow Stable, External, or Atomic access, valid widths and alignments, whole-container read/write rights, atomic widths and operations, and whether reads are repeatable or destructive. That profile is a ceiling, not a selection. An `AccessPlan<Schema>` starts every field `Inaccessible` and opts each compiler-issued field into one permitted mode. A normalized placement combines them:

```text
Extent loan + LayoutPlan + AccessPlan + restricted ResourceProfile
    -> validated placement
    -> Placed<Binding, Shape>
```

The extent gates all authority: fabricating extent-shaped bytes, records, or plans never creates a placement. Field projection is pure and returns a sealed accessor; only accessor calls touch storage. Both view borrow polarity and the underlying extent loan apply: a write requires plan permission, an exclusive view borrow, and an exclusive source loan. Mutably reborrowing a view never upgrades a shared loan.

Observation modes narrow only downward. Stable RAM can be accessed through an External plan for byte-exact testing, but External backing can never become Stable. External guarantees one declared, non-elidable transfer in program order with other External accesses to that region; it does not prove a posted write reached the device, so fences and read-back flushes remain explicit device operations. Atomic accesses must match the profile's single granularity at every overlapping offset, ruling out mixed-size atomics.

Alignment checks happen twice: plan validation merges per-field power-of-two congruence constraints and rejects impossible layouts, then placement checks the runtime base unless the extent already guarantees enough alignment.

Derived operations stay minimal:

- Stable + writable allows normal compound updates under an exclusive borrow.
- External never synthesizes read-modify-write. A sub-field can be projected from a whole-container read, but writing fails unless the transfer writes the whole writable container.
- Atomic fields expose only their declared load, store, exchange, compare-exchange, and arithmetic ops at the profile's exact width.
- Destructive containers expose `DestructiveRead` (consuming an exclusive borrow), never plain `Readable`.

API visibility is separate: a FIFO pop may be public and destructive, whereas a read-to-clear status register is usually private behind a snapshot helper. Device packages wrap these primitives in semantic machines (`acknowledge_irq`, `ring_doorbell`, `take_status`), keeping W1C, FIFO, posted-write, and device protocol rules out of `AccessPlan`.

Recasting works on detached values, never live placed views. You can recast a whole-container snapshot into plain data using the same layout, but reshaping a live view is rejected because it could expose hidden bytes or launder External memory into Stable memory.

IPC shares extents and layouts without MMIO semantics. Trusted shared pages use atomic state and linear leases. Because an untrusted peer keeping a writable mapping breaks any software-only lease, Cathedral either revokes that mapping and finishes cross-core invalidation before zero-copy validation, or copies into private memory first.

## DMA

The trusted hardware broker owns IOMMU domains and lends authorized extents to devices. Each active transfer returns a linear token representing the invisible hardware borrower:

- device-read blocks CPU writes;
- device-write blocks all CPU access;
- completion runs required cache and fence ops, consumes the token, and returns the loan; and
- reset or revocation waits for IOMMU invalidation and confirmed quiescence before reusing memory.

Tokens can live across task suspension: scheduler carry checks and CPU access exclusion run independently on the same value. A child loan's profile is the parent's profile restricted to the subrange and can never add permissions the parent lacked.

Observation changes cleanly by ownership phase. While a device holds a buffer, the CPU has an External view or no view at all. Consuming the completion token ends that loan and lets code build a fresh Stable placement only if the returned profile permits ordinary RAM access — two phase-scoped placements, never one conflicting plan.

## Interrupts and the IDT

Cathedral builds interrupts as a vertical slice over generic primitives, not a language DSL:

1. x86 gate `data` plus a fragmented layout policy;
2. an interrupt requirement using `Calling<X86InterruptConvention>`, whose compiler-validated policy derives the pinned `CallPlan + StatePlan`, effect ceiling, stack/preemption class, and EOI protocol;
3. an ordinary `boundary machine` satisfying that requirement;
4. build/provider selection producing a sealed entry-stub identity;
5. boot-time materialization into the split IDT offset;
6. a generated checked writer producing a content-bound `MaterializedIdt`;
7. separate checked `lidt` installation under `IdtControl`, recording roots before hardware can reach them; and
8. a linear acknowledgement token consumed exactly once.

### Materialize first, install second

The IDT climbs a strict establishment ladder:

```text
exclusive unpublished mapped/pinned/writable placement
    + sealed resolver for this boot-admitted artifact's roots
    -- generated checked writer + final validation -->
MaterializedIdt + materialization receipt
    + CPU-scoped IdtControl
    -- prepare roots + visibility + checked lidt -->
InstalledIdt + installation receipt
```

The generated writer is ordinary checked Omega derived from the layout and materialization plan. It writes only the unpublished destination, resolves only admitted symbolic roots, and holds neither numeric-address APIs nor `IdtControl`. Because a failed or partial write leaves the buffer unpublished and never yields `MaterializedIdt`, direct writes are safe without a staging copy.

Open policy code never creates a back door: plans propose, validators prove, and capabilities authorize. A `Layout` policy proposes bit geometry while the compiler proves bounds, non-overlap, and complete tiling; Cathedral's IDT validator separately checks entries, selectors, gate types, privilege levels, IST slots, reserved bits, and the descriptor. A `Calling<C>` policy proposes `CallPlan + StatePlan` without emitting instructions; the target validator rejects bad signatures, illegal returns, unsaved state use, or unsupported transitions, and final machine code is footprint-checked.

The first writer runs before Cathedral has its own exception table. Its software-fault-free bootstrap certificate combines standard facts: mapped, pinned, writable destination and stack; sufficient WCSU; validated layout ops; admitted CPU features; fixed work; and no allocation, blocking, suspension, dynamic dispatch, or unsupported instructions. That rules out deterministic software faults; NMI, machine checks, and hardware failure remain platform assumptions.

Materialization and installation carry separate authority and receipts. Materialization binds the writer, plan, root set, destination, and final bytes. Installation binds CPU/table scope, prepared roots, visibility, and checked `lidt`. Root records commit before `lidt` exposes any vector to hardware, then finalize as installed — the ledger may over-report a prepared root, never miss a live one.

Installed vectors enter the external-root ledger because hardware invokes them without an Omega caller. That ledger drives effect/trust reports, WCSU and interrupt nesting, stack/IST selection, and hot-swap pins. Privileged handlers stay minimal: record the event, acknowledge it, and wake the driver actor.

Omega's generic external-root ledger tracks artifact and entry IDs, boundary plans, effects/trust, WCSU/nesting, work bounds, machine state, and liveness pins without exposing numeric addresses. Removal requires both unreachability and quiescence, and artifact reports come straight from the live ledger.

Cathedral — not the Omega compiler — owns `PreparedIdtWriter`, `MaterializedIdt`, `InstalledIdt`, grants, receipts, vector policy, and the IDTR lifecycle as ordinary package code over Omega's generic materializer, resolver, placement, external-root ledger, and checked instructions.

The compiler has no IDT-specific lifecycle logic, and Cathedral must not build one in Rust. If source code cannot express a step, report the missing general primitive instead of pushing IDT logic into the compiler.

Build and package policy adds an outer gate. Normal applications cannot transitively reach `IdtControl`, page-table installation, raw device control, or artifact installation. Cathedral's boot artifact may reach a small audited set, yet policy alone grants nothing: the boot provider must still mint the CPU-scoped capability, and installation still needs a sealed `MaterializedIdt`. Checked `asm` emits the same normalized reach, so dependencies cannot smuggle privileged instructions.

Omega's provider-neutral interrupt obligations live in `omega::language::core::interrupt`. A saved-mask guard and an interrupt acknowledgement are separate linear values with consuming `restore` and `complete` ops, retaining `machine_control` and device-boundary reach respectively. The installed-root ledger mints them only from an exact provider entry receipt, rejects replay, enforces LIFO mask restoration, pins retirement while active, and allows exit only after matching EOI. Cathedral's interrupt provider executes these transitions and wires completion to PIC or LAPIC. Forgotten restoration or EOI, double completion, and direct construction all fail type checking without any interrupt-specific checker rule.

### First x86 exception and interrupt profile

Cathedral installs its exception table before enabling the timer:

- every architectural exception vector gets at least a generated diagnostic/fatal handler;
- double fault, NMI, and machine check get separate per-CPU IST stacks; and
- page fault, general-protection fault, invalid opcode, and other ordinary exceptions run on the current kernel stack. Any fault raised inside a live hard external root is fatal in v1, and its bounded handler counts toward that root stack's WCSU.

All maskable external interrupt roots (starting with the timer) share one additional per-CPU IST stack class. Each handler uses an interrupt gate, keeps IF clear throughout, forbids `sti`, and exits only through the deriver-owned return, so maskable interrupts cannot nest on that stack. The installed-root ledger still tracks x86's real fault/preemption rules rather than assuming IF masks synchronous faults.

The source fact package pairs each dedicated stack class and hardware slot in one `X86IstStackClass { stack_class, ist_index }` record: double fault, NMI, and machine check take slots 1, 2, and 3, and shared maskable IRQs take slot 4. Root admission reads the analysis class and IDT/TSS materialization reads the hardware index from the same value. Core policy binds those records once to the architectural vectors for double fault, NMI, machine check, and the remapped legacy timer; later admission and gate materialization consume that mapping instead of re-pairing vectors by hand.

Generated per-vector stubs also normalize the hardware exception frame. The fact package classifies vectors 0–31 as error-code (8, 10–14, 17, 21), no-error-code, reserved, or CPU-profile-dependent (optional AMD slots 28–30 stay `CpuProfileRequired` until a CPU profile is chosen). Exception-floor policy copies these categories onto each gate candidate, and single-entry and 32-entry validators reject any drift.

Cathedral's initial gate-policy check is intentionally partial. Given a table slot and an `X86IdtGate` candidate, it checks vector, coupled IST, delivery class, fatal disposition, ring-0 present interrupt-gate flags, and zero reserved bits, returning plain `PolicyConsistent` data. The table validator scans all 32 slots with decreasing fuel and never returns a partial floor. Neither result carries destination, materialization, or publication authority; entry IDs and code selectors wait for Omega's admitted resolver and Cathedral's boot segment fact. That gap is ordinary integration work, not a new IDT lifecycle or language decision.

The first entry stub saves all general-purpose registers, and the handler plus every transitive callee must stay within a no-SIMD/x87 state ceiling. Narrower GPR saves come later as an optimization. A protocol-neutral linear EOI token lets legacy PIC, LAPIC, and x2APIC share the same handler requirement.

Each installed root reports three independent resource columns:

| column | policy or installed provision | realized artifact fact | evidence kept private |
| --- | --- | --- | --- |
| stack | selected stack class/provision; optional fixed policy ceiling | composed WCSU bytes/alignment | place/frame liveness and WCSU derivation |
| logical work | installed fuel provision; optional fixed policy ceiling | canonical-IR fixed-fuel ceiling | IR CFG/ranking/callee proof |
| machine state | evaluated `StatePlan` | final transitive footprint/clobbers | instruction-selection and allocation proof |

The ledger keeps policy ceilings, installed provisions, measured facts, and validation receipts, never private ranking or codegen internals. `StatePlan` is part of the public boundary identity; stack and fuel numbers belong to candidate admission unless Cathedral promises replacement without reprovisioning.

Canonical-IR fuel is not WCET. V1 proves a fixed logical-work bound under provider contracts, not a microsecond deadline, cache hit rate, or MMIO latency, and meter-free native execution depends on trusted provenance from certified IR to installed code. The timer root stays tiny: acknowledge, read time, set one preallocated per-CPU coalescing wake flag, and return. A separate suspendable timer-service task drains due registrations in batches, wakes waiters, and rearms the next one-shot deadline.

Omega's acceptance canaries already verify this structure: one timer root with four one-shot leaf summaries checks order-independent composition and rejects missing wake summaries or hidden recursion; a stack canary computes the shared IRQ domain as max root demand plus permitted fatal-fault paths while rejecting cycles, unknown stacks, overflow, or re-entry; and a source-level test pins a complete `InterruptReturn` plan through the boundary schema, timer-provider plan, and external-root bridge. Connecting that binding to a real PIC/LAPIC provider is the next step.

PIT plus remapped 8259 PIC is the first QEMU/PC provider; LAPIC one-shot timing is the production multicore provider under the same root contract. Cathedral's first-provider record bundles the vector/stack assignment and fixed 100 Hz PIT policy as a pure candidate, and a prepublication validator checks it against an `X86IdtGate` for route/rate, IST, attribute, or reserved-field drift — still granting no materialization or publication authority.

The timer-tick slice must reject assembly effect laundering, user-authored `iretq`, incomplete split placement, forgotten or double EOI, machine-code use of unsaved registers, and any dynamic, recursive, or unbounded leaf behind the fixed-work root.

## Tasks, preemption, and affinity

Omega task handles own lifecycle claims; providers own execution custody and physical activation storage. Cathedral's initial runtime carves bounded stacks and task slots from qualified backing extents — a package strategy, not the definition of a task.

Value liveness feeds separate checks for linear consumption, loans, suspension carry, CPU/thread affinity, address stability, and WCSU. Omega computes one fixed nonmoving `StackPlan` per local task; Cathedral reserves a matching `StackLease` at start and keeps it while parked.

Platform resources start strictly pinned. Provider contracts grant positive mobility where safe (`Carry::Portable` grants suspension, CPU, host-thread, and address mobility), and checked transforms inherit those rights from provenance.

The hardware timer preempts native code at any instruction while the checked context-switch plan restores CPU state exactly — giving fairness without compiler-inserted back-edge polls. Semantic safe points occur only at explicit `suspend` calls or scheduler polls; cancellation, migration, and replacement happen there, never at arbitrary preemption points. Interrupt masking and disabling scheduler switches are separate linear guards.

All checked Omega tasks share one floating-point control mode: round-to-nearest-even, gradual underflow, and the target's canonical exception masks (while sticky status flags vary normally). Because that mode never changes between tasks, Cathedral avoids switching rounding or FTZ/DAZ bits on context switch and float providers require the canonical state on entry.

## Foreign calls and callbacks

Calls inside one Omega artifact compose into one WCSU. Calls across an Omega component boundary use the callee's boundary plan and separate stack, while hosted native calls may stay on the host stack per the calling plan. Because opaque native ABIs cannot prove WCSU, their boundary declarations state calling/state plans, blocking, affinity, custody, and admitted stack ceilings, which the runtime context must satisfy. A same-stack foreign call adds its admitted stack ceiling to the caller's `StackPlan` (excluding any Omega callback frames).

Cathedral's transitional UEFI boot path uses same-stack calls on an over-provisioned boot stack with an attributed firmware admission. A hosted blocking executor is not needed for boot; where needed later, it is an ordinary package that keeps blocking calls off no-block scheduler workers. Guard pages catch worker stack overflow, but they cannot prove a foreign call returns, make it cancellable, or prevent head-of-line worker exhaustion.

Foreign callback protocols are boundary requirements carrying a `Calling<C>` policy. A named static Cathedral machine satisfies the requirement, the binding validates `CallPlan + StatePlan` and emits the private thunk, and durable registration returns a linear handle that must unregister before releasing any code or component lease.

Callback entry selects provider-stack continuation, provider-stack preflight against Omega WCSU plus margin, or an owned stack. Preflight checks that the predicted segment fits; a hard-limited owned stack also catches WCSU underestimation at its edge. Foreign frames stay on their own stack.

Platform adapters contain native re-entry locally: they classify which exposed calls can synchronously re-enter, require bounded handlers for synchronous queries, queue ordinary notifications until the outer dispatch returns, and check each Omega handler's reach without guessing host internals. Raw callbacks keep the provider's admitted behavior and provenance.

Trust composes by its weakest link: derived Omega WCSU plus an admitted foreign premise yields an admitted composite, and the artifact names whichever provider supplied the limiting premise.

These adapters do not sandbox an opaque in-process native binary — any such binary joins the partition's TCB and can overwrite its memory. Permanent unverified native code belongs behind process, address-space, or hardware isolation. UEFI boot services are a temporary platform dependency that vanishes at `ExitBootServices`.

Provider closure builds a scope-relative executable TCB manifest independently of source `reaches`, listing each entry's identity, evidence, origin (static selection vs. runtime admission), and memory, termination, fault, and resource containment guarantees. It separates `Complete(scope, evidence)` from attributed `Incomplete`: any uncontained in-process native provider makes the address-space inventory incomplete, because Cathedral's ledger can account only for code Cathedral admitted.

Cathedral's native safety profile requires acceptable scope completeness, known identities, and containment guarantees before installing code. Portable Omega IR (including proof-carrying evidence) is verified and then interpreted or lowered locally through Cathedral's trusted installer; vendor-supplied native bytes require a native-refinement route, enforced isolation, or rejection. UEFI stays strictly beneath the post-boot component world.

Foreign bindings also guard floating-point control state. Either the binding proves the target leaves MXCSR/FPCR untouched, or the adapter saves and restores them. Inbound callbacks install Cathedral's canonical mode before running checked code and restore the foreign mode on exit, so a native library toggling FTZ/DAZ never corrupts later `f32` math.

## Admitted executable installation and multicore boot

Cathedral has no general `ExecutableMemory` capability and never turns raw bytes into runnable code. Executable status comes only from Omega's validation and admission pipeline over an immutable artifact, bound to its content, identity, relocations, footprint, and placement plan. The artifact is borrowed; linearity starts at extent-backed `CodePlacement`:

```text
CodePlacement(W + NX)
    -> materialize -> FrozenPlacement(R + NX)
    -> final validation -> ValidatedPlacement(R + NX)
    -> install -> InstalledCode(R + X)
```

Materialization consumes write authority, closing the TOCTOU window before final validation. The boot provider enforces W^X and target cache/instruction-fetch synchronization synchronously in v1. Swapping requirement bindings remains a separate logical versioning step.

Page-table APIs and checked assembly demand this same artifact provenance before granting execute permission. Device firmware is an upload to hardware, not host code; runtime code updates go through quiescence and versioning. In checked Omega, return integrity follows from memory safety plus non-addressable live stacks and control state, while indirect calls require sealed requirement-compatible entries. `Task<T>` exposes no stack or saved-state fields, so code cannot inspect or overwrite another task's control flow. Opaque providers lacking admitted call/state exits must be hardware-isolated or rejected; Omega's external-root binding fails closed unless realized return control and restored state carry a valid trust or hardware-isolation receipt.

The boot trust chain runs: trusted-build validation and signed identity → secure boot gate → measured-boot log → boot-admitted installer for later artifacts. Independent PCC final-byte checks and CET/PAC/shadow-stack hardening can shrink compiler trust later without blocking v1.

Cathedral components ship in a minimal Omega-native container decoded via checked layouts, with bounded tables, closed relocations, and separate proof/contract/footprint sections (ignorable metadata carries no authority). UEFI PE/COFF is only a thin outer boot wrapper, never the component format.

SMP AP bringup is a required acceptance test: constrained low-memory placement, checked real/protected/long-mode transitions, post-load materialization, admitted installation, cross-core visibility, an AP external root, and per-CPU stacks/state — with no hand-assembled raw trampoline bytes.

## Cathedral implementation order

1. Omega parsed checked assembly and the initial x86 contract catalog.
2. Omega `CallingPolicy::plan` source integration and `CallPlan + StatePlan` entry derivation (trait-parent composition and policy semantics are defined).
3. Drive Omega's provider-execution binding, fixed-work summaries, and artifact-wide WCSU composition from Cathedral's concrete provider.
4. Once Omega removes its IDT-specific lifecycle, build Cathedral's direct-destination checked writer over an unpublished writable placement and sealed boot resolver: verify the software-fault-free bootstrap certificate, produce the materialized table and receipt, provision the full exception IDT plus dedicated fault ISTs and shared IRQ IST, and wire `IdtControl` installation, record-before-`lidt`, and save-all-GPR/no-SIMD stub checks. Omega supplies only the generic materializer, root ledger, and checked instruction contracts.
5. Bring up PIT/PIC under QEMU with the fixed-work timer root and coalescing timer-service wake, then add LAPIC one-shot timing.
6. With the linear Extent and receipt-backed `Granted` root live, add physical-space/right facts, checked transforms, and placed views, then move UART/MMIO onto them.
7. Correct-by-construction page tables and AP bringup.
8. External loans, IOMMU DMA, and hostile shared-page acceptance tests.
9. Extent-backed task runtime under the carry/runtime admission model.

## Cathedral-owned open decisions

- Exact privileged broker split among address-space, artifact-installation, interrupt-installation, and IOMMU providers.
- Which device reset failures trigger bus-wide or power-domain escalation.
- Which hardware or virtual platform first requires AP bringup and IOMMU enforcement rather than reporting degraded mode.

Omega's carry/runtime, admitted-artifact installation, checked-return, local dynamic-descriptor, and object-safety contracts are settled. Local dynamic values stay artifact-local; Cathedral component boundaries use bindings and proxies instead. What remains is implementation, not Cathedral-private syntax.
