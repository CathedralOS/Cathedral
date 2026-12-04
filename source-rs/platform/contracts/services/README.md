# Scoped Matrix connection and service acquisition

Start at [services.rs](services.rs) for the acquisition protocol and [tests.rs](tests.rs)
for request limits and version/shape checks. On the app side, read
[runtime acquisition](../../libraries/user-runtime/services/services.rs) and
[retained endpoint custody](../../libraries/user-runtime/services/offer.rs). The stock
provider authenticates requests in
[children/services.rs](../../../distribution/matrix/service/children/services.rs).

The [coordination and IPC contract](../../../../wiki/spec/communication/ipc.md) adds a
coordination service for the shipped OS/default matrix and protocol-controlled shared
memory. This Rust broker implements interaction, storage, explicit input production, and
capture; coordination IDs, matching, introductions, and shared writable mailboxes are
not implemented yet.

## Contract

A program declares required and optional imports; its owner matches them against its
offers before launch. Declarations request rights without granting them: missing or
incompatible required imports block launch, while optional imports stay absent. Launch
grants one scoped Matrix connection. The
[bootstrap contract](../../../../wiki/spec/execution/components_and_matrices.md#scoped-application-bootstrap)
requires launch-provisioned connector backing and notifications retrieved by a
current-process syscall, with no broker arguments in main or reserved argument prefixes;
repeated lookups return the same logical connection. That migration is not yet
implemented by the startup-endpoint path below.

The Matrix connection is the app's environment interface, and the broker resolves its
imports. The parent must provision first-allocator communication so the child never has
to allocate before having an allocator. The
[accepted connection contract](../../../../wiki/spec/communication/ipc.md#matrix-access-and-connection-setup)
requires funded, recipient-bound offers for backing and notifications, full acquisition
before publication, and bounded pending state with accept/cancel races resolved. It does
not force one transport on every service—one-shot immutable buffers and one-way streams
need no ring header or reply buffer. The wire versions below are working evidence, not
the final syscall/API.

The owner selects the caller's offer solely from the receiving endpoint and live
instance. No PID, sibling index, realm, scope, or claimed manifest in payload bytes can
widen it. The broker is local to one matrix, never a global registry, and acquisition
must never bypass owner mediation or revocation.

Acquisition returns direct service connections so ordinary calls avoid extra broker
hops. Programs may cache bindings, but launch-time availability does not promise
provider liveness or permanent rights: calls can still fail after revocation or provider
exit. Pre-launch version checks never remove the need to handle runtime errors.

Bootstrap and service protocols version independently, so adding a service never changes
app entry signatures. Service policy stays in the broker; kernel bootstrap lookup is not
a service-name lookup. This Rust transport is an experimental version, not a frozen ABI,
and early boot processes that set up brokers still need explicit kernel grants.

## Rust bootstrap version 2

`service_bootstrap!` writes `CTHIMP03` (imports plus resource caps); `CTHIMP02` also
selects broker startup; `CTHIMP05` adds required resource minimums for installed
matrices. All follow [imports](../imports/README.md) instead of the old 3/5-endpoint
bundle, chosen from the sealed image. Positional records and undeclared fixtures keep
their documented startup, and retired `CTHIMP04` is rejected. Kernel admission ignores
all of these records.

Today's initial environment holds two endpoints—broker request sender and reply
receiver—forming one logical connection, separate from owner-control endpoints and
launch arguments. `entry_with_services!` loads this environment and passes `Services` to
main (also accepting legacy matrix bundles). This is interim evidence, not a second
discovery path to keep after migrating to the accepted lookup syscall; privileged boot
grants stay separate.

An acquisition request is eight little-endian u64 words:

`[ACQUIRE, bootstrap_version, contract, minimum, maximum, part, 0, 0]`

Success returns `[0, service_version, 0, 0, 0, 0, 0, 0]` plus one typed right (a
notification wait right for interaction, or a moved endpoint for other services). Refusal
returns `[status, 0, 0, 0, 0, 0, 0, 0]` with no right: UNAVAILABLE for unknown/ungranted
contracts, INCOMPATIBLE for version mismatches, INVALID for bad shapes, and TAKEN for an
already-transferred part. Rejections and repeats allocate no channels, and the kernel
reserves recipient space before committing each handoff. Bootstrap version 1 is refused
because it expected a copied-channel wake receiver.

Current services (all version 1) are interaction, storage, input production, and capture.
Interaction part 0 delegates a wait-only notification while reusing the broker pair for
RPCs, keeping input hints separate from reply notifications so reading a reply cannot
clear a pending input wake. The matrix keeps signal/control rights, so the child cannot
signal or close it. Mixed waits observe readiness without clearing it;
[Wake](../../libraries/user-runtime/services/wake.rs) drains the hint before polling
input. Signals coalesce, not input events. Storage, input-production, and capture parts
0 and 1 each move a request sender and reply receiver. All channels and the wake
notification are preallocated from the owner's budget at admission (the notification
takes one queue slot plus bounded local handle metadata). This delays handoff rather than
allocation or provider startup, and does not add service enumeration, dynamic grants, or
permission prompts.

The broker holds unsent rights until acquisition or child exit. Successful handoff
clears that slot (and drops the broker's source wait copy for notifications once
escrowed); pre-publish failure keeps it. Child exit closes any unacquired rights, even
mid-pair. Failed acquisition never mints a new connection. The owner buffers input hints
until wait-right handoff, then signals the notification, and closes it on teardown.
Positional setups keep a copied-wake adapter and do not use this protocol.

Stock mode requires interaction and separate storage streams, keeping realm bindings,
parent mediation, and provider checks intact; configuration and recovery remain
distribution policy. Other bootstrap formats can be added without teaching the kernel
service names.

## Explicit input production

`INPUT_PRODUCER` requires both a sealed manifest entry and an owner offer. `imports::ALL`
remains the interaction/storage default; `SUPPORTED` lists recognized bits without
granting them. Positional startup cannot supply it (required refuses launch; optional
stays absent).

The stock broker attempts a grant on first acquisition: two channels, one private focus
group, and click-to-focus permission (stock policy; the library supports custom quotas).
Nested hosts negotiate upstream capacity first. BUSY or NO_MEMORY refuses without moving
an endpoint—even a required import never guarantees runtime capacity or evicts existing
channels.

The [producer receiver](../../../distribution/matrix/service/children/producer.rs) checks
the endpoint instance and accepts only `PRODUCER_INFO`, `PRODUCER_POINTER`,
`PRODUCER_KEY`, `PRODUCER_DESCRIBE`, and `PRODUCER_RELEASE`. Descriptions are immutable
hints for the caller's own channels sent before delivery and grant no extra rights.
Interaction, storage, registration, and owner calls fail on this pair, and production
fails on the interaction pair. Before both ends transfer, early traffic is dropped
without replying or mutating input so the held reply receiver stays empty for handoff.

Closing the producer stream retires its grant and closes any unacquired partner without
stopping the app; app exit cleans up partial transfers. View invalidation, release, or
owner revocation ends the grant without automatic regrant, so cached handles never
promise authority across a resize or rebind.

## Client discipline and proof

Acquisition runs synchronously and serializes with interaction RPCs on the shared reply
stream. Omega hosts and Split use shared transport via
[Services](../../libraries/user-runtime/services/services.rs); its
[transport owner](../../libraries/user-runtime/services/transport.rs) keeps one request
sequence across both. Acquiring optional storage later reuses that client. Acquisition
accepts moved endpoints (or notifications for interaction), while ordinary interaction
rejects unexpected rights. Copied clients opt in separately and never fall back on
failure. The runtime caches acquired bindings and absent optional services; clean
refusals leave the broker usable, while ambiguous failures close it so a late endpoint
reply cannot corrupt an interaction call. Caching never revives closed or revoked
handles. Two-step transfers (storage, input production) close the first endpoint if the
second fails, and teardown frees whatever stayed in the broker.

`Services` uses a one-call window; callers needing more start with
`ServiceBindings<WIDTH>` (acquisition itself remains serial). `into_shared_transport`
moves that pipeline into the caller's event loop with its request IDs and window intact
while prior service handles stay caller-owned. The stock matrix uses width two: it
acquires its wake right and storage pair, then moves the broker into its
input/presentation dispatcher without reconnecting. Installed stock matrices use broker
startup; positional bundles remain only in hand-wired fixtures.

[The independent matrix proof](../../../distribution/lab/matrix-composition/README.md)
tests acquisition, refusal, repeats, replacement, and interrupted handoffs (its storage
endpoints test transfer only). Notes and Colors run the real broker and storage in F5.
`desktop_test.py --service-imports undeclared` and `--service-imports incompatible` test
disposable Notes manifests without storage while Colors persists across cold reboot.

`desktop_test.py --input-producer complete`, `partial`, and `denied` test disposable
Notes and stock builds for isolated production, interrupted handoff with capacity
refusal, and absent offers, followed by normal editing, relaunch, and cold persistence.
They add no visible cursor and give no production rights to default installed apps.

## Explicit capture

`CAPTURE` is declared and offered separately (`ALL` excludes it). Its two parts transfer
a request sender and reply receiver for the owner's chosen capture scope, never letting
clients name arbitrary processes or images. [capture.rs](../capture.rs) defines INFO,
BEGIN, TAKE, and CANCEL. Successful TAKE transfers sealed, pre-masked backing and
consumes the result (queue pressure keeps the funded image); pending, expired, or
refused replies attach nothing. Source, crop, and masks are fixed by the provider.

[Split](../../../../source/distribution/applications/split/process/capture.omg) captures one
Notes leaf with a fixed mask; its [viewer](../../../../source/distribution/applications/capture-demo/native/main.omg)
uses [capture client](../../../../source/distribution/applications/capture-demo/process/capture.omg) after acquisition.
Recursive readiness, app-published masks, remote capture, and GPU completion are not implemented yet.
