# Publication, contention and recovery lab

This redb-only host experiment tests performance and crash limits before guest integration. Start at [stress.rs](stress.rs): check version conflicts, run competing writers, enforce [publication admission](admission/README.md), inject write/flush cuts, and test reader pressure and space reuse. The [parent comparison](../README.md) documents engine choice and dependency origins; neither lab defines a production DBFS format or API.

Run from the repository root:

```powershell
python tools/storage-lab/engines/run.py --stress
```

The runner builds with locked dependencies into a new timestamped directory under `build/storage-stress/`, checks CSV coverage, and saves source hashes, environment metadata, and `checks.txt` without overwriting prior runs. Do not rebuild the same executable concurrently with different features. Run tests and lint in `tools/storage-lab/`, and format-check `engines/stress/stress.rs` directly because `include!` hides it from `cargo fmt`.

## Preparation and publication

[publication.rs](publication.rs) implements a minimal record schema: object ID -> revision/digest head, digest -> payload, and object/revision -> change event. Prepared requests own immutable bytes and a precomputed BLAKE3 digest calculated before acquiring the writer. One immediate-durability transaction checks all expected revisions and writes payloads, heads, and events (payload writes still happen under the writer lock; there is no external blob store).

Two barrier-synced threads propose the same expected revision and verify exactly one commits cleanly; a second test puts a conflict late in a multi-object batch and verifies full rollback. This prevents lost updates on explicitly checked objects, not general read-set, range, or cross-service isolation.

Normal mode keeps immutable history; a separate retirement mode deletes the prior payload and event inside the same commit (single unique-payload objects only—not shared-content GC, subscriber retention, or a production history rule).

## Competing workloads

[contention.rs](contention.rs) runs two preparing producers, one publisher, and one concurrent reader on a real file. The queue holds eight messages, each producer may hold one blocked request, and the publisher holds one active request (production needs an explicit byte budget too).

- Interactive producer: 64 sequential 4 KiB updates to one object.
- Bulk producer: 64 distinct 64 KiB objects (4 MiB total), run once as a single atomic transaction and once as 64 separate transactions.
- Reader: polls its initial pinned snapshot and fresh snapshots every 1 ms, verifying hashes, events, and monotonic revisions (correctness check, not a throughput benchmark).
- Reopen: verifies the final interactive object and all 64 imported objects.

Using one publisher concentrates contention in the queue without proving parallel writers or fairness; old history stays retained in both modes.

`contention.csv` columns:

| Metric | Meaning |
| --- | --- |
| `preparation_us` | Building owned buffers and hashing before enqueue |
| `queue_us` | Enqueue attempt to dequeue, including backpressure wait |
| `writer_wait_us` | Waiting for the engine writer lock |
| `writer_held_us` | Transaction setup, validation, writes, and durable commit |
| `latency_us` | Preparation start through durable commit, including queueing |

`contention-summary.csv` reports nearest-rank percentiles, sample counts, max writer time, reader checks, and file sizes. With 64 samples, p99 is the max (and for one bulk request, every percentile is that single sample)—diagnostic data, not a production tail estimate.

Recorded Windows x86-64 / Rust 1.94.0 run `20261016T183811622594Z`:

| Bulk transaction size | Small-write p50 | Small-write p95 | Small-write p99 | Maximum bulk writer occupancy |
| --- | ---: | ---: | ---: | ---: |
| 64 objects / 4 MiB | 7.770 ms | 25.372 ms | 29.466 ms | 17.648 ms |
| 1 object / 64 KiB | 10.602 ms | 18.131 ms | 18.712 ms | 7.538 ms |

Smaller transactions lowered p99 and max writer occupancy but raised p50 and commit count; atomicity changes are always explicit, never silently split. Host scheduling and OS flush behavior affect all timings; no throughput rank or latency gate is claimed.

## Simulated failures

[device.rs](device.rs) maintains separate volatile and durable byte images: reads hit volatile state, a successful sync copies volatile state to durable, a power cut freezes further writes/syncs before destructors run, and reopen starts from a fresh copy of the durable image. Unit tests check barrier preservation, partial persistence, capacity errors, and unflushed data loss.

[faults.rs](faults.rs) logs every mutating backend call in a 4 KiB or 2 MiB update (retaining or retiring old records), then replays from the baseline with a cut at every write, resize, and sync:

- `Before`: fail before the call, dropping earlier unflushed writes.
- `Partial`: persist half the current write (or half the volatile file on sync) and fail (no partial resize).
- `After`: persist that call (an isolated write may persist without earlier unflushed writes; a completed sync persists all) and return an error.

Completed barriers never roll back, growth zeroes new bytes, and capacity checks run before writes. This is a deterministic byte model, not a disk-cache, sector-atomicity, or host-OOM simulator.

The recorded run passed **150 cuts** (138 old, 12 new) plus four post-commit volatile-loss drops. Every reopened table matched either the complete old or complete new state with valid heads, hashes, and events, and every acknowledged commit recovered new (while failed calls may still recover new if durable). Coverage is bounded to two sizes, single updates, and three cut types—not arbitrary sector reorderings, bit rot, recovery faults, or flush lies.

## Reader pressure and reclamation

[reclamation.rs](reclamation.rs) runs 17 retiring 256 KiB updates with and without a pinned old reader. Without a reader, the file reached 2,109,440 bytes; with the pinned reader intact under snapshot isolation, it grew to 16,846,848 bytes (including engine reserve and metadata).

After dropping the reader, the test caps the device at 16,846,848 bytes and completes **289 more replacements** (>4x the cap in total payload) without reopening, raising the cap, or compacting; the logical extent drops to 4,861,952 bytes. An oversized write then fails on capacity, and a simulated reboot keeps the cap, recovers cleanly, and accepts another normal write. This proves space reuse for a finite workload—not progress at arbitrary fullness, bounded GC latency, or reader-eviction policy.

## Design consequences and next evidence

Keep preparation outside the writer lock, check expected versions at commit, make batching explicit, cap both bytes and request counts, measure queueing separately, fund reader retention, and expose reclamation progress. The [admission experiment](admission/README.md) now reserves bytes and counts before preparation, caps atomic commits, and alternates ready producers, though bulk payloads still copy under the writer lock.

Next: test controlled arrival rates, producer windows, longer histories, and recovery faults. Moving blobs outside the engine could shorten writer holds but adds ordering, orphan-recovery, and accounting boundaries that need proof first. [Existing owner questions](../../../../OWNER_QUESTIONS.md#dbfs-history-and-durable-subscriber-limits) still own retention and isolation rules; these experiments do not change the guest storage provider.
