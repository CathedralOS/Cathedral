# Chapter 01: Transactions & Consistency

> Callers name expected revisions and desired changes. The storage service commits the batch together or not at all.

## Accepted scope

The [atomic batch contract](../../spec/storage/atomic_batches.md) defines the accepted
transaction API: N explicit revision checks and M writes inside one storage service.
This is ordinary service logic, not an Omega language feature or a kernel-wide
coordinator. The [storage foundation proposal](../../proposals/0002_dbfs_storage_foundation.md)
tracks candidate engines and open experiments; current bounded transactions do not
yet cover the full public batch API.

The motivating case is a multi-file edit: an editor reads a declaration and its
callers, builds new bytes for both, and asks to swap both files only if neither
changed. Another case checks several input files and publishes one derived output.
The storage service never needs to understand the language or app rule behind the batch.

## Explicit prerequisites, not inferred constraints

Callers declare which observed revisions must still hold. The service verifies those
exact revisions—including read-only prerequisites—and locks validation to publication
so no conflicting write slips between them. Normal storage validity and capability
checks still apply.

This beats separate single-file swaps: the first write cannot land while a later one
conflicts and leaves half an edit on disk. It does not track all reads automatically
or keep arbitrary queries valid; checking every file a search returned will not catch
a newly created matching file. We defer query-aware serializability until a real
caller needs it and its conflict rules are chosen.

Copy-on-write, immutable storage, and snapshot reads do not give that isolation. A
local borrow does not block other authorized clients either.

## Preparation and bounded commit

Callers prepare batches optimistically without holding transaction-wide locks. Before
publishing, the service validates a frozen request copy, stages payloads, and reserves
needed space. Mutable shared buffers cannot let a caller alter a request after
validation.

Caller budgets do not isolate shared commit work. Admission must cover validation
cost, commit resources, retained versions, and impact on other users. The service may
reject an oversized or underfunded batch, never silently split it. Slow preparation
often conflicts, yet unchanged inputs can leave a huge batch valid—so conflict is not
a resource bound.

One storage service can commit across multiple authorized realms without granting
cross-realm authority or running two-phase commit. Mutating RAM, returning from a
function, or stepping a machine is not a durable commit. Bytes must reach durable
storage before committed references point to them, and reclamation must keep retained
versions and active readers alive. Engine layout, locking, and crash recovery stay
implementation choices within these rules.

## Failure and recovery

A conflict or pre-commit refusal leaves all target objects unchanged; the caller
chooses whether to reread and retry. A lost reply or uncertain commit error is
different, because the commit may have succeeded. Request IDs and authorized outcome
lookup separate an uncertain commit from a refusal, backed by bounded, funded
retention. Never blindly resubmit a batch or silently rebase it onto newer revisions.

Under the [change-watch contract](../../spec/storage/change_watches.md), durable
capture commits required events with the mutations. The service reserves capture space
before committing and delivers records asynchronously afterward. Recovery preserves
committed changes even if delivery never ran; aborted batches emit no events.
Live-only watches use caller-funded buffers with explicit overflow. Neither mechanism
requires keeping old file bytes.

## Boundaries and deferred work

- Query-aware serializability and implicit read tracking do not block explicit
  batches. Open a new owner question only when a real caller hits an undecided rule.
- Other services, external side effects, and kernel authority changes sit outside
  this storage transaction. Cathedral defines no universal commit/abort protocol or
  distributed transaction manager.
- [Installation and activation](../../spec/execution/updates.md) stay separate:
  publishing installed files atomically does not atomically migrate live programs.
- Replication merges and CRDTs require structured data and their own rules; they do
  not auto-merge arbitrary file bytes.
- Outboxes and compensation can help future cross-service workflows, but they cannot
  undo an external effect or guarantee exactly-once delivery.

## Implementation path

The [batch outcome](../../../TASKS_RUST.md#explicit-atomic-storage-batches) tracks
finishing the service/client API, error paths, admission checks, and crash recovery.
Build on the existing object engine and protocol boundary rather than adding an
OS-wide transaction framework. This chapter picks no storage engine, numeric request
limit, or new source syntax.
