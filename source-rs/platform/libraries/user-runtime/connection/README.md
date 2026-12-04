# Shared service connection

Start at [connection.rs](connection.rs): backing pages, notifications, endpoint lifetime,
frame publication, and wake/recheck order. [client.rs](client.rs) tracks bounded
in-flight calls; [opening.rs](opening.rs) steps client setup and [setup.rs](setup.rs)
steps server acceptance one handoff at a time. [incoming.rs](incoming.rs) pairs frame
snapshots with typed grants; [custody.rs](custody.rs) frees endpoints and notifications
on every exit. Server dispatch lives in [server/shared.rs](../server/shared.rs). The
[wire contract](../../../contracts/connection.rs) defines only framing constants and
encoding without importing this runtime.

## Setup and custody

A server installs incoming/outgoing endpoints and enables shared mode via
`enable_shared(client, slot)` or upgrades owner control via
`enable_shared_control(slot)`. Each stream borrows its service-owned `SharedSlot` so the
server keeps references off its stack. Control streams retain control rights—ordinary
clients cannot claim them in frames—and replacing the control pair retires old shared
state first. Selection may precede endpoint installation (an empty slot grants nothing)
and survives link reconnect or remove/reinstall while resetting IDs, partial state, and
pending replies. Each static slot is lent once; removing a dynamic slot or dropping
Server releases its transport resources. Clients own their send/receive pair even if
setup fails. No locator, PID, or payload field can select another caller's rights.

The client sends OPEN. Each side allocates one single-writer backing page and one
notification, using typed setup messages to grant a read-only view and signal right to
the peer with acknowledgements before COMMIT and final acceptance. Servers advance
without blocking other clients and time out incomplete setup after 300 ticks. Dropping
partial setup frees grants, mappings, and endpoints, while funding for peer-accepted
views lasts until the peer drops them.

`Client::begin_connect` and `Pipeline<N>::begin_connect` return a nonblocking
`Connecting<N>`. `poll` handles one handshake step and returns None until ready, exposing
`interest` and an absolute `deadline` for the caller's event loop. Any poll error drops
local setup immediately and permanently; dropping the connector abandons setup without
recalling already-exposed backing; expired deadlines fail even if ready. `connect` is a
blocking loop over the exact same state machine.

The [opening guest](../../../../distribution/lab/channels/connection/opening.rs) has a
child call its parent before accepting shared control, then call upstream across eight
control requests while the parent serves both, plus tests abandonment, bad input, expiry,
closure at every phase, wrong notification rights, single-use completion, surviving
published backing, and exact refunds. F5 callers use `connect`; Split drives yielding
setup for its Notes children and nested copy; stock control uses yielding setup for
brokered children and separate-storage labs; headless stock fixtures use shared control
and separate shared interaction/storage (stock matrix no longer accepts combined copied
parents).

Leaf apps use [OwnerControl](../server/owner.rs) to hold one request through its reply.
When an owner initiates shared control, apps can call `establish(deadline)` before heavy
storage or rendering startup to finish the handshake without reading app requests
(rejecting copied payloads). `Server::establish_control` does the same for services like
the adversarial leaf; neither sends readiness or extends the owner's deadline. Colors
uses this so capped-CPU tests do not stall control setup behind initial paint.

Original endpoints stay as the setup, typed-grant, and lifetime/abort link. After COMMIT,
payloads travel only via the shared mailbox with no copied fallback. Servers accept
copied messages only while Armed for unmigrated fixtures, and only enabled streams accept
OPEN. The desktop source fixture keeps its own shared client and tears down its test tree
before starting physical input on a fresh link, never handing raw endpoints of an open
protocol across processes.

## Calls and failure

Frames carry a nonzero, monotonically increasing request ID and up to 64 payload bytes.
`Client` allows one in-flight call and `Pipeline<N>` up to four with exact reply matching
(IDs grant no authority). Servers tag each `Request` with its connection instance so late
replies never hit a replacement; duplicate, skipped, or exhausted IDs close the stream.
Experimental v4 frames declare none, one immutable object, one moved endpoint, or one
notification grant, matching v4 setup IDs with no implicit version negotiation.

Publish before signaling. Drain the old hint before reading the mailbox, then wait on
both notification readiness and endpoint lifetime, rechecking the mailbox after wakes,
deadlines, and closure because a final published reply can survive peer exit. EVENT_WAIT
checks notification readiness without clearing it; NOTIFY_WAIT drains the hint.
Notifications never validate frame bytes.

`call` takes an absolute deadline; `call_retained` keeps the request until reply or
terminal error with bounded maintenance wakes and no health timeout. Any post-submit
transport error retires the connection—timeout or closure never undoes executed work or
allows automatic replay. Dropping closes local notifications, views, signal grants, and
lifetime endpoints without revoking a peer's retained mappings.

## Yielding clients

`begin` sends one request and returns; `poll` reads only its matching reply; a second
`begin` returns BUSY without overwriting the first. `interests` returns lifetime endpoint
and notification handles for event loops, and `transfer_deadline` adds the attachment
timeout once one half arrives. `Server::next_event_for` watches those alongside its
clients. Readiness does not guarantee completion—poll again.

Blocking helpers wrap this same state machine. Callers enforcing deadlines must retire
the connection on expiry without replaying uncertain work. Slow presentations skip health
timeouts and log `shared-call-delayed`/`shared-call-resumed` with the transport ID after
100 ticks without canceling or replaying; setup and partial attachments keep separate
deadlines.

## Independent outstanding requests

`Pipeline<N>` reuses the same backing, notification, and attachment layout. Only slots
enabled with `Server::enable_pipeline` accept `OPEN_PIPELINE`, so clients cannot inflate
a server's concurrency themselves. Selection survives slot removal, while IDs, queued
replies, and state reset.

`submit` returns a transport ID and `poll_reply` returns that ID with its response,
possibly out of order (unknown, duplicate, or retired IDs fail). `BUSY` means the window
is full and `WOULD_BLOCK` means the single-frame mailbox is unread; neither sends data or
consumes an ID, so callers wait on interests and retry. App deadlines stay caller-owned.

Only pipelines signal consumption separately from reply publication, letting a server
hold a render call while answering a later input call. This is transport concurrency, not
parallel CPUs or permission to reorder stateful operations—servers still decide what can
overlap and may pause streams.

Servers cap retained requests plus queued plain replies at four, buffering replies that
cannot enter a busy mailbox and flushing on consumption wakes rather than dropping them.
Immutable reply attachments keep explicit ownership: if the mailbox is full, the error
returns to the server with its object intact so it can retry or send a plain error. The
mailbox checks space before granting and again on publish; an untrusted ack mutating in
between retires the stream as an ambiguous failure, never a safe replay.

[pipeline.rs](../../../../distribution/lab/channels/connection/pipeline.rs) tests holding
a render call while serving input, filling the 4-call window, mailbox backpressure before
attachments, out-of-order replies, unread queued replies, both attachment directions, and
peer death. [replacement.rs](../../../../distribution/lab/channels/connection/replacement.rs)
removes a pipeline with published, queued, and app-held replies, then checks fresh setup
and old-instance reply rejection.

The stock matrix acquires its wake right and storage pair via `ServiceBindings<2>`, then
moves that same `Pipeline<2>` into its parent interaction dispatcher with negotiation and
IDs intact. Its
[dispatcher](../../../../distribution/matrix/service/parent/interaction/interaction.rs)
binds tagged input and presentation owners to returned transport IDs; parent servers
enable pipelines for child interaction, while storage and root-display clients keep
single-call `Client`. Omega hosts and Split use one
[Services transport owner](../services/transport.rs) for broker and interaction, keeping
IDs across lazy acquisitions, accepting moved endpoints only during acquisition, and
sending immutable drawing objects on the same link. Split enables all eight child slots
before launch (including broker/data links for producer and capture viewer), with
wait-only wake notifications. Root supervision, brokered lifecycle control, bootstrap
source/input checks, positional desktop display/root control, Rust probes, catalogue
wakes, pre-driver source injection, and headless fixtures have migrated too, using
correlated queries for positional supervision and fault gates. App adapters stay
synchronous, so an app blocked in a draw call still does not process input until return.

## Immutable attachments

`call_memory` and `reply_memory` transfer one immutable object in either direction when
enabled on the server. Payload bytes stay in shared memory while the endpoint carries
only an 8-byte request ID with the kernel read grant (raw handles confer nothing). The
sender keeps its object and the receiver gets an independent unmapped Object.

Senders offer the grant before publishing the frame, but scheduling can invert arrival,
so receivers buffer at most one frame snapshot and one grant and require matching IDs and
attachment kind (mismatches, duplicates, or surprises close the stream). Incomplete pairs
expire after 300 ticks without capping execution time or blocking other clients.

Refusal before publication leaves the reply pending and the object with the provider so
it can send a plain error; post-offer or post-publish failures close the connection as
ambiguous. Late replies cannot target replacement connections, closing releases partial
state, independently held objects survive sender exit, and plain calls reject unexpected
attachments.

## Moved endpoint replies

`Client::call_retained_endpoint` accepts one moved endpoint or a plain reply, returning
an [Endpoint guard](custody.rs) that closes the handle on drop unless unwrapped via
`into_handle`. Plain and memory calls reject and close unexpected endpoints; `Server`
currently rejects moved endpoints in incoming requests.

`Server::reply_endpoint` reuses the same request ID, instance check, and frame/grant
pairing, passing only the 8-byte ID through the kernel while payloads stay in the
mailbox. Nonblocking `IPC_TRY_RECEIVE_CAP` validates and installs or returns WOULD_BLOCK
without parking, leaving incompatible typed messages queued.

Endpoint transfer consumes the sender's handle. Any error from `reply_endpoint` means no
move occurred and the sender keeps the handle; once the grant publishes, a later frame or
signal error closes the stream and returns Ok **for custody transfer only** (the sender
must stop using the handle, without assuming delivery or revoking an already-accepted
right). Servers never queue borrowed endpoints for retry.

[endpoints.rs](../../../../distribution/lab/channels/connection/endpoints.rs) tests
reusable moves, dropped guards, intact source rights after stale/duplicate replies, bad
IDs/kinds, partial pairs, frame-first arrival, unexpected endpoints, and peer exit.
[endpoint_faults.rs](../../../../distribution/lab/channels/connection/endpoint_faults.rs)
tests full-mailbox refusal before handoff and signal failure after handoff, checking
ownership and exact refunds. ARM64 separately tests the nonblocking syscall and
incompatible preservation; full protocol tests run on x86-64.

The service broker now uses these endpoint replies for lazy acquisition on its shared
interaction link; control/wake migration continues separately.

## Delegated notification replies

`Client::call_retained_notification` accepts a notification grant or plain reply via a
[NotificationGrant guard](custody.rs) (releasing on drop unless `into_handle` takes it).
Plain, memory, and endpoint calls reject notifications, and `Server` rejects incoming
notification requests. Frame and grant must match kind and ID; mismatches, stale IDs, and
incomplete pairs close the stream, with only the 8-byte ID crossing the kernel.

`Server::reply_notification` copies the supplied right while keeping the sender's right
on both Ok and Err; wait-only rights cannot signal or close the object. Err means nothing
published; Ok after a later frame/signal error means escrow committed (do not replay),
stale/duplicate replies never delegate, and nothing queues for automatic retry.

`NOTIFY_TRY_RECEIVE` validates destination and receive rights upfront, leaves mismatched
grants queued, and returns WOULD_BLOCK without parking. Escrow reserves receiver metadata
first so capacity refusal leaves the source usable for a plain error reply.

[notification_grants.rs](../../../../distribution/lab/channels/connection/notification_grants.rs)
tests hints surviving reply traffic, coalescing, wait-only rights, guard cleanup, wrong
kinds, and metadata exhaustion;
[notification_faults.rs](../../../../distribution/lab/channels/connection/notification_faults.rs)
tests wrong IDs/kinds, incomplete pairs, frame-first arrival, and post-commit signal
failure with exact refunds. ARM64 checks nonblocking acceptance and wait-only use via
SVC; full shared tests run on x86-64.

The [service broker](../services/offer.rs) uses this for brokered app input wakes:
[admission.rs](../matrix/admission/admission.rs) creates the notification, keeps
signal/control, and offers wait-only authority. Omega host, Background, Split, UI, and
stock matrices (with a 2-call window) use mixed waits, keeping input wakes separate from
reply hints; positional fixtures keep copied wakes.

## Ordinary consumers and evidence

[Physical input](../../../services/input/matrix.rs) uses Client to send pointer/key
events to the [root matrix](../../../../distribution/matrix/service/service.rs),
retaining slow replies rather than killing a busy matrix; desktop tests require the
shared-source marker and visible behavior.

[Root display](../../../../distribution/matrix/service/parent/display.rs) uses one shared
client for commands, immutable images, and yielding scene transactions while keeping
existing synchronous cursor/image/cleanup calls; display upgrades its control pair after
boot probes/labels, and F5 checks both shared markers and pixels.

[Root storage](../../../../distribution/matrix/service/parent/storage/provider.rs) uses
two shared clients to the provider's private roots (yielding for forwards, borrowing for
local Scope calls) with typed attachments, link-slot root checks, scope stamps, and fresh
setup on provider restart without replaying failed writes.

[Nested storage](../../../../distribution/matrix/service/parent/storage/upstream.rs)
keeps one persistent shared Client per stock matrix's parent storage stream (yielding for
forwards/refreshes, borrowing for Scope), with preselected child storage slots surviving
replacement. [Omega host](../../omega-app/host/host.rs) owns a shared storage link
without changing the app ABI;
[Split](../../../../../source/distribution/applications/split/process/session.omg) uses shared child
storage and one upstream storage client alongside its shared Services link. Headless
matrix/storage tests use the same separate transports; direct labs and positional wakes
still await migration, with no copied fallback after setup.

[connection.rs](../../../../distribution/lab/channels/connection/connection.rs) checks
repeated calls, bad IDs, mixed waits, timeouts, server exit, abandoned/expired setup,
other-client progress, stale replies, and exact refunds.
[attachments.rs](../../../../distribution/lab/channels/connection/attachments.rs) adds
forwarding, quota refusal with plain fallback, stale replies, sender-death survival,
mismatches, and partial pairs.
[adversarial.rs](../../../../distribution/lab/channels/connection/adversarial.rs) checks
control progress while awaiting a missing half.
[control.rs](../../../../distribution/lab/channels/connection/control.rs) checks yielding
calls, immutable replies, owner replacement, and abandoned control setup.
[multiplex.rs](../../../../distribution/lab/channels/connection/multiplex.rs) checks
concurrent owner and two-client streams with equal IDs and reversed replies, setup expiry
beside a live peer, full wait-set refusal, four writable mailboxes beside scratch, the
24-object cap, and full refunds.
[replacement.rs](../../../../distribution/lab/channels/connection/replacement.rs) checks
preselected slots, remove/reinstall, and late object replies after ID reset. ARM64 tests
mixed notification/IPC waits with the shared mailbox; all guest evidence is single-CPU.

Each enabled shared stream reserves an extra wait slot beside endpoints plus a writer
page, reader page, and notification allowance (respecting object caps). After delegating
its signal right, each side drops its setup copy, leaving three live notification handles
per connection (wait, close/control, peer signal).
[capacity.rs](../../../../distribution/lab/channels/connection/capacity.rs) holds 20
streams live under the 96-handle cap, exhausts remaining metadata, refuses another
allocation, and verifies refunds. Fair scanning and earliest partial/setup deadlines
cover all streams. Storage and root display keep one in-flight call; stock interaction
uses two; opted-in server pipelines allow four.

Omega leaf, Split, Background, UI demo, producer, and capture viewer all use the shared
Services owner (UI borrows it across image commits; Split adds two child-control links to
its ten service links and shares control when nested, with auxiliary children funding two
notifications and two writer/reader pages each). Capture uses correlated immutable
replies forwarded directly to presentation. Desktop's
[root control](../../../../distribution/desktop/session/control.rs) moves from bootstrap
into Session for shell and recovery calls, watching endpoint lifetime when idle;
positional labs borrow those same shared owners. Input validates its source and drops its
startup server on owner close; display uses a short-lived bootstrap port (INFO/background/
cursor-enable/text only) without touching the root's presentation pair, with budgets
covering retiring remote charges. Desktop storage uses a yielding shared control opener
(waiting for real health, not just setup) while fault gates serve correlated state calls.
A populated user matrix holds 11 service streams (33 handles, 44 with wake hints) plus 6
control streams (62 handles); the 96-handle metadata ceiling covers optional producer
streams (previously failing at 62/64 in three-Notes tests) while keeping page/object
funding and the 48-interest wait limit independent and reporting refusal causes
separately. Mailbox pooling may cut costs later; no speedup or frozen wire ABI is claimed.

[OwnerControl](../server/owner.rs) (shared by Omega host and Rust Notes probes) selects
zero client slots, joins control readiness with one caller interest, and holds one
request until reply (second receive returns BUSY; unsolicited/second reply returns
DENIED; unsupported attachments drop and fail; owner disconnect disables control without
killing the app). The opening guest tests these rejections and post-disconnect wakes.

Multi-client servers can opt into
[`Server::isolate_control_failures`](../server/control.rs) (used by stock and Split):
bad/expired setup, closure, or failed plain replies close only owner control while
clients and caller waits keep working (requires a clock grant; unselected/clockless
servers keep existing error propagation). `control_connected` means admitted and not yet
retired (including mid-setup), not ready or alive. `set_control` admits a replacement
isolated from stale plain replies; typed replies keep their own ownership rules, accepted
work is never rolled back on reply failure, and actual owner death still triggers kernel
subtree teardown.

[owner_failure.rs](../../../../distribution/lab/channels/connection/owner_failure/owner_failure.rs)
keeps an independent shared client running across setup, expiry, closure, and pending
reply errors, checking replacement, deadline-only waits, bad interests, and refunds.
`python tools/boot-harness-rs/control_failure_test.py --mode split` (or `matrix`) cuts a
live app's control link while keeping its task and services alive, checking descendants
still edit/save and uncertain owner closes refuse.

Stock lifecycle/control needs 17 writers and ~62 notification handles before optional
producers, fitting within the 24-object and 96-handle metadata caps (each still funded by
pages and channel/notification budgets). The capacity guest keeps 20 two-way streams
live, tests slot 47 of the 48-entry wait set, full-set validation, metadata refusal,
traffic, and cleanup. Server dispatch stays at 31 clients plus control (u32 pause mask).
The full-slot admission probe accepts 16 notification reservations beside 32 endpoints
and refuses a 17th cleanly. Larger finite scans add headroom, not lower latency.

[Stock lifecycle control](../../../../distribution/matrix/service/children/control/control.rs)
drives shared links for brokered children, keeping pending requests, loss surveys, and
teardown above transport (unpublished requests expire cleanly; published expired requests
block new probes until drained; transport errors never imply process exit). Background
and UI presenter also use OwnerControl. Desktop tests check shared control for picker,
user matrix, chrome, and background; `control_lifecycle_test.py` tests a delayed clean
LOSS overtaken by edits, verifying refusal, save, and clean close across reboot.

Four-level desktops also use the larger finite global channel/notification pool: 256
objects (252 per-account ceiling), with F5 funding 224 for root and 208 for the outer
user. Enlarging the arena never grants those budgets to other profiles.
