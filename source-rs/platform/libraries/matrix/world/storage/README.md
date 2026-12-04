# Matrix storage delegation

Start at [storage.rs](storage.rs) for exclusive source assignment, connection checks,
local binding revisions, and scopes.
[The parent adapter](../../../../../distribution/matrix/service/parent/storage/storage.rs)
enforces those rules and forwards the [object protocol](../../../../contracts/storage.rs)
through the same matrix binary at every level;
[pending.rs](../../../../../distribution/matrix/service/parent/storage/pending.rs)
resumes each child call from the service loop. Only the root adapter holds provider
links. Kernel IPC carries messages without implementing object operations or namespaces.

A realm is an attenuated view of the object store—a subtree reached through a binding—and
a matrix is a program that attenuates it. A matrix becomes the storage root by receiving
provider links (its first two links are the provider's two private roots), not by a flag.
Owner-only `STORAGE_GRANT` assigns a source to a live child connection with an optional
scope object whose subtree bounds everything the child can touch (scope 0 passes the
matrix's whole source). Only one child at a time may hold a whole-source grant; narrowed
subtree grants can coexist. Nested matrices can re-delegate their inherited source whole
or further narrowed. The root can pair these links with the four-endpoint display/input
setup (as in the desktop), or run storage-only (as in the storage fixture).

The [demand-driven storage rule](../../../../../../wiki/spec/execution/components_and_matrices.md#storage-access-is-demand-driven)
keeps containment proofs lazy. Installing a grant never sends a parent HEAD through the
child's binding because the child may never touch storage; proof requests run only on
real child calls, while parent calls use the parent's own binding.

A child queries its local binding revision and realm via `STORAGE_INFO` (the granted
scope, or the matrix's inherited realm if scope was 0). The child lists and creates under
that object and sees nothing beside it. Each data call packs the revision in the upper 48
bits and `STORAGE_BASE + operation` in the lower 16 bits, keeping the other seven words
in object-protocol layout. Every matrix checks the connection and revision, stamps its
binding's scope into the first empty scope word, and swaps in its own upstream revision.
The provider verifies every stamp so a child cannot widen access by filling scope words.
When both scope words are full, the matrix proves containment before forwarding: it sends
HEAD for the innermost scope restricted by the remaining scope and its own grant, folds
the scopes only on success, and rechecks the child's connection and revision before
sending the original call. Each binding caches up to four confirmed proofs on its live
upstream stream. Repeated calls still go to the provider with the innermost scope—nothing
caches data, object existence, or operation rights. Immutable parents and non-reused IDs
keep proofs valid across calls (deletion only causes later refusals; future moves or
aliases would need to revisit this). Nested proofs reuse the same forwarding path, so
packet width no longer caps depth. No child can pick a provider root, sibling, ancestor,
or global process. Separate provider roots have independent object-ID spaces; subtrees in
one source share its space. Revisions never reveal sibling activity.

Subtrees are created with ordinary store calls: an empty object is a container, and a
subtree copy clones it with all descendants. The matrix adds no special operation; the
owner grants an object ID, and the provider enforces what it reaches.

Matrices also launch programs from their realms. Owner-only `RUN_OBJECT` reads an object
via HEAD then BULK on the matrix's own binding (using the same pending-exchange path),
loads the sealed reply as child code, and grants the child that object's subtree. A
program's data lives under its code, and the provider makes each realm root read-only to
its holder so programs cannot overwrite or delete their own code. The root adapter reads
from its first provider root. Subtree grants can coexist with other grants because the
provider confines them and the owner already holds the whole source.

Children can launch siblings too. The owner configures a target slot with `LAUNCH_POLICY`
(budget, surface limit, descendant count) and `LAUNCH_PLACE` (geometry). A child's
`LAUNCH` names an object in its realm: the matrix reads it through the child's stamped
binding (so a child can run only what it can see) and starts it in the open slot with the
standing policy and that object's subtree. `CLOSE` asks the matrix to stop that sibling:
the matrix sends `LOSS` on the sibling's control link first and stops it only on a clean
reply. The owner reads a slot's source and scope via `STORAGE_BINDING` to restore the
exact binding after provider replacement.

Successful child `LAUNCH` replies return a local receipt in word 2. `LAUNCH_STATUS`
reports only that endpoint's latest launch: RUNNING, EXITED (status 0), FAILED (fault or
nonzero), or STOPPED (cancelled). The [receipt ledger](../launches.rs) ties each receipt
to the caller's connection instance and kernel child handle with per-caller counters,
exposing no PID, fault address, sibling state, or later slot occupant. A new launch
replaces the receipt; caller disconnect clears it. Failed admission or placement issues
no receipt and cleans up the child. Headless policies may omit placement.

[Child lifecycle](../../../../../distribution/matrix/service/children/lifecycle.rs)
captures the kernel exit outcome before tearing down connections and funding, then wakes
the observer. A failed control send/receive alone does not prove exit: the matrix polls a
nonblocking task wait, saving any terminal outcome for cleanup, and otherwise answers
CLOSE and probes with BUSY. Missing consent never kills a live child; owner STOP and
delegated `TERMINATE_TASK` are separate rights (see
[task management](../../../../../distribution/matrix/CHARTER.md#delegated-task-management)).
Pending close/survey replies can race owner STOP or exit without leaking slots or
double-collecting, and disconnects seen mid-reply carry into cleanup.

Each data request puts an absolute deadline in word 7. Clients grant `EXCHANGE_TICKS`
end to end; hops keep or shorten it (including for containment proofs), and the root caps
provider calls at `STORAGE_DEADLINE_TICKS`. Nesting never extends deadlines. Legacy
callers may pass 0 to use the first adapter's default. Program loading uses its own
multi-read workflow. A timed-out transport is retired because late replies carry no
correlation ID.

Sealed attachments travel both ways: publications arrive on the child's catalog stream,
forward upstream, and drop once the next hop holds them; bulk reads return the same way,
and a child lacking reader funding gets a provider refusal instead of a dropped reply.
Each hop's brief hold charges its reader budget, so matrices get more reader pages than
their retained images need.

Every store call is atomic at the provider, so revocation leaves nothing staged upstream—
stale bindings just stop working. Exit, fault, and cancellation use the same path.
Changing an inherited binding clears descendant grants, and regranting an ancestor never
auto-restores descendants. Every hop rechecks revisions, even for in-flight calls.
Reconnecting requires fresh grants, and cached proofs drop on revocation, regrant, or
upstream change. The visible desktop gives interaction, a wake right, and (when bound) a
catalog pair. [Declared imports](../../../../contracts/imports/README.md) resolve before
store launches: Notes can run without storage, while required storage blocks launch when
withheld. Brokered apps acquire these via
[Services](../../../user-runtime/services/services.rs) with a wait-only wake
notification; positional matrices use the
[named runtime bundle](../../../user-runtime/matrix/matrix.rs).
[Runtime scope](../../../user-runtime/storage.rs) runs scoped calls and reports the
realm. Rights bind to the catalog connection instance independently of interaction, and
neither accepts the other's calls.

Each matrix runs one storage call at a time, pausing other catalog streams in their
kernel queues while interaction, wake hints, presentation replies, and owner commands
keep moving. Deferred events resume once their dependency clears, staying within the
eight-handle wait cap. Legacy headless fixtures keep their serialized shared stream.

Root provider timeout or closure revokes all bindings on that source and retires the link
without killing display/input or retrying writes; connecting a new provider also clears
old grants and proofs while other sources keep running. Timed-out live links cannot
reconnect—they require provider replacement and fresh owner grants. Losing a separate
parent catalog stream closes only that stream and clears child storage bindings while
interaction survives (reconnecting requires replacing the matrix); legacy shared-stream
loss still exits the nested matrix. Recovery always reads committed state through fresh
bindings because an error never proves a write failed to commit.

Run `python tools/boot-harness-rs/run.py --matrix-storage-test --release` from the repo
root. [The fixture](../../../../../distribution/desktop/storage/storage.rs) tests sibling
ID/content isolation, over-delegation, stale bindings and revisions, ancestor revocation,
replacement, two-hop copies, confined subtrees, blocked stamp widening, independent
subtree-copy edits, stored programs running under their own read-only object root, and
durability across provider and tree restarts on a reset test disk. Host tests check
exclusivity, stale instances, revisions, and scoped regrants.

This experiment keeps two provider roots and two scope words per packet, using checked
folding and an end-to-end deadline instead of a fixed nesting cap. Proof reads grow with
depth, with no unbounded-latency promise. Read-only attenuation, shared writable
subtrees, and per-subtree quotas remain future work. Parents are trusted with their own
grants; this does not claim timing isolation or defense against a malicious ancestor.

The [nested peer proof](../../../../../distribution/desktop/lab/stalls_peer.rs) puts two
apps in one nested matrix: while the storage provider blocks one app's save, its sibling
handles pointer/key input and repaints before the storage deadline, and survives catalog
revocation, provider restart, and its sibling's exit (its state is volatile because only
the saver holds the catalog grant). This proves interaction independence, not parallel
writes or shared writable roots.

The [loss survey](../../../../../distribution/matrix/service/children/loss.rs) queries
children recursively before answering LOSS: any dirty, busy, missing, or failed reply
blocks a clean answer without stopping any child, and topology changes wait until it
ends. Late control replies drain even while idle; after eight unanswered probes, new
probes pause until late replies drain so slow children are not killed. LOSS is an
advisory boolean, not a cross-process lock or disclosure of child state.

`--matrix-test --release` tests dirty descendants, delayed clean replies, probe-limit
recovery, and subtree close/relaunch beside a live sibling. `desktop_test.py` tests
recursive close through the outer chooser, dirty Notes, repeated user reopening, and
persistence across cold boot.
