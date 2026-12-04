# Chapter 01: The Omega Substrate

> The guarantees of an operating system are only as strong as the language underneath it. Omega exists to give Cathedral a stronger foundation than any operating system has had.

## The Legacy Contract

In legacy operating systems, types, permissions, protocols, lifetimes, and upgrade rules survive only through human discipline, linters, and code review. The kernel cannot ask the language "what can this code do?" because the language does not know.

Cathedral avoids that trap by starting with a language that does.

## Cathedral & Omega

Cathedral is written in Omega, a language strict enough to carry the safety model itself rather than bolting safety onto an unsafe base. Omega provides the primitives an authority-first, upgrade-first OS needs; Cathedral gives them operational life as a scheduler, loader, store, and driver host.

## What Omega Already Provides

- **`data` / `machine` / `state` / `transition`.** State is plain `data`; behavior is a `machine` over that data. Control flow is a graph of `state`s and `transition`s that the compiler can inspect, prove over, and schedule. See Omega [Machines](https://github.com/CathedralOS/Omega/blob/main/wiki/language_guide/chapter_3_machines.md) and [States And Transitions](https://github.com/CathedralOS/Omega/blob/main/wiki/language_guide/chapter_4_states_transitions.md).
- **`domain`.** A domain is a named proof fact attached to a value (`Folder::Writable`, `Player::Alive`), letting Cathedral express permission levels, validity classes, and lifecycle states without inventing separate wrapper types.
  A domain separates its predicate body from any compiler-defined roles (such as dimension/operator rules or arithmetic policies): distinct roles compose, while two declarations competing for the same role are rejected. Transparent domain aliases expand to their underlying atoms before type, contract, admission, or runtime checks, and errors name the exact unmet atom.
  Omega tracks owner-machine, domain-operator, and boundary-requirement origins separately. Trusted predicates sit in ordinary `requires` clauses, exact trait requirements in the domain body authorize routed creation, empty declarations allow qualifying directly from the raw value, and `as` coercions preserve meaning without running arbitrary user code. Visibility controls who can conform or call, and admitted boundary routes carry receipts identifying the chosen provider. See Omega [Domains](https://github.com/CathedralOS/Omega/blob/main/wiki/language_guide/chapter_8_domains.md).
- **`boundary` + service and operational contracts.** `boundary` marks where proved Omega code meets external providers or trust edges. The `reaches` row lists only normalized boundary-trait services, while separate `invokes`, `suspends`, and `blocks` clauses bound synchronous calls and waiting behavior. Each axis propagates on its own rules as an explicit API ceiling, kept separate from authority values, trust receipts, resources, errors, termination, and mutation. See Omega [Capabilities, Reach, And Boundaries](https://github.com/CathedralOS/Omega/blob/main/wiki/language_guide/chapter_19_capabilities_effects_boundaries.md).
- **Authority flow.** The compiler infers from values, domains, calls, returns, stores, and boundaries what each unit accepts, uses, derives, stores, acquires, returns, and releases. That report feeds Cathedral's authority graph.
- **Ordinary data evolution.** Old external formats stay plain immutable `data`, sum types, layout/codec policies, provenance domains, and checked conversion machines. Cathedral builds live replacement on top by orchestrating provider implementations, binding eras, liveness pins, resource demands, admitted runtime ops, and ordinary phase machines. See Omega [Versioned Data](https://github.com/CathedralOS/Omega/blob/main/wiki/language_guide/chapter_14_traits.md#versioned-data).
- **Programmable schemas and layouts.** Plain `data` carries stable `#N` field and case IDs plus tombstones, while layout and codec policies define the wire bytes. Cathedral's IPC, networking, and storage edges declare what compatibility they need and pick matching policies. See Omega [Wire Protocols](https://github.com/CathedralOS/Omega/blob/main/wiki/language_guide/chapter_14_traits.md#wire-protocols) and Omega's programmable-layouts brief.
- **OS memory/hardware foundation.** Inert addresses, range-owning `Extent`s, ordinary allocator packages, programmable layouts, separate access plans, checked assembly, boundary entry plans, symbolic materialization, external-root reporting, and external loans give kernels and drivers everything they need without special interrupt, MMIO, DMA, or allocator keywords. Cathedral's strict profile is [[hardware_foundation_profile]].
- **Authority values and boundary evidence.** Runtime authority is plain data paired with routed domain facts. An admitted provider mints a root only by satisfying an exact boundary requirement named by the domain, and admission records that receipt. Omega rejects self-asserted membership claims, keeps the authorizing requirement signature on admitted evidence, and ensures checked transforms conserve existing claims. Artifacts record whether each fact was checked, transformed, validated, or accepted (Omega's authority-values-and-boundary-evidence brief).
- **Proof obligations.** Contracts (`requires` / `ensures`), bounded values, borrow facts, termination claims, and relax scopes. See Omega [Proof Obligations](https://github.com/CathedralOS/Omega/blob/main/wiki/language_guide/chapter_9_proof_obligations.md).

## The Division of Labor

Omega answers "is this sound?" Cathedral answers "should this happen, now, here, and for whom?" Every chapter follows this split:

| Omega owns | Cathedral owns |
|---|---|
| Whether authority *can* flow (types, domains, reach) | Where authority *comes from* (brokers, prompts, the store) |
| Whether a migration is *type-safe* | When a migration *runs* and on whose schedule |
| Which services a component *could* reach | Whether the running system *grants* them |
| That a protocol change is *compatible* | Which versions are *deployed* and routed |
| That a swap is *borrow-safe* | Reaching *quiescence* in a live system |
| Candidate stack, work, and state demands plus general admission facts | Provisioning peak coexistence, choosing drain policy, and reclaiming old eras |
| Data-race freedom, protocol preservation, and checking composition proofs | Scheduling policy, core placement, fairness, context switching, and target timing |

The concurrency row is deliberately asymmetric. Omega proves data-race freedom for every scheduler, and protocol proofs check the properties they state. Whole-system deadlock, starvation, memory, and latency guarantees depend on a concrete deployment — Cathedral's scheduler, placement, timing, and providers. Omega will expose a compiler-issued sealed composition model for ordinary proof machines when a real profile needs it. Supplying a scheduler never lets Cathedral turn an opaque wait or missing fairness fact into a theorem.

## Zero Is Initialization

Zero Is Initialization (ZII) is a design preference, not a rule that all-zero bytes are valid for every type. Keep three layers distinct:

1. Storage and layouts stay zero-representable so `.bss`, bulk zeroing, and cheap preallocation still work.
2. Establishment decides when raw bytes become a usable value.
3. APIs give all-zero a useful meaning when one exists.

Bulk data usually has a natural empty zero: a zero page-table entry is not present; a zero ring is empty. Optional handles can use an obligation-free zero case when absence is normal.

Authority and foreign validity do not get a free pass. Zero-fill must never mint an `Extent`, DMA transfer, interrupt mask, signing right, installed table, or linear obligation. A linear slot uses `Empty | Live(value)` so the obligation exists only in `Live`. Even when every zero PTE is individually valid, the whole page table stays unestablished until `finish()` proves it `Installable`.

Security drives the choice, not symmetry: prefer a valid zero unless letting zero through would forge authority, validity, or installation. You keep cheap static zeroing without turning null handles into forged power or silently dropping writes.

## Concerns & Design Space

- **Capabilities as values vs. as kernel objects.** Omega models authority as plain values plus domain facts, without a `uses capability` keyword. Cathedral keeps that model at runtime: a held handle is a plain claim ticket (`{slot, generation}`), while live authority sits in the OS's per-principal generational grant arena and is checked on use ([[capability_lifecycle]]). Static analysis shows what a holder may do; the arena says whether the grant is still alive.
- **The boundary registry as the trusted base.** Omega accepts host authority only from registered `BoundaryProvider`s in whitelisted packages. Those providers make up most of Cathedral's trusted computing base.
- **Package policy as admission, not semantics.** Omega rejects malformed or forged authority regardless of OS policy. Cathedral then checks whether a package's full transitive authority expansion is acceptable. Full manifests stay machine-readable, while human diffs rank by severity so inert local tokens stay quiet and new DMA, IOMMU, or root-memory access blocks.
- **Single address space vs. hardware isolation.** Running mutually proved components in one address space (like Theseus or Singularity) is Cathedral's biggest structural performance lever. When the compiler proves components safe against each other, the OS can drop the hardware wall: IPC becomes a direct call, OS service "syscall" paths skip mode switches, context switches skip TLB flushes, and zero-copy is default because boundaries need no defensive copying. C+Linux cannot remove those MMU costs because C cannot be proved safe. Yet this choice still collides with drivers, kernel structure, and untrusted legacy code ([[kernel_architecture]]).
- **The bound on that win.** That speedup applies only inside the proved core. Untrusted or foreign code stays behind hardware isolation at Linux-like cost. Proof can force slower designs, and a clean-slate OS starts behind decades-tuned stacks almost everywhere else.
- **The compiler gap.** That gap is narrower than history suggests. Omega's optimizer starts with aliasing, value-range, purity, and whole-program facts that C compilers must imperfectly reconstruct. Its verified-equivalence gate can also accept machine-generated (search or LLM) optimizations by proof rather than manual review (Omega's verified-gated ML optimizer brief). High-level passes can eventually outrun LLVM even while backend tuning stays a grind. Still, the near-term pitch is not raw throughput — it is process-grade isolation at call speed, provable bounds, and live upgrade. Those gains concentrate in the proved-core service mesh (IPC-heavy and OS-service workloads), reaching parity or better elsewhere as the compiler matures.

## What Omega Still Needs to Grow (driven by Cathedral)

- A serialized capability representation. The grant arena mostly dissolves this: the durable arena holds live grants at rest while handles are inert bits, so Omega only needs typed redemption results and domains over handle types ([[capability_lifecycle]]).
- Quiescence proofs across interrupts, timers, parked activations, foreign retention, and hardware ([[updates_and_hot_swap]]).
- A Cathedral loader/runtime for replaceable implementations: era-safe requirement binding, resource provisioning, disposition accounting, lifetime-cohort mappings, and state migration ([[updates_and_hot_swap]]).
- Possibly: purpose-tagged authority (`Capability<Read<Contact.Email>, Purpose<SendMessage>>`) ([[data_model_and_privacy]]).
- Operation-capabilities for secrets (`Capability<SignWithKey(K)>`) instead of raw key bytes ([[secrets_and_keys]]).
- Concurrency completion. Real atomics already lower on x86. Built-in carry tracking covers suspension, CPU affinity, host-thread affinity, and address stability: accepted claims start pinned, checked claims inherit provenance, and positive provider contracts grant portability per axis. Local tasks run on fixed nonmoving stacks sized by `StackPlan`, `suspend`/`block` declare waiting ceilings, and schedulers discharge live carry demands directly. Still needed: the portable memory model, context-switch and park/resume lowering, `StackLease` provisioning, canonical-IR fuel and fixed-work checks, suspension-safe loans, and Cathedral's extent-backed runtime provider. Device MMIO is not "a second atomic model" — it uses `AccessPlan` and placed views ([[hardware_foundation_profile]], [Omega concurrency](https://github.com/CathedralOS/Omega/blob/main/wiki/language_guide/chapter_18_concurrency.md)).

## Key Questions

- What is the smallest set of Omega features required before Cathedral can boot a kernel?
- Which requirements belong in Omega itself versus Cathedral's runtime policy?

## Open Questions

- Does Cathedral need any capability primitive that cannot be expressed as an Omega value plus domain, forcing a language extension rather than a library?

## Related
- [[vision_and_non_goals]] — why these primitives matter.
- [[vocabulary]] — the shared terms.
- [[capability_model]] — the first heavy user of reach + authority flow.
- [[versioned_state_and_migration]] — schema lineages, conversions, and live replacement over the substrate above.
- [[hardware_foundation_profile]] — Cathedral's strict profile over Omega's OS primitives.
