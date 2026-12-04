# Bounded publication admission

This host experiment reserves request capacity before preparing payloads and keeps it charged through publication. Start at [admission.rs](admission.rs): create a budget, queue, and database, verify oversized rejection, run competing producers, check final accounting, and verify reopened data. Descend into [budget.rs](budget.rs) for reservation/release, [queue.rs](queue.rs) for ready dispatch, [workload.rs](workload.rs) for preparation, commits, and metrics, and [tests.rs](tests.rs) for boundary and fault tests (`mod.rs` is wiring only).

Run with the [stress suite](../README.md):

```powershell
python tools/storage-lab/engines/run.py --stress
```

This adds `admission.csv`, `admission-summary.csv`, and three fresh databases to the timestamped artifact directory, and hashes this folder. From `tools/storage-lab/`, run `cargo test --locked --features engines` and format-check with `rustfmt --edition 2024 --check engines/stress/admission/admission.rs`.

## Charge and ownership

Each transaction reserves its declared payload bytes plus **256 bytes per object** (an experimental accounting unit, not measured heap overhead). Both object-count and byte caps apply, including for empty payloads, with overflow-checked addition. Lab limits (not OS limits):

| Limit | Setting |
| --- | ---: |
| Total in-flight charge | 512 KiB |
| Charge per assigned producer | 256 KiB |
| Total in-flight requests | 16 |
| Requests per assigned producer | 8 |
| Charge per atomic transaction | 128 KiB |
| Objects per atomic transaction | 8 |

In-flight means **preparing + queued + active**, not queued alone. Both producers wait for a reservation before allocating or hashing. Each request owns immutable prepared bytes plus its reservation. Validation checks actual lengths and counts against the reservation, and a queue accepts reservations only from its own budget. Dequeue hands ownership to the publisher without freeing charge; payload buffers drop before the reservation returns.

Reservations return on completion, conflict refusal, preparation error, queue refusal/cancellation, and engine error. Closing stops new reservations, wakes waiters, and drops queued items while active requests hold their charge until dropped. Wait timeouts are 30 seconds and never abort an already-running commit.

The 4 MiB atomic import fails from its length descriptors before allocating or hashing, without altering the database or silently splitting into smaller transactions. The bulk producer explicitly sends independent 64 KiB objects instead; larger atomic imports would need their own funded path or explicit refusal.

This budget bounds logical payload size and count—not RSS, vector slack, fragmentation, stacks, caches, database pages, or disk space. Lab producers are trusted to allocate what they declare; a real guest service must validate, copy, or map untrusted input against real backing budgets up front. This is not a new kernel quota mechanism.

## Dispatch and authority

Each of the two producers has a FIFO ready queue. When both are nonempty, the publisher alternates; when one is empty, the other runs without waiting. A ready producer therefore waits behind at most one turn from the other producer (its own earlier FIFO requests can still queue ahead).

This gives request-count fairness, not equal CPU, I/O bytes, latency, or interactive priority. Committing transactions are non-preemptible, and the transaction cap bounds logical payload size rather than I/O amplification or worst-case runtime. Three 64 KiB bulk requests fill the producer byte cap; eight 4 KiB requests fill the interactive count cap.

Producer IDs are experiment labels, not priority claims. A real service must bind budgets to authenticated capability/account ownership and cap identity count so apps cannot mint extra producers to bypass isolation. No distribution priority or matrix sponsorship policy is chosen here.

## Evidence and metrics

Eight tests verify transaction limits, overflow, empty/many objects, global and per-producer byte/count caps, active lifetimes, alternation, mismatched payloads/budgets, cancel/shutdown, preparation panic, stale revisions, and engine I/O errors. The wider suite keeps publication, crash, and reclamation checks.

Each of three host trials commits 64 interactive replacements and 64 independent bulk objects while pinning an initial read transaction, rechecking it afterward, and verifying every final object on reopen. Unlike the older FIFO contention run, this phase does not poll fresh snapshots on a separate reader thread, so timings are not a direct queue-policy comparison.

`admission.csv` logs producer, object count, charged bytes, and intervals:

- `admission_us`: request start until reservation granted (including wait).
- `preparation_us`: reservation granted until ready-queue insert (fixture build, hashing, validation, queue lock).
- `queue_us`: ready-queue insert until dequeue.
- `writer_wait_us`, `writer_held_us`: writer lock wait and publication time.
- `latency_us`: request start through durable commit, including admission wait.

The summary reports nearest-rank p50/p95/p99 latency, p99 admission/queue delay, max writer occupancy, total and per-producer peak charges/counts, and final accounting. At 64 samples, p99 equals the maximum, not a production tail estimate; latency deliberately includes admission wait instead of hiding backpressure.

Recorded run `20261016T184924232962Z` (Windows x86-64, Rust 1.94.0):

| Trial | Small-request p99 | Bulk-request p99 | Peak total charge | Peak requests | Final charge/count |
| --- | ---: | ---: | ---: | ---: | --- |
| 0 | 23.421 ms | 13.734 ms | 232,192 bytes | 11 | 0 / 0 |
| 1 | 26.370 ms | 16.377 ms | 232,192 bytes | 11 | 0 / 0 |
| 2 | 25.051 ms | 15.050 ms | 232,192 bytes | 11 | 0 / 0 |

Each trial peaked at 34,816 bytes / 8 requests for interactive work and 197,376 bytes / 3 requests for bulk across all 384 commits. These timings check bounds and alternation without claiming a speedup: interactive requests can queue behind seven of their own, while bulk has three queued and gets alternating turns.

Next: measure responsiveness under controlled arrival rates and producer windows, define fairness/authority rules for any priority policy, and handle engine caches, reader pins, maintenance space, and external blob durability separately.
