# Concurrent input and presentation

The stock matrix keeps one scoped interaction connection that allows one tagged input
poll alongside one asynchronous presentation call. No global locator, child right, kernel
queue size, or public packet layout changes.

Start at [the service loop](../service/service.rs), then
[interaction.rs](../service/parent/interaction/interaction.rs), the sole upstream reply
reader while these exchanges run. [transport.rs](transport.rs) tells tagged snapshots
apart from untagged presentation status. This client uses non-reused poll IDs 1 through
`u32::MAX - 1`, leaving the high words for signed status; the serial poll protocol is
unchanged. Copied fixture streams ignore unmatched poll tags. Shared streams bind each
transport ID to its input or visual owner and require the matching app reply; a tag
mismatch or malformed status fails closed.

[polling.rs](../service/parent/polling.rs) applies input snapshots;
[presentation.rs](../service/parent/presentation.rs) holds the scene and drives
begin/update/commit/abort. Local input reads keep working even for the publishing child,
while startup holds and authority-changing requests wait. A snapshot changing the view or
surface allowance waits until publication finishes, then applies before parking.
Malformed input that invalidates a publishing binding fails closed. A slow reply alone
neither cancels input nor replays work.

Separate-stream setups use
[the connection adapter](../service/parent/interaction/connection.rs): a persistent
`Pipeline<2>` owns the parent pair, allowing one logical input request and one logical
visual request at once. Each reply consumes its exact transport ID and must match the
owning operation. Synchronous calls wait for both owners to finish. Late app replies stay
live while partial attachment transfers expire on a deadline. Waits watch both
notification and endpoint lifetime, and immutable image grants keep their ownership rules.

The service enables pipelining on its five child interaction slots; storage uses separate
one-call connections. Admission reserves a writer page, reader page, and notification
allowance for each server end before lending the rest to the child; small fixtures fund
both ends directly. Removing a slot drops shared state before closing the child's
remaining connection resources.

Omega leaves and Split share the runtime's
[Services transport](../../../platform/libraries/user-runtime/services/transport.rs) for
broker and interaction traffic. Hand-wired combined-stream fixtures still use copied
packets, backed by the runtime's
[bounded reply arena](../../../platform/libraries/user-runtime/server/replies.rs).
Composition chooses the transport; failed shared setup never falls back. A full mailbox
defers the request for a later turn; consumption signals wake the peer, with a one-tick
retry timer for unsent requests.

`desktop_test.py --nested-desktop --interaction-delay --timeout 240` holds a presentation
for five seconds and requires fresh keyboard input in every matrix along the three-level
focused chain before release on fresh and cold boots. It also tests delayed polls and
images, protected close, saved Notes and Colors, and recursive cleanup.
`run.py --ipc-test --release` tests full reply channels, ordering, stale instances, and
queue overflow directly.

This proves input flows through nested matrices during asynchronous presentation. An app
blocked in its own synchronous draw call still processes input only after returning.
Launch activation runs through [scene/scene.rs](../service/parent/scene/scene.rs) as a
local startup handoff. Chrome's app switching and rollback restoration also yield through
that scene owner; see [workspace/selection.rs](../service/children/workspace/selection.rs).
Root physical-source dispatch, image calls, lifecycle fallback selection, and launch
teardown still run synchronously. Atomic scenes still serialize visual commits; this does
not promise end-to-end latency bounds or sibling pixels committing inside another app's
open transaction.

## Root display boundary

[display.rs](../service/parent/display.rs) owns one shared client for root-to-display
commands and immutable image transfers. `output.rs` selects it at the root and the scoped
interaction stream in nested matrices. Presentation and owner scene updates submit and
poll that serialized client; the service loop watches its notification and lifetime
endpoint alongside child and storage interests. A second call cannot overwrite an active
request.

Its RefCell separates mutable transport state from immutable borrows of retained images
in this single-threaded process, without allowing concurrent calls (Client rejects a
second in-flight request). Synchronous cursor, image replay, and cleanup calls keep their
existing scheduling. After upgrading, the display connection never falls back to copied
packets.

## Storage boundaries

[storage.rs](../service/parent/storage/storage.rs) handles scope and delegation rules;
[provider.rs](../service/parent/storage/provider.rs) owns the two root-to-provider shared
clients and their replacement. [pending.rs](../service/parent/storage/pending.rs) runs
forwarded and launch-read requests with immutable attachments and an absolute deadline.
Setup and local Scope calls remain synchronous. The matrix waits on notification,
endpoint lifetime, and partial-attachment deadlines. Local calls borrow the same client
through Scope so a temporary scope never resets transport IDs or closes a healthy
connection. Late or ambiguous failures retire it.

Scope stamps, source selection, and binding revocation stay unchanged, and link slots
still identify the provider's private roots.

[upstream.rs](../service/parent/storage/upstream.rs) owns the persistent shared Client on
a nested stock matrix's separate storage stream, handling local Scope calls, forwarding,
and binding refreshes. Parent servers pre-enable the five child storage slots before
admission; remove/reinstall resets state and correlation without reborrowing a static
slot. Cleanup tolerates endpoints already closed by shared transport, and late replies
keep their old instance ID so they cannot reach a replacement child.

Each end reserves a writer page, reader page, and notification allowance. Small fixtures
fund both ends without shrinking app budgets. Stored-program admission includes
server-side transport costs before requesting growth and lending to a child. Setup and
local reads stay synchronous. Omega app hosts and Split also use shared storage.
Combined-stream fixtures keep copied packets; upgraded pairs never fall back.
