# Transactional engine comparison

This host experiment loads the layout lab's exact byte records into existing database engines to test durable commits, ordered scans, reopen, crashes, and capacity refusal—not to pick Cathedral's production engine or format. Architectural rules live in the [storage proposal](../../../wiki/proposals/0002_dbfs_storage_foundation.md); the guest catalog stays untouched.

Start at [engines.rs](engines.rs): dispatch benchmarks or recovery checks, then run trace build, commits, scans, checkpoint, and reopen. [trace.rs](trace.rs) builds identical records per engine; [adapters.rs](adapters.rs) runs transactions and scans; [backend.rs](backend.rs) instruments redb host I/O; [recovery.rs](recovery.rs) drives child-process crash gates and capacity limits; [run.py](run.py) builds, checks the matrix, and kills/reopens writers (`mod.rs` is wiring only).

Next steps: run the [publication stress lab](stress/README.md) ([stress/stress.rs](stress/stress.rs)) via `python tools/storage-lab/engines/run.py --stress` for contention, version conflicts, write/flush cuts, and reader reuse; run the [volume bootstrap lab](volume/README.md) ([volume/volume.rs](volume/volume.rs)) via `python tools/storage-lab/engines/run.py --volume` for explicit format/open inside a fixed raw image (experimental only).

## Reproduce

From the repository root:

```powershell
python tools/storage-lab/engines/run.py
```

The `engines` feature builds pinned redb 4.4.0 and rusqlite 0.40.2 with bundled libsqlite3-sys 0.38.2 (SQLite 3.53.2; needs a host C compiler). The plain layout runner still needs only BLAKE3; these dependencies live outside `source-rs/`.

Each run creates a new directory under `build/storage-engines/` with DBs, `measurements.csv`, and `context.json` (recording host, compiler, git revision, dirty files, source hashes, SQLite version, and recovery checks), refusing existing output directories and never deleting old DBs. Do not run both lab runners concurrently against the same target directory.

From `tools/storage-lab/`:

```powershell
cargo test --locked --features engines
cargo clippy --locked --features engines --all-targets -- -D warnings
cargo fmt --check
rustfmt --edition 2024 --check engines/engines.rs chunk_tree/chunk_tree.rs
rustfmt --edition 2024 --check engines/stress/stress.rs
rustfmt --edition 2024 --check engines/stress/admission/admission.rs
rustfmt --edition 2024 --check engines/volume/volume.rs
```

## Controlled workloads and engine settings

48 cells cross three engine configs, two layouts (flat, tree-32), two chunk sizes (4 KiB, 16 KiB), and four workloads:

- `tiny`: 4,096 keyed 32-byte values in one transaction (raw-record control without content manifests).
- `single`: one byte changed at offset 512 in a deterministic 10 MiB object.
- `separate`: 64 adjacent one-byte edits in 64 separate transactions.
- `batch`: the same 64 edits in one transaction (one edit matches its original byte but still writes a change event).

The last three match the layout lab's keys (hashed chunks, manifests, tree nodes), committing changed chunks, head, and change event together while retaining all history. Payloads live in the same table as metadata (no external blob store). Each engine's full record set is compared byte-for-byte with the host model before and after reopen, plus an ordered event-prefix scan (not a DBFS query engine).

| Configuration | Settings |
| --- | --- |
| redb | One byte-key/value table, `Durability::Immediate`, 8 MiB cache, 4 KiB pages, private file backend |
| SQLite DELETE | One `WITHOUT ROWID` byte-key/value table, 4 KiB pages, rollback journal, `synchronous=FULL`, 8 MiB cache, mmap off |
| SQLite WAL | Same table/page/cache, WAL with `synchronous=FULL`, auto-checkpoint off, explicit truncating checkpoint |

Effective SQLite pragmas are verified on open, and blocked checkpoints fail the run. redb's backend serializes I/O with a host mutex and calls `File::sync_all` with no interprocess locking (each DB has one owner, and crashed writers are reaped before reopen—not safe for shared DB files).

## What the columns measure

| Columns | Boundary |
| --- | --- |
| `transactions`, `submitted_bytes` | Measured commits and total submitted key/value bytes (including heads/events; excludes init) |
| `before_*`, `after_*` | Main file and summed WAL/SHM/journal logical sizes around measured commits |
| `peak_observed_bytes` | Max sum sampled before/after commits (not intra-transaction peak) |
| `checkpoint_*` | Logical sizes after explicit checkpoint (unused by redb) |
| `commit_us` | Total commit time including durability (excludes trace build and checks) |
| `scan_us` | Ordered event-prefix scan and collection (excludes model compare) |
| `checkpoint_us`, `reopen_us` | Checkpoint and open/init time (excludes verification) |
| `records` | Final table entry count |
| `backend_write_bytes`, `backend_writes`, `backend_syncs` | redb backend writes and syncs during measured commits (`NA` for SQLite) |

Backend write bytes count requested writes (including rewrites) during measured commits, not physical disk I/O. File lengths include reserved/sparse space, not live data or allocated blocks. SQLite DELETE journals can vanish mid-transaction between samples, and WAL size is not total writes; a fair write-amplification comparison would need a SQLite VFS counter.

## Recorded evidence

Windows x86-64 / Rust 1.94.0 run `20261016T171014357222Z` passed all 48 cells and 9 recovery/capacity checks. Representative 4 KiB chunk results:

| redb publication | Submitted bytes | Backend write bytes | Write calls | Syncs |
| --- | ---: | ---: | ---: | ---: |
| Flat, one small edit | 86,181 | 172,352 | 11 | 1 |
| Tree-32, one small edit | 6,555 | 61,760 | 15 | 1 |
| Flat, 64 separate edits | 5,429,449 | 11,505,664 | 842 | 64 |
| Tree-32, 64 separate edits | 413,011 | 3,960,832 | 963 | 64 |
| Flat, one batch of 64 edits | 86,181 | 176,448 | 12 | 1 |
| Tree-32, one batch of 64 edits | 6,555 | 65,856 | 16 | 1 |

Tree-32 cuts backend writes substantially, though engine overhead shrinks the ratio; batching saves both writes and syncs when app atomicity permits. After one tree-32 edit, redb's file was 33,689,600 bytes vs SQLite's 12,386,304 bytes post-checkpoint (12,374,016 + 90,480 WAL/SHM pre-checkpoint); 4,096 tiny records took 1,056,768 bytes in redb vs 249,856 in SQLite (extent sizes only, not a disk-efficiency ranking). Timings come from one warm-cache host with synthetic data and do not justify throughput/latency rankings or prove equal RAM/physical I/O.

## Recovery boundaries

For each config, the runner kills a child writer (skipping destructors) at two points: staged before commit, and after durable commit before ack. A fresh process must recover the exact old or new full state respectively. This tests process death and lost acks—not torn writes, reordered I/O, or power cuts mid-commit.

Capacity tests commit a baseline, cap growth (redb backend limit or SQLite `max_page_count`, which does not cap WAL/journal), verify a 16 MiB update fails cleanly, then reopen without the cap to verify baseline recovery and a small follow-up commit (testing rollback and recovery after lifting a cap, not progress on a full disk). Active snapshots, writer contention, reader pressure, and fixed-cap reuse live in the [stress experiment](stress/README.md); general GC, fragmentation, recovery-time bounds, and near-full workloads remain open.

## Reuse and portability assessment

| Candidate | Why retain it in the study | Main integration boundary |
| --- | --- | --- |
| redb 4.4.0 | Rust transactional B-tree; benchmarked here; experimental `no_std` backend | Allocator, spinlock scheduling, bounded I/O/space, backend durability, API stability |
| SQLite | Mature journal/WAL logic; benchmarked in both modes | C runtime/build and a Cathedral VFS for I/O, locking, and WAL |
| LMDB | Copy-on-write mmap reference; not benchmarked | File mapping, locking, and reader lifetime OS port |
| RocksDB | LSM/compaction reference; not benchmarked | Filesystem, threading, and maintenance budgeting |

The [compile probe](portability/lib.rs) builds redb's `no_std` backend (`experimental-api-5`, no default features) on bare-metal targets from `tools/storage-lab/engines/portability/`:

```powershell
cargo check --locked --target x86_64-unknown-none
cargo check --locked --target aarch64-unknown-none
```

redb requires an allocator, atomic CAS, and abort-on-panic, and uses spinlocks in `no_std` (needing review against Cathedral CPU budgets). Compiling does not supply an allocator, runnable guest, block adapter, or rusqlite portability.

The [stress lab](stress/README.md) adds 150 crash cuts, retained-reader reuse, and contention timings; the [admission experiment](stress/admission/README.md) adds pre-prep reservations, transaction caps, and alternating producers. redb remains a candidate for further testing, not a final choice; moving blobs outside the engine would require proving publish-before-reference and orphan recovery.

Primary sources and dependency origins:

- [redb 4.4.0 backend contract](https://docs.rs/redb/4.4.0/redb/trait.StorageBackend.html) and [builder](https://docs.rs/redb/4.4.0/redb/struct.Builder.html).
- redb source commit: [design](https://github.com/cberner/redb/blob/7061f7e60d4573311c0636e161d417b93e9fd2b1/docs/design.md), [`no_std` requirements](https://github.com/cberner/redb/blob/7061f7e60d4573311c0636e161d417b93e9fd2b1/README.md#no_std), [synchronization](https://github.com/cberner/redb/blob/7061f7e60d4573311c0636e161d417b93e9fd2b1/src/sync.rs).
- [SQLite atomic commit](https://www.sqlite.org/atomiccommit.html), [WAL](https://www.sqlite.org/wal.html), and [VFS](https://www.sqlite.org/vfs.html).
- [LMDB API](https://github.com/LMDB/lmdb/blob/mdb.master/libraries/liblmdb/lmdb.h) and [RocksDB overview](https://github.com/facebook/rocksdb/wiki/RocksDB-Overview).

This tool links upstream crates directly (redb: MIT OR Apache-2.0; rusqlite: MIT; exact versions/hashes in the lockfiles) and resolves no open owner questions on isolation, retention, authority, or deduplication.
