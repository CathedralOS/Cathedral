# Storage stack

[Platform guide](index.md) · [Specification](../../spec/README.md)

## Storage Contracts

[Source](../../../source/platform/contracts/storage/)

- `metadata.omg`: strict RFC 3629 UTF-8 validator and 64-byte `Metadata` codec.
- `entry.omg`: 80-byte `Entry` row codec for `ENTRIES` pages.
- `storage.omg`: opcodes, `Request`/`Reply` 64-byte packet codecs, scope
  stamping, subject derivation, and monotonic wrap-safe `deadline` calculation.
- `batch.omg`: explicit atomic storage batch (`BATCH`/`BATCH_STATUS`) wire
  constants, bounded descriptor codec, and structural validator.
- `deletion.omg`: policy-aware reference deletion and scoped erasure
  (`DELETE`/`DELETE_STATUS`) retention policies, guarantee scopes, and
  reconciliation states.
- `watch.omg`: object-rooted change watches, durable capture subscriptions,
  mandatory audit policy, and sealed 4 KiB delivery batch codecs
  (`WATCH_OPEN`/`WATCH_POLL`/`WATCH_ACK`/`WATCH_POLICY`/`REPARENT`).

This package describes wire boundaries only and imports no implementations.

## Storage service

[Source](../../../source/platform/services/storage/)

Start with the [native build](../../../source/platform/services/storage/native/build.omg) and [process entry](../../../source/platform/services/storage/process/main.omg).
The [server](../../../source/platform/services/storage/process/server.omg) accepts [storage requests](../../../source/platform/contracts/storage/storage.omg)
from its clients. [Dispatch](../../../source/platform/services/storage/process/dispatch.omg) routes them to [object operations](../../../source/platform/services/storage/process/objects/),
[batching](../../../source/platform/services/storage/process/batch.omg), [deletion](../../../source/platform/services/storage/process/deletion.omg) and [watches](../../../source/platform/services/storage/process/watch.omg).
[Collection](../../../source/platform/services/storage/process/collection.omg) reclaims unreachable data.

### Follow a storage request

| Request | First decision | Next step |
| --- | --- | --- |
| List or resolve a name | [Scope and listing](../../../source/platform/services/storage/process/objects/query.omg) | [Path lookup and filtering](../../../source/platform/services/storage/process/objects/lookup.omg) |
| Read bytes | [Choose a destination](../../../source/platform/services/storage/process/objects/read.omg) | [Decode the manifest](../../../source/platform/services/storage/process/objects/manifest.omg) |
| Copy | [One object](../../../source/platform/services/storage/process/objects/copy.omg) | [A bounded subtree](../../../source/platform/services/storage/process/objects/tree.omg) |
| Publish or create | [Validate the request](../../../source/platform/services/storage/process/objects/publication/publish.omg) | [Resolve keys](../../../source/platform/services/storage/process/objects/publication/keys.omg) and [prepare content](../../../source/platform/services/storage/process/objects/publication/prepare.omg) |

A publish [checks the revision again](../../../source/platform/services/storage/process/objects/publication/transaction.omg)
inside the transaction. [Staging](../../../source/platform/services/storage/process/objects/publication/stage.omg)
returns a summary with the transaction still open. Dispatch passes the
summary to [watch capture](../../../source/platform/services/storage/process/watch_state.omg), which commits the
object and its watch changes together. [Store helpers](../../../source/platform/services/storage/process/store_ops.omg)
handle aborts. The [reply encoder](../../../source/platform/services/storage/process/reply.omg) maps recoverable errors
to wire status codes and preserves fatal storage failures.

[Batch execution](../../../source/platform/services/storage/process/batch.omg)
pairs each resulting object with its applied operation before dispatch hands
the transaction to watch capture. Live and durable feeds use the same change
categories. The durable retry record still contains only the results and
request evidence. A retry returns the saved reply without a second event.

### Follow a change watch

The [watch handlers](../../../source/platform/services/storage/process/watch.omg)
bind a target and up to two scope roots to a slot in the per-root
[object index](../../../source/platform/services/storage/process/watches/index.omg).
Opening and closing live watches updates that index in memory.
[Durable registration recovery](../../../source/platform/services/storage/process/watches/subscriptions.omg)
rebuilds the durable entries at boot and after subscription or policy edits.

On a mutation, the [parent walk](../../../source/platform/services/storage/process/watches/ancestry.omg)
accumulates membership bits for the registered targets and scopes. A move
captures both paths. Scratch space depends on registration capacity, so a
deep tree cannot exhaust an array of ancestor IDs. A repeated cycle aborts
the transaction. [Matching](../../../source/platform/services/storage/process/watches/matching.omg)
combines the subject and both paths, checks direct versus recursive membership
and hides parents outside the view. Only candidate slots receive the batch.
Durable capture precedes commit. Live delivery follows it.

The [watch client](../../../source/platform/libraries/storage-watch/main.omg)
moves one private page to storage on a live open. The caller funds the page.
Storage keeps the sole writer and returns a shared reader on the same
connection. The [publisher](../../../source/platform/services/storage/process/watches/live.omg)
writes records before publishing the producer position, then rings the
connection bell. A matching even generation brackets a stable header read.
The consumer can read records before polling. Polling advances the head and
reports the readable range. It cannot erase a gap. Only an explicit resync
resumes delivery after overflow. Closing or losing the connection removes
the registration and releases the writer. The client releases its own view.

Follow the [process dependencies](../../../source/platform/services/storage/process/build.omg) for the
[engine](#pure-omega-copy-on-write-key-value-engine), [volume](#storage-volume-envelope-and-byte-region-translation)
and [ATA driver](#ata-pio-lba28-pure-driver-protocol). The [client](../../../source/platform/libraries/user-runtime/storage/main.omg)
owns request encoding and deadlines.

[service.omg](../../../source/platform/services/storage/service.omg) is the in-memory dispatcher for hosted checks.
The [probe build](../../../source/platform/services/storage/native-probes/build.omg) enables the [fault gate](../../../source/platform/services/storage/process/gate.omg)
and [startup probes](../../../source/platform/services/storage/process/startup_probe.omg).

## Database Objects

[Source](../../../source/platform/libraries/database-objects/)

The private store runs on `cathedral_storage_engine` without heap allocation.
Each root owns numbered immutable-content objects arranged as a
tree with shared per-root chunk/manifest deduplication, exact quota accounting,
named hierarchy indices, revision pins, and bounded-workspace reachability
collection.

The host installer and both object stores use the same
[`COPY_LIMIT`](../../../source/platform/libraries/database-objects/format/records.omg) of 96 objects per subtree copy, including
the source root. The stock desktop template uses 87 with a Preview installed.
This limit bounds temporary traversal and mapping arrays. Existing quotas,
record formats and ancestry checks still apply.

- `error.omg`: `StoreError` matching all ten Rust `Error` outcomes.
- `records.omg`: root-prefixed key encoders (`h`, `e`, `t`, `m`, `c`, `k`, `p`, `d`, `y`, `q`, `n`), 56-byte `Head` and 64-byte `Pin` codecs, quota charge/refund accounting (`ROOT_QUOTA = 8 MiB`), and BLAKE3-authenticated inline/chunked manifest validation (`CHUNK_BYTES = 4032`, `INLINE_BYTES = 128`).
- `window.omg`: power-of-two bucket window subdivision and `e -> m -> k` retirement order for bounded-workspace reachability collection.
- `path.omg`: relative hierarchy path parser and segment validator matching `hierarchy.rs::lookup`.
- `store_ops.omg`: shared transactional KV helpers, exact quota tracking, monotonic ID allocation, ancestry verification, child enumeration, and hierarchy entry metadata index maintenance over `cathedral_storage_engine`.
- `store.omg`: public object store operations (`store_head`, `store_within`, `store_list`, `store_entries`, `store_metadata`, `store_set_metadata`, `store_lookup`, `store_filter`, `store_publish`, `store_create_named`, `store_read`, `store_read_pinned`, `store_copy`, `store_copy_named`, `store_copy_tree`, `store_copy_tree_named`, `store_delete`).
- `collection.omg`: persistent root-owned revision pins (`store_pin`, `store_release`) and bounded-workspace windowed reachability collection (`collect_records_within`, `store_collect_within`, `store_collect`, `store_collect_under_pressure`).

## Pure-Omega Copy-on-Write key-value engine

[Source](../../../source/platform/libraries/storage-engine/)

`cathedral_storage_engine` is Cathedral's allocation-free, crash-safe,
dual-superblock Copy-on-Write (CoW) B+tree key-value engine in pure Omega.

### On-disk layout (4096-byte pages)

Every page is 4096 bytes and carries a domain-separated 32-byte BLAKE3 digest
in `[4064..4096]`.

- **Pages 0 and 1 (`superblock.omg`)**: alternating dual superblocks containing
  the volume identity (`[u8; 16]`), strictly monotonic `generation`, `page_count`,
  `root_page`, `record_count`, and a 3,936-byte (31,488-page / 123 MiB) allocation
  bitmap. The [page layout](../../../source/platform/libraries/storage-engine/format/page.omg)
  reserves bytes 128 through 4063 for the map. The first 2,048 bytes
  retain their old meaning. Disks with up to 16,384 pages keep the tail
  zero, as before. Recovery validates both copies, rejects identity or same-generation
  conflicts, and selects the highest intact generation.
- **Leaf pages (`leaf.omg`)**: packed lexicographically sorted `(key, value)`
  entries (`key <= 64 B`). Values up to `256 B` live inline so structural
  object-store records pack densely; larger values reference an overflow chain.
- **Branch pages (`branch.omg`)**: fixed 80-byte separator slots (`<= 48` keys,
  fanout up to 49) supporting trees up to depth 4 (> 15M keys).
- **Overflow pages (`overflow.omg`)**: linked 4040-byte payload pages so every
  4032-byte `database-objects` content chunk occupies exactly one page and
  chunked manifests up to `32 KiB` chain cleanly.

### Lookup and index validation

The [leaf](../../../source/platform/libraries/storage-engine/format/leaf.omg)
and [branch](../../../source/platform/libraries/storage-engine/format/branch.omg)
readers require strictly increasing byte keys within each page. They also
check ordering when a cache has already verified the digest. A shorter
prefix sorts first. A duplicate or a reversal is corrupt, even if the
page was sealed successfully. Lookup uses binary search over fixed-size
branch slots. Equality routes right. A full branch takes at most six
separator comparisons after validation. Packed leaf entries still use a
sequential search.

The [offline verifier](../../tools/storage/volume.md#volume-maintenance)
also checks that separators route records to the correct child across
pages. A single lookup only visits the selected path.

### Crash-safe Copy-on-Write transactions (`engine.omg`)

`begin_write` stages a copy of the committed superblock. Every `put` and
`remove` allocates only pages that are free in *both* the committed and staged
bitmaps, skips entire bytes where their union has no free bits,
writes checksummed replacement pages along the root-to-leaf path, and
never overwrites any page reachable from the committed root. `abort` or power
loss before superblock flush discards uncommitted state with zero log replay.
`commit` bumps `generation`, seals the staged superblock, and writes it to slot
`generation & 1`.

If both slots have valid checksums and the same generation, their
allocation maps, root and record count must agree. A disagreement returns
`Corrupt`. Treating a live page as free would let the next writer overwrite
committed data. A torn slot with an invalid checksum can still fall back
to the other intact slot.

Before freeing each overflow page during replacement or deletion, the
[reclaimer](../../../source/platform/libraries/storage-engine/format/overflow.omg)
checks its staged allocation bit, checksum, kind, payload bounds and next
link. Clearing the bit after validation makes a repeated page detectable.
A failed read, invalid page or excessive chain length stops publication.
The engine restores the staged allocation snapshot and requires reopening
because an uncommitted leaf may already have changed. A capacity failure
can still be retried in the same transaction.

Run the [index](../../../source/platform/libraries/storage-engine/format/index_test.omg),
[recovery](../../../source/platform/libraries/storage-engine/format/recovery_test.omg)
and [transaction](../../../source/platform/libraries/storage-engine/transaction_test.omg)
tests from the repository root.

```sh
omega build --compare-tests --psi-work-budget 1000000000 source/platform/libraries/storage-engine/format/build.omg
omega build --tests --psi-work-budget 1000000000 source/platform/libraries/storage-engine/build.omg
omega build --tests --psi-work-budget 200000000 source/platform/contracts/storage/build.omg
```

The first suite exercises every child of a 48-separator branch, prefix
keys and deliberately resealed duplicates and reversals. It interrupts a simulated 4 KiB publication after each
512-byte sector with the new root at the highest representable page.
It checks both allocation maps, a full disk, a partial final byte and
reuse above the old limit. The [growth test](../../tools/boot/harness.md#grow-the-volume-between-boots)
checks desktop state on both sides of an offline repack. The
second reopens a 16-page byte array while an 8,193-byte replacement is
staged, after abort, and after commit. It also exhausts a five-page
volume during an overflow write, retries with a smaller value and checks
both records after reopening. It also checks that a damaged overflow tail
and a checksummed cycle prevent commit and preserve the previous generation.
The third checks the metadata and directory
row codecs, including exact field limits. These are in-memory recovery
checks. Device write ordering, cache flushes and power loss on physical
media need separate tests.

## Storage volume envelope and byte-region translation

[Source](../../../source/platform/libraries/storage-volume/)


- `error.omg`: `VolumeError` and `InvalidReason` categories.
- `header.omg`: 4096-byte dual-copy BLAKE3-checksummed volume envelope codec
  (`encode`, `seal`, `decode`, `select`, `geometry`).
- `region.omg`: bounded arbitrary-byte-to-sector range validation, aligned
  batch vs read-modify-write step planning, and sticky post-failure retirement.

## Block device boundary

[Source](../../../source/platform/libraries/block-device/)

The module defines the
512-byte sector boundary (`SECTOR`, `OUT_OF_RANGE`, `BlockOutcome`,
`validate_range`, and `Device` trait) with overflow-checked contiguous range
validation and zero implementation imports.

## ATA PIO LBA28 pure driver protocol

[Source](../../../source/platform/drivers/ata-pio/)

- `status.omg`: bounded ATA status classification (`Ready`, `Wait`, `Failed`,
  `Timeout`) and per-operation polling deadlines.
- `identify.omg`: LBA28 + FLUSH CACHE capability checks, byte-swapped 20-byte
  `"CATHEDRAL-LAB-DATA  "` serial verification, and LBA28 sector range bounds.
- `command.omg`: overflow-checked LBA28 register encoding over
  `cathedral_block_device::validate_range` and `DISK_BATCH_SECTORS = 32`.

The runtime settles the selected device with four consecutive 8-bit reads
from the ATA alternate-status port. The dedicated disk read selector returns
the fourth byte, and the driver classifies that settled byte directly instead
of issuing a redundant status read and clock check when the phase is already
ready or failed. Kernels that reject the selector with INVALID_ARGUMENT use
the four scalar reads and return the fourth byte identically. The volume lab
checks grant denial, byte-width results and rejection of adjacent selectors
and writes.

### Deadline sampling

Initial settled-status checks classify at elapsed 0 without reading the clock;
only a `Wait` status anchors the clock and enters the retry loop. Each retry
poll reads the clock before reading the alternate-status register. If the
process loses the CPU after reading BSY, its next poll reads the clock and the
device again before reporting a timeout. Data phases still have a 50-tick
deadline and FLUSH CACHE has 250 ticks. Ready and device-error status keep
their existing precedence.

A matched q35/OVMF test limited the writeback disk to 80 write IOPS.
Both traced providers parked for 56 ticks immediately after a real BSY
sample during final WRITE completion. No disk status or clock value was
fabricated. The old polling order retired storage during the first user's
creation after 16 sectors written and zero flushes. With clock-first
sampling, the request wrote 136 sectors, flushed twice and returned to the
Matrix. All 43 fresh-boot desktop steps passed. The uninstrumented driver
also passed the 43-step fresh and 39-step cold workloads on the ordinary
disk. The host checked the guard sectors of both passing volumes.
