# Chapter 02: Memory & Persistence Model

> Omega makes memory safe. Cathedral makes it coherent and single-level: persistence is a property of a typed object, not a separate disk world, and that coherence must survive hot swap, migration, and crashes.

## Design status

The single-level store is a candidate programming model; schemas/codecs, a transaction engine, and a recovery protocol still mediate RAM and durable storage. The [storage foundation proposal](../../proposals/0002_dbfs_storage_foundation.md) tracks the active experiment, while persistent authority and cross-kernel transactions remain [owner choices](../../../OWNER_QUESTIONS.md#kernel-mechanisms-versus-platform-orchestration).

## The Legacy Model

A C OS hands out raw virtual address spaces and hopes everyone behaves. Shared memory, CoW, mmap, page cache, and zero-copy IPC work without checked lifetimes, leaving crash consistency to each app. Persistence is a second world glued on by hand-rolled serialization with no type continuity between disk bytes and running code.

## The Cathedral Model

Omega owns memory safety. Cathedral aligns ownership, sharing, and lifetimes across RAM, shared buffers, and durable objects so the same analysis covers authority and hot swap.

### One tiered store, not memory vs. disk

Hardware is blurring the RAM/disk wall into a continuum — cache, HBM, DRAM, CXL pools, persistent memory, SSD.

The candidate single-level store exposes persistent typed objects through one access model while the runtime manages residency and durable encoding. Even without app-written serialization glue, RAM layout and durable format remain distinct versioned contracts, and working-RAM edits still require explicit commit ([[filesystem_as_database]], [[transactions_and_consistency]]).

Intel discontinued Optane in 2022, making byte-addressable persistent DRAM less certain, but CXL tiering is active and the model still holds when durability bottoms out on fast SSD.

### Scope: a consequence, not a pillar

The single-level store is a nice consequence of typed objects plus capabilities, not a reason for Cathedral to exist, and "death of save" is an empty slogan:

- **"No more saving / no filesystem API" is a slogan, not a win.** `save()` just becomes "be reachable from a realm root", `read()` stays `read(object, range)`, and imperative verbs return at every external edge (USB drives, network peers, email).
- **Single-app persistence is a userspace concern.** Games and ORMs already persist state without OS help; "apps can persist their state" never justifies an OS feature.
- **The marshalling win is Omega's type system, not "single-level."** Persistent typed heaps (ZODB, GemStone, Smalltalk) already get ~80% of it on legacy OSes.
- **Typed persistence still has representations.** Runtime codecs hide glue without erasing durable formats, schema evolution, or the line between working RAM and committed state.
- **"Everything reachable persists" is wrong.** Durability follows the realm root, not `main`'s stack; dumping all RAM is only a hibernate fallback for foreign code.
- **"N subsystems collapse to one" over-counts.** Storage naming collapses, while hot swap and cross-machine migration still marshal capabilities into crypto tokens.
- **The graveyard is real.** Multics, EROS/KeyKOS, Smalltalk, and Phantom all proved orthogonal persistence works technically — and does not drive adoption on its own.

The honest win is smaller and mostly OS-internal: fewer storage seams, fewer CVEs, and a smaller proof surface, plus two OS-only dividends — cross-app coherence (shared data, crash consistency, system-wide search/backup) and unforgeable capabilities surviving a crash without re-deriving handles from paths.

The model still needs explicit contracts for placement, commit, and migration; borrow checking does not eliminate residency or quiescence rules, and persisted bytes alone never re-establish capability authority.

### Safe references versus hot swapping

If component A borrows into component B's state, upgrading B ([[updates_and_hot_swap]]) collides with that borrow. Long-lived borrows block quiescence unless Omega's borrow checker stops them from crossing swap points.

### Address data, extent authority, and allocation

The accepted [memory-budget contract](../../spec/resources/memory_budgets.md) allows conserved backing grants and optional allocator interception. Allocator strategies live in libraries or userspace while privileged mapping and enforcement stay in the kernel, with direct delegation avoiding mandatory ancestor hops.

Its [ordinary backing allocation](../../spec/resources/memory_budgets.md#ordinary-backing-allocation) contract requires a positive byte count, a qualified `Extent` with honest usable length and provider alignment, and zeroed writable/non-executable fresh backing. Zero-byte requests fail; there is no second `MemoryBacking` carrier or runtime alignment field, nor any universal page size. Local recycling strategies never exempt freshly issued backing from zeroing.

Low-level memory keeps three layers separate: `address` is inert numeric data; `Extent` is linear authority over `[base, length)` with space, rights, provenance, and lifetime; allocation packages carve qualified extents into owned storage claims. MMIO views, firmware tables, shared pages, and page-table builders all start from extents, never fabricated integers.

Strategy state and issued claims stay linear — bulk reset is illegal while any claim lives. Issued storage does not automatically establish a live `T`, and recycled bytes are not assumed zero. Before handing storage to another principal, the provider must clear every visible byte (including padding and slack); recipient initialization never satisfies that duty.

One linear Extent holds base and `u64` length while domains track space, rights, provenance, and mapping era. Root grants come with platform receipts; splits conserve the interval; merges require shared ancestry, not numeric adjacency; mapping consumes destination virtual authority while borrowing or consuming its source; and placed views preserve borrow polarity.

New page tables build through checked, capability-gated fields until validated; imported tables start as untrusted bytes; and unmapping requires acknowledged TLB/quiescence invalidation before reusing frames.

## Concerns & Design Space

- **Address spaces & isolation.** Language-isolated SAS (zero-copy, fast IPC, easy hot swap) vs. hardware address spaces (defense in depth), chosen per component ([[kernel_architecture]]).
- **Capability-safe shared buffers.** Buffers are capabilities with domains (`Buffer::ReadOnly`, `Buffer::Writable`) and checked aliasing, not raw mappings.
- **Zero-copy IPC & borrowing across boundaries.** Borrows crossing IPC ([[ipc_and_service_invocation]]) couple both components' upgrade lifetimes.
- **Resource lifetime is a lease.** Timers, endpoints, cursors, and views tie to an instance lease and reclaim on death — no dangling references ([[capability_lifecycle]]).
- **Reading is `read(object, range)` returning a borrowed view.** One zero-copy operation handles paging and pinning: holding a view keeps that range resident in RAM, dropping it allows eviction, eliminating separate prefetch/pin APIs. Non-persistent secrets stay a type property ([[secrets_and_keys]]), not a memory flag.
- **Mapped objects, but no `mmap`.** No raw POSIX `mmap`; components hold typed references, borrowed views, or extent-qualified placed views while the runtime handles paging ([[filesystem_as_database]]).
- **Memory tiering & placement.** Moving hot objects across HBM, DRAM, CXL, persistent memory, and SSD is a budgeted governance choice ([[scheduler_and_resources]]).
- **Crash consistency requires durable publication.** RAM edits publish only on explicit commit under the storage engine's recovery protocol — a pointer flip alone is not power-loss safety. Multi-object transactions and irreversible outputs belong to [[transactions_and_consistency]] ([storage proposal](../../proposals/0002_dbfs_storage_foundation.md)).
- **The immortal-corruption hazard.** Persistence preserves logical bugs too — rebooting no longer wipes bad state. CoW versioning ([[filesystem_as_database]], [[versioned_state_and_migration]]) backs up invariants by letting you roll back semantic or migration errors.
- **Reclamation follows all required roots.** Current objects, retained history, active readers, and open transactions all pin backing, so dropping a name never proves bytes free immediately. Near-full stores also reserve headroom for reclamation ([[filesystem_as_database]]).
- **Historical persistent data.** Format packages keep immutable era schemas, lineage sums, codecs, and conversion machines; each store declares how far back it reads ([[versioned_state_and_migration]]).
- **Proof-carrying shared memory.** Can shared buffers carry consumer obligations like init-before-read or write-once?
- **Zero value.** A zero object reference is empty and a zero-length view pins nothing (shape 1), so `read(object, range)` returns 0 bytes safely and zero-allocated durable `data` starts valid ([[omega_substrate]]).

## Key Questions

- Should cross-component borrows be allowed at all, or should Cathedral require owned transfers, copies, or leases?
- Can the type system prevent borrows from crossing swap points, or is runtime draining always needed?
- What survives migration (bytes, typed objects, or re-derived objects), and what happens to outstanding references?
- Is persistent data ordinary `data` on durable backing, or a distinct kind with separate contracts?
- Can a single-level store scale across tiers without splitting into an explicit store plus log-backed cache ([[filesystem_as_database]])?

## Omega Leverage

- Ownership, borrowing, and moves separate borrowed, owned, and stored lifetimes for hot-swap analysis ([Omega Chapter 4: States And Transitions](https://github.com/CathedralOS/Omega/blob/main/wiki/language_guide/chapter_4_states_transitions.md)).
- Domains express buffer permissions on one handle type; era schemas and migration machines decouple runtime identity from durable formats ([[versioned_state_and_migration]]); proof obligations capture init-before-read and aliasing.
- Cross-IPC borrows and persistent lifetimes distinct from RAM lifetimes remain language/runtime extensions Cathedral needs.

## Open Questions

- Is cross-component borrowing worth its upgrade cost, or should Cathedral forbid it and copy?
- Can memory-mapped typed objects stay crash-consistent without a full transaction engine underneath ([[transactions_and_consistency]])?
- How does the page cache charge against capability-gated storage budgets ([[scheduler_and_resources]])?

## Related
- [[component_model]] — who owns state, and the crash boundary around it.
- [[ipc_and_service_invocation]] — whether references and buffers cross IPC.
- [[versioned_state_and_migration]] — persistent data as versioned typed objects.
- [[updates_and_hot_swap]] — borrows, quiescence, and the swap point.
- [[filesystem_as_database]] — the content-addressed object graph the single-level store shares.
