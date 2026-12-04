# Object-rooted change watches and durable capture

| Field | Value |
| --- | --- |
| Contract status | Current |
| Specification coverage | Partial |
| Implementation coverage | None |
| Last reviewed | 2026-10-25 |

## Ownership and scope

The storage service owns watch registration, hierarchy matching, event
production, and durable capture. The kernel supplies ordinary mapping, funding,
and [notification](../execution/notifications.md) mechanisms, not filesystem
event queues, hierarchy traversal, summaries, or audit history. These are
service and library contracts, not new Omega language primitives.

The service offers two delivery guarantees: live observation into caller-funded
memory, and optional durable capture tied to storage commits. Neither promises
unlimited retention. Durable change records do not retain historical file
contents, audit reads, or act as a general replication protocol.

## Object identity and authorized views

A watch binds to an authorized logical object instance with an explicit direct
or recursive scope, never to a path string. Replacing an entry at the old path
does not retarget the watch. Independent copies have separate watch identities
even when they share immutable backing. This needs no public persisted GUID
scheme and preserves the [path and copy contract](realms_and_objects.md).

Each granted realm is a rooted view: `/` exposes no enclosing parent, global
root, owner, or outside path. Moving the watched root itself emits no event in
that watch for the outer move. Parenting and names belong to parent-child edges,
not an implicitly readable parent field on the child. The service may keep
private reverse links internally for matching without exposing them.

A recursive watch observes authorized changes to descendants. The service
compares the hierarchy before and after each committed mutation: leaving the
view is a removal, entering is an addition, and a watcher authorized for both
may see a move. Outside sources and destinations are never disclosed. Moving a
subtree emits one subtree-scoped hierarchy event rather than synthetic moves for
every descendant, and a watch rooted on that subtree continues unchanged.

Observation rights grant no mutation, backpressure, or broader enumeration
rights. Revocation stops new disclosure and access to service-held history under
that grant; it cannot erase records already delivered. Object numbers, cursors,
buffer addresses, and process IDs alone grant no authority.

## Committed events and initial enumeration

The full feed reports committed content, object-metadata, and hierarchy-entry
changes within scope. Each record identifies affected objects or entries, the
authorized before/after relationship or change flags, commit grouping, and a
stable event ID. Deleted-object records stay meaningful without dereferencing
deleted storage. Content changes report a change or revision, not a byte diff or
preserved old bytes.

Multiple writes in one transaction may collapse into one committed change per
object; separate commits stay separate. Failed writes and ordinary reads emit no
events. Ordering follows the relevant commit scope, not a machine-wide total
order. Cursors are scoped opaque positions that must not leak other realms'
activity through global counts.

Registration fixes an exact starting commit boundary. Pairing an authorized
consistent enumeration with that starting position lets an indexer scan existing
state and follow later changes with no gap; the same rule applies when scanning
an arriving subtree. A consistent view does not copy file bytes; retained
enumeration state must be funded and stay valid for its declared lifetime. An
ordinary object reference does not freeze that view.

Applications or libraries may summarize the full feed into per-object changes
combining content, metadata, and hierarchy flags. That summary is lossy and must
not claim to hold every intervening event; lossless compression is separate.
Adding another watcher does not change the service's architecture, and the
service need not offer summary queries.

## Live delivery and bounded storage

Each registration binds an owner and incarnation, object scope and authority, a
validated shared-buffer grant, notification right, producer position, and
overflow policy. The backing's validated size and queue layout fix delivery
capacity; a peer-written header cannot claim extra space. Producer and consumer
writable regions stay separate, and the service validates hostile counters,
lengths, and acknowledgements. Closing a watch retires or cancels in-flight
writes before reclaiming its backing.

The service writes self-contained records directly into caller-funded shared
rings. Ordinary watches need no central retained event arena or handle queues
that silently hold service-owned history. Multiple watchers may receive copies
of the same metadata. Consumers handle draining, summaries, and extra storage;
the service still funds registration and bounded transaction staging and
reservations.

Watch lookup may use object-indexed registrations and private ancestor links. On
each mutation, the service walks relevant old and new ancestry and delivers to
matching watchers without scanning every registration or expanding subtree moves
into every descendant. Exact arenas, indexes, and queue formats are
implementation choices over the [shared-memory IPC boundary](../communication/ipc.md).

By default, live overflow stops capture and sets a persistent gap/overflow
status instead of silently overwriting unread events. That status must stay
observable even when no event slot remains. Resuming after a gap requires
explicit resynchronization rather than presenting later records as complete
history. A notification is only a wake hint, not proof that the consumer read
the records.

Lossless backpressure requires explicit authority to refuse or delay affected
mutations, with capacity reserved before commit; observation rights alone cannot
stall writers. No finite buffer promises an unbounded unattended watch. Freeing
a RAM slot, processing an event, and acknowledging durable retention are
separate operations.

## Durable capture and recovery

Durable subscriptions and mandatory audit policies also store committed events
in service-managed persistent storage. Each storage transaction commits the
mutation, its required change-event data, and the commit decision together,
reserving capture capacity before commit. Aborted transactions never emit change
events. After a crash between commit and delivery, committed events must remain
replayable.

This builds on engine crash recovery: the service may retain descriptive
transaction records or store compact event records transactionally beside
ordinary data. The WAL is a recovery mechanism; the authorized committed change
feed is the consumer contract. Baseline crash recovery stays on with no
watchers, while extra event capture and retention run only when a watch or
policy requires them.

Persistent history uses ordinary allocated storage and grows like other stored
data within its funded budget and free space. No fixed audit partition, separate
database, or kernel-wide mega-log is required. Delivery-ring pages fund RAM
delivery, not disk retention. The service must budget for retained records,
recovery, and reclamation headroom so no reader or subscription can silently hold
uncharged, unlimited storage.

The service commits each registration or policy and its starting position before
returning success. It orders registration, cancellation, and authority changes
with mutations so capture and disclosure boundaries stay exact. Durable policy,
subscription state, and acknowledged positions survive restarts. Collector
disconnect is not cancellation. The service may redeliver events with stable IDs
for deduplication; it does not promise exactly-once application processing.

Collectors persist what they need before acknowledging. Acknowledgement releases
eligible replay obligations without waiving an administrator's audit retention
period. A full delivery ring need not block mutations while persistent capture
has reserved capacity. If guaranteed persistent capture runs out of funding,
covered mutations refuse or wait under the authorized policy. The service must
never silently disable auditing or drop promised history. Explicit retention
limits and cancellation govern when history becomes reclaimable.

Preparation and delivery may run concurrently while commit ordering and capture
reservation stay coordinated, including with group commit. One logical producer
per ring is enough initially; neither lock-free queues nor a global serial
application callback is required. Post-commit delivery cannot replace atomic
durable capture.

## Always-on audit policy

An authorized administrator can store a mandatory capture policy in protected
system-realm configuration. The storage service loads and enforces it before
admitting covered mutations. A missing or unreadable required policy never
disables auditing. A collector may start later with no capture gap, and ordinary
applications cannot cancel the policy. Provisioning the policy before issuing
write grants also works, though earlier setup falls outside that guarantee
unless covered separately.

Policy changes require control authority and record transactionally. Audit
maintenance and delivery must not recursively audit their own internal writes;
authorized history deletion and policy edits remain explicit administrative
events. This guarantee covers mutations mediated by the storage service under
its trusted backing assumptions, not bypasses by a raw-device writer or a
compromised service.

## Implementation boundary

The [object storage service](../../../source-rs/platform/services/storage/README.md)
and [object library](../../../source-rs/platform/libraries/database-objects/README.md)
supply the starting transaction and hierarchy mechanisms, not this watch
contract. Existing shared-buffer and notification proofs do not implement
watches either. Remaining acceptance lives in the
[watch outcome](../../../TASKS_RUST.md#object-rooted-watches-and-durable-capture).

Wire format, queue layout, log segmentation, and indexing are engineering work.
[Explicit atomic batches](atomic_batches.md) define revision prerequisites and
all-or-nothing mutations within one service domain, not general query-aware
isolation. [Deletion and erasure](deletion_and_erasure.md) separately defines
reference-scoped retention policies and does not waive audit retention. Aliases
and cross-realm key design stay outside this contract. Raise new semantic or
trust gaps through [owner questions](../../../OWNER_QUESTIONS.md) instead of
silently weakening this contract.
