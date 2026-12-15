# DBFS storage foundation

| Status | Scope |
| --- | --- |
| Proposed | Engine and layout study; no accepted disk format or production API |
| Specification owner | [Realms and objects](../spec/storage/realms_and_objects.md) accepts independent copies, persisted paths, and queryable hierarchy metadata; engine and layout remain proposed |
| Existing evidence | [Object store](https://github.com/CathedralOS/Cathedral/blob/3235c7f4b867909c5d921512aed8fdf9ec120c65/source-rs/platform/libraries/database-objects/README.md): numbered objects, shared content, copies, pins, and bounded collection behind private roots |
| New evidence | [Host layout lab](../../tools/storage-lab/README.md): flat/tree chunk refs, inline contents, range reads, batched edits, and retained versions |

## Direction and boundaries

DBFS should build on proven database designs. A transactional ordered KV store
for metadata plus immutable chunk storage for bulk bytes is a strong candidate,
not a final choice. BLAKE3 is the provisional content hash; its internal 1 KiB
hashing chunks do not dictate storage chunk size. Neither this proposal nor the
host lab freezes a hash encoding or disk ABI.

Storage policy, object semantics, queries, version retention, and change
subscriptions live in userspace `platform/`. The kernel handles isolation, IPC,
memory, and device grants; `distribution/` sets defaults and UI. The accepted
[atomic batch](../spec/storage/atomic_batches.md) applies within one storage
service's transaction domain — cross-cutting atomicity between durable storage
and kernel authority is out of scope.

The first goal is a solid base for both tiny objects and large byte streams,
with fast range edits and explicit committed versions. The public API must
never turn global hash lookup into read permission: deduplicating bytes on disk
never merges object identity or realm authority.

## Candidate representation

Persisted app references use paths within their view. The table below describes
candidate internal records, not a public stable-ID API. Names and declared
media types live in hierarchy metadata and must support indexed type queries
inside authorized views. Stable IDs and aliases are deferred; named lookup and
media-type filters are not built in the guest yet.

| Record | Meaning |
| --- | --- |
| Object ID to head version | Stable ID across edits; write checks run here |
| Version to metadata and content manifest | Immutable snapshot, including logical length and layout |
| Content digest to physical location(s) | Internal movable placement; never exposed as authority |
| Parent ID and name to child reference and declared media type | Hierarchy metadata; exact layout and alias rules remain proposed |
| Commit sequence to changes | Durable change log committed alongside the data |

A logical object graph fits cleanly on indexed KV records — a graph-shaped API
does not require a graph database. Keep object ID, version ID, content digest,
and disk location distinct. Hash inputs need canonical encoding, explicit
lengths, and domain tags per node kind. Empty content has its real digest; an
inert zero handle is an API sentinel, never a claim that BLAKE3(empty) is all
zeroes.

```mermaid
flowchart LR
    cap[Authorized object handle] --> head[Object head record]
    head --> version[Immutable version / manifest]
    snapshot[Retained version or active reader] --> version
    version --> chunks[Immutable content chunks]
    chunks --> placement[Internal physical location index]
```

The host lab builds chunks, flat or fixed-fanout tree manifests, range reads,
batched range edits, and an explicit list of retained versions. It omits the
object table, capabilities, queries, and publication transaction shown above.

## One update and its failure boundary

A 100-byte edit inside a 10 MiB object runs five steps:

1. Resolve the authorized object ID and read its expected revision.
2. Build new chunks and a new version, reusing unchanged chunks.
3. Make new backing durable before any recoverable pointer references it.
4. Inside the metadata transaction, check conflicts and authority, then publish
   the new head, indexes, and change record atomically.
5. Reply only after the engine's durability barrier finishes.

Active readers keep using older pinned versions. An interrupted write may leave
unreferenced chunks that recovery or GC must clean up, but a published version
must never point to missing bytes. Because a lost reply can hide a committed
write, retries need idempotency keys or reconciliation (already tested in the
catalog lab).

This is an invariant any chosen engine must guarantee, not something a single
pointer write or flush gives you for free. If blobs and metadata sit in
different files or structures, their flush order and crash recovery are one
problem. Old blocks cannot be recycled while any committed root, retained
version, or active reader still references them.

Realms scope naming and authority, not transaction boundaries: one engine can
atomically update multiple authorized realms. Two-phase commit applies only
when independent storage services must commit together, with explicit recovery
and availability tradeoffs. A local durable change log with subscriber cursors
does not need CRDTs; multi-writer sync needs its own conflict model, since
logging raw byte streams does not magically make them mergeable.

## Engine families to evaluate

These are candidates to measure, not winners or port commitments:

| Family | Why investigate it | Evidence needed for Cathedral |
| --- | --- | --- |
| Copy-on-write B+ tree / shadow paging | Ordered metadata and cheap snapshots fit naturally | Path-copy write amplification, snapshot pressure, free-space recovery, and reader lifetime |
| B-tree with journal/WAL | Proven local transactions and crash recovery | Random-write cost, checkpoint pauses, version history, and blob integration |
| Log-structured merge tree | Fast batched writes and ordered scans | Compaction and read amplification, tail latency, and bounded background space |

Compare existing codebases, not just textbook designs: OS, allocator, locking,
and mmap assumptions drive port cost, and choosing a family does not mean
writing a new engine from scratch.

Primary references: [LMDB API and architecture](https://github.com/LMDB/lmdb/blob/mdb.master/libraries/liblmdb/lmdb.h),
[SQLite atomic commit](https://www.sqlite.org/atomiccommit.html),
[SQLite WAL](https://www.sqlite.org/wal.html),
[RocksDB overview](https://github.com/facebook/rocksdb/wiki/RocksDB-Overview),
[FoundationDB's layered transactional model](https://apple.github.io/foundationdb/developer-guide.html),
and [the official BLAKE3 implementation](https://github.com/BLAKE3-team/BLAKE3).

## Evidence before an engine or format commitment

Start with the host layout lab: 4/16/64 KiB fixed chunks, with and without a
128-byte inline threshold. Test tiny objects, a 10 MiB sequential object,
aligned and unaligned 100-byte edits, repeated edits with and without history,
identical copies, and a 1-byte prefix insert, checking exact byte output every
time.

The [comparison](https://github.com/CathedralOS/Cathedral/blob/3235c7f4b867909c5d921512aed8fdf9ec120c65/tools/storage-lab/README.md#observed-comparison) tests
flat manifests against fanout-32 and fanout-128 copy-on-write trees, comparing
batched vs. single updates and cold range-read metadata. With 4 KiB chunks, one
aligned small edit rewrites 81,937 bytes of flat metadata vs. 2,212 bytes in a
fanout-32 tree, though cold range reads touch four metadata records instead of
one big flat record. That justifies splitting chunks from mutable reference
trees without picking a final fanout, engine, or block size. Packed lengths
omit index keys, alignment padding, logs, replication, compression, and
allocator overhead, and host wall time is not real disk throughput.
Content-defined chunking stays open for shifted-data reuse independently of the
metadata engine.

The [engine comparison](https://github.com/CathedralOS/Cathedral/blob/3235c7f4b867909c5d921512aed8fdf9ec120c65/tools/storage-lab/engines/README.md) runs the
same records on redb 4.4.0 and SQLite (DELETE and WAL modes). Its 48 cases
check ordered event scans and full equality after reopen, plus nine crash tests
covering death before/after commit and failed disk growth. Content, heads, and
events share one transaction with blobs kept inside the engine; external blobs
and DBFS queries are not tested yet.

With 4 KiB chunks, one tree-32 edit sends 6,555 KV bytes and triggers 61,760
redb write bytes (flat layout sends 86,181 and writes 172,352). Batching 64
adjacent edits drops tree-32 writes from 3,960,832 to 65,856 bytes and syncs
from 64 to one. File lengths and SQLite sidecars are logged separately and do
not equal physical flash writes or allocated blocks. A `no_std` redb backend
probe compiles for bare-metal x86-64 and ARM64, and guest proofs below pair it
with a funded allocator and bounded block adapter; redb remains experimental,
not chosen, and production budgets and concurrency are still open.

The [publication stress lab](https://github.com/CathedralOS/Cathedral/blob/3235c7f4b867909c5d921512aed8fdf9ec120c65/tools/storage-lab/engines/stress/README.md)
builds payloads and hashes before taking the writer lock, checks expected
revisions inside the transaction, and aborts the whole batch on conflict. It
measures queueing and writer lock time alongside bulk imports and concurrent
readers: a big atomic import delays interactive writes more, and splitting it
changes atomicity rather than being a free speedup.

Its simulated crash backend passes 150 crash points across writes, resizes, and
syncs for two payload sizes with retained and retired versions, checking exact
old-or-new recovery and valid refs. Releasing a pinned reader lets 289
replacements run under the same size cap and recover cleanly after hitting the
cap. These tests do not cover arbitrary hardware faults or all GC edge cases.

The [admission lab](https://github.com/CathedralOS/Cathedral/blob/3235c7f4b867909c5d921512aed8fdf9ec120c65/tools/storage-lab/engines/stress/admission/README.md)
reserves payload plus per-object bytes before preparation and holds them
through commit. It caps total and per-producer bytes and requests, rejects
oversized atomic batches instead of splitting them, and round-robins ready
producers. Three runs complete 384 commits with accounting returning to zero,
plus failure tests for cancel, conflict, prep failure, and engine errors. This
caps request payloads — not total RAM, engine CPU, or commit latency — and uses
lab-assigned producer IDs rather than guest capability budgets. No priority
policy is chosen yet.

Next steps: test controlled arrival rates and producer windows, widen crash
histories, and add metadata queries, measuring real bytes read/written,
flushes, peak RAM, read latency, GC cost, and free headroom near disk full with
pinned snapshots. An in-memory reachability sweep does not prove production GC
or near-full progress.

Before picking an engine, we need repeatable workload numbers, explicit crash
assumptions, old-or-new recovery tests, conflict/isolation tests, and bounded
reclamation. Kernel wiring waits on a proven userspace engine; QEMU neither
replaces crash semantics nor measures real disk speed.

The [experimental volume bootstrap](https://github.com/CathedralOS/Cathedral/blob/3235c7f4b867909c5d921512aed8fdf9ec120c65/tools/storage-lab/engines/volume/README.md)
gives the engine a bounded slice of a raw image, with an envelope holding
volume ID, version, geometry, and logical engine length outside redb's format.
Formatting marks the volume incomplete and flips to ready only after durable
init; opening never auto-formats. Redundant checksummed headers and fault
injection test that transition, though this is not a final disk ABI or
partitioner. Updating the envelope on every length change needs performance and
flush review before guest promotion.

The [guest block-boundary proof](https://github.com/CathedralOS/Cathedral/blob/3235c7f4b867909c5d921512aed8fdf9ec120c65/source-rs/platform/libraries/storage-volume/CHARTER.md)
shares that envelope codec and tests byte/sector mapping, explicit ATA flush,
cold reboot, and corrupt-copy rejection; the host checks the full disk image
and reopens the engine. A separate funded-heap proof runs real guest
transactions and unclean crash recovery inside bounded memory and disk quotas,
without changing layer ownership or picking a final engine.

The [private content guest proof](https://github.com/CathedralOS/Cathedral/blob/a0722a9af1b4f84a7a3bdb64c5060e15c52aceda/source-rs/distribution/lab/objects/README.md)
shares the manifest encoder and BLAKE3 domains, committing chunks, manifest,
head, event, and quota ledger in one guest transaction. Two clients hold
private roots and zero disk authority. Immutable attachments keep hashing and
writes on identical bytes; preparation runs before locking the writer, expected
revisions are checked inside, and rejected writes roll back cleanly. Cold
reboots read back committed data, an independent host verifier checks every
retained record, and allocation samples track recovery, prep, commit, and
close.

Currently each root holds 16 KiB contents under a 24 KiB retained-record quota,
with two durable pin slots and bounded GC that deletes at most eight retired
records per transaction and updates logical quotas (deleting events before
their blobs so interleaved pins never revive dangling refs). Host tests reopen
after every pass across 600 replacements in a fixed extent; three guest boots
test pins, release, GC, and sealed bulk reads.

The guest store now holds multiple numbered objects per root sharing chunks and
manifests, with cheap copy writing only a new head and event. The Notes app in
the matrix desktop saves, duplicates, and switches notes over normal matrix
IPC, and a host verifier checks after cold boot that two notes share one
manifest — our first cheap copy in the booted OS. Copies have independent
identities as recommended below, without accepting that recommendation,
settling cross-root sharing, or freezing production rules.

Logical quotas are not reserved physical blocks. General GC, near-full disk
progress, watcher replay, deeper trees, guest-side crash cuts, and multi-object
queries still need work. Bulk replies stay charged to the provider until the
last reader drops them; transferable funding and per-client fairness need
design. An intermittent ATA busy timeout is still undiagnosed (diagnostics and
QEMU tracing are now wired in). These are engineering gaps, not new owner
questions.

## Performance boundaries to preserve

- Do prep work before taking the writer lock, then revalidate revisions on
  commit. General query-predicate conflicts stay part of the open isolation
  spec.
- Cap admitted bytes and in-flight requests, track queue wait separately from
  writer lock time, and keep batch boundaries explicit. Request counts alone
  cannot bound memory for big payloads.
- Keep buffer lifetimes clear enough for zero-copy later. Bytes must not change
  between hashing and disk writes; unprotected shared memory breaks this.
- Decouple logical chunks from physical packing, placement, and I/O calls. Never
  force one IPC, allocation, or disk write per chunk.
- Budget reader pins, retained versions, and GC headroom explicitly. Treat
  global ordering, deduplication scope, and atomicity as design choices, not
  accidents of the first single-writer engine.

Today's stress lab still writes bulk bytes while holding the writer lock.
External blobs could shorten that lock at the cost of separate durability
ordering and orphan cleanup. SIMD and worker pools can speed up hashing and
prep without changing digests or commit rules, but cannot remove serialization
that the semantics require.

## Owner choices and compatibility

The [change-watch contract](../spec/storage/change_watches.md) settles live
delivery, durable capture, and subscriber funding: platform storage captures
events, callers fund live buffers, and required durable records commit with
mutations. [Atomic batches](../spec/storage/atomic_batches.md) settle explicit
revision checks and all-or-nothing writes inside one service; general
query-aware isolation waits for a real user.
[Deletion and erasure](../spec/storage/deletion_and_erasure.md) settles
reference-scoped deletion and hidden backing: independent copies survive, and
unsupported crypto-erasure refuses rather than downgrading. Keys and physical
sharing must obey those rules (no cross-realm crypto scheme is chosen yet).
Aliases and general history retention stay outside these specs. Chunk sizes,
fanout, benchmarks, and engine choices are engineering work, not owner
decisions.

Identity and alias rules affect persisted refs; history rules affect backups
and watcher replay; cross-domain deduplication affects billing, confidentiality,
and erasure. The lab runs in one trusted local domain and settles none of those
questions, and no existing guest catalog is migrated to the experimental
manifest format.
