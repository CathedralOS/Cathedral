# Explicit atomic storage batches

| Field | Value |
| --- | --- |
| Contract status | Current |
| Specification coverage | Partial |
| Implementation coverage | None |
| Last reviewed | 2026-10-25 |

## Scope and ownership

A caller may submit N explicit revision prerequisites and M storage mutations as
one transaction. The storage service checks every prerequisite and publishes
either all M mutations together or none. N and M need not match: prerequisites
can name input files that the batch does not modify. The storage service never
infers application invariants from file contents or merges bytes to resolve
conflicts.

This contract applies within one storage service's transaction domain.
Authorized objects may span realms inside that domain while realm boundaries
still enforce authority. It does not coordinate independent services, kernel
capability tables, or external effects, and requires no new Omega syntax or
kernel transaction manager.

## Caller-supplied request

Each request lists stable object references with expected revisions, the desired
mutations and payloads, and a request identity for outcome reconciliation. For
example (protocol illustration, not source syntax):

```text
preconditions:
    api.omg  at revision 12
    main.omg at revision 8
changes:
    replace api.omg with prepared declaration changes
    replace main.omg with prepared caller changes
```

Another request may check several source revisions and publish a single output.
Only listed revisions act as prerequisites. Standard mutation validity and
authority checks still run; omitting a prerequisite grants neither authority nor
permission to break the storage service's structural rules.

Revision checks match the exact object incarnation and observed state covered by
that revision. Reused object slots or changing and restoring bytes must not
satisfy an old expected revision. A content hash alone does not prove unchanged
hierarchy, metadata, or authority. Token encoding is engineering work; the API
must state what each revision covers.

Callers need observation rights for prerequisites and mutation rights for
changes. Observation never grants write authority, and a revision token is not a
capability. Checking a hidden object's revision must not reveal whether it
exists or what it holds. The service validates authority against publication
under its grant and revocation rules; staging does not permanently authorize a
later commit.

Request lists may come from stack, heap, or other caller-owned memory. The
service must consume a stable validated request and stable payloads so a hostile
shared-memory writer cannot alter prerequisites or mutations after validation.
Copying, sealing, or enforced ownership transfer provides that stability;
borrowing an untrusted mutable buffer without enforcement does not.

## Preparation, admission and commit

Callers compute optimistically without holding transaction-wide locks. The
service can validate, stage bytes, and reserve resources incrementally before
publication. Slow preparation risks stale prerequisites and never justifies
blocking other writers indefinitely.

Callers fund requests and the service admits them under explicit bounds on
request size, validation and commit work, retained storage, and interference
with other clients. Scheduling another task does not free a lock, storage
bandwidth, or a version pin. The service may reject underfunded, out-of-capacity,
or oversized batches before mutating anything, and must never split one batch
into partial commits. No universal numeric cap is set here, but admitted bounds
must be explicit.

The service coordinates final prerequisite checks and publication against
competing mutations so no write slips between a passing check and its commit.
Any mismatch refuses the whole batch. On success, all requested changes publish
as one commit, with durable backing written before references commit. Crash
recovery must never expose a partial batch. Staging may leave private
reclaimable data, never partially published changes.

Readers making separate calls can straddle a commit; atomic publication does not
promise a snapshot across independent reads. It guarantees an indivisible
mutation, not automatic tracking of an application's read history.

Required [durable change events](change_watches.md) belong to that same storage
commit, and capture reservations and policy checks count toward its admission.
Neither returning to the caller nor writing RAM substitutes for durable
publication. Locking, validation indexes, recovery format, and batching remain
engineering choices.

## Outcomes and retry

A confirmed conflict or pre-commit admission refusal means none of the mutations
committed. The caller chooses whether to reread, recompute, and retry; the
service must never silently rebase the batch onto newer input versions.

A lost reply or uncertain commit error is not a confirmed refusal. The batch may
already have committed. The service provides a request identity and an
authorized reconciliation check tied to that exact request, durable across
recovery within its admitted lifetime. Reusing an identity for different
contents must never return an earlier success for new mutations. The service
must never report an unknown outcome as definitely uncommitted, and blind retry
is not the recovery protocol. Callers fund outcome records, and the service
states their retention lifetime rather than promising infinite deduplication
history.

## Deliberately outside this decision

This contract provides no implicit read-set capture, query or predicate conflict
tracking, or general serializability for arbitrary application logic. Checking
revisions of every file a query returned does not prove the query would return
no additional files. Applications need an explicit prerequisite covering that
dependency or must not claim batch protection. General query-aware transactions
require a concrete customer and a separate contract, not a silent strengthening
of this interface. Distributed commit and automatic CRDT conflict resolution are
also excluded.

## Implementation boundary

The [object library](../../../source-rs/platform/libraries/database-objects/README.md)
provides revision checks and bounded engine transactions, and the
[storage service](../../../source-rs/platform/services/storage/README.md) exposes
individual operations. Those building blocks do not deliver the public
N-prerequisite/M-mutation contract or durable request reconciliation. The
[atomic batch outcome](../../../TASKS_RUST.md#explicit-atomic-storage-batches)
tracks remaining end-to-end acceptance. This ratification changes no runtime
code.
