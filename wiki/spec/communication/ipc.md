# Coordination and shared-memory IPC

| Field | Value |
| --- | --- |
| Contract status | Current |
| Specification coverage | Partial |
| Implementation coverage | Partial |
| Last reviewed | 2026-10-26 |

## Scope and ownership

The shipped OS provides self-coordination between related application instances
and protocol-controlled shared-memory IPC. The default matrix offers
coordination through its scoped service broker, bounded by granted authority and
funded limits. These are ordinary application facilities—matrices have no
special participant status. Custom matrices may restrict, mediate, or replace
coordination within their own authority, just like any other service.

The platform owns the common coordination protocol and reusable IPC libraries.
The distribution chooses grants and application policy. The kernel enforces
process isolation, endpoint and memory rights, mapping lifetimes, and resource
accounting; it does not interpret application names, filesystem paths, or
singleton policy. The owner accepted this model on 2026-10-23; this page does
not claim the full service is built yet.

On 2026-10-26 the owner narrowed automatic coordination to self-IPC—such as
finding an existing instance or asking it to open another document. It is not a
general service registry for unrelated applications, and it stays separate from
granted service connections and custom environment composition.

On 2026-10-24 the owner ratified the transport split: shared memory carries
local IPC payloads, and capability-controlled
[notifications and parking](../execution/notifications.md) deliver wakeups.
Queues, mailboxes, message copying, request/reply, and backpressure live in
libraries rather than extra kernel message transports. The kernel still handles
grant installation, mapping, and scheduling, so transferring rights can require
kernel mediation even when payload bytes do not.

## Matrix access and connection setup

Under the [application bootstrap contract](../execution/components_and_matrices.md#scoped-application-bootstrap),
a process retrieves its launch-established Matrix connection via syscall:
ready-to-use backing and notification rights, not an endpoint that requires an
allocator the process cannot yet reach. The userspace broker behind that
interface handles service selection and import policy, while the kernel enforces
endpoint, backing, and notification rights without interpreting service names.

On 2026-10-26 the owner scoped that connector to its own versioned Matrix
bootstrap protocol rather than imposing one transport on every service. Every
other service owns its own layout, access, and lifecycle protocol. Reusable
mailbox or ring libraries are optional building blocks, not mandatory wrappers.
Shared-buffer exchanges do not require a universal header, atomic control field,
ring slot, acknowledgement counter, request/reply pair, or notification object:
one-shot immutable buffers, unidirectional streams, and reusable mailboxes all
use the same resource-grant mechanism.

The kernel enforces backing, rights, lifetime, and any notification grants; it
never parses service structures or ring fields. When a protocol uses signals and
waits, a wakeup signals readiness, not payload validity or request completion.
Capacity, data direction, and setup resources belong to each service contract.

Service acquisition reports ready only after all required resources and protocol
obligations are in place; an endpoint introduction alone is not a completed
usable-buffer handoff. The broker may connect client and provider directly or
interpose a mediator, and does not have to stay on the data path. Once a client
holds allocation authority, it may fund and allocate its own backing; for
bootstrap and first-allocator links, an already-capable parent or provider
provisions backing on the child's behalf. All backing and setup metadata must be
funded under the [memory contract](../resources/memory_budgets.md).

## Service-owned layout and typed establishment

Allocation grants storage with explicit extent, alignment, rights, lifetime, and
funding; those properties need not be stored inside the shared bytes. The
Omega-facing result is a qualified `Extent` under the
[ordinary allocation contract](../resources/memory_budgets.md#ordinary-backing-allocation):
usable length, guaranteed alignment, and zeroed fresh backing. Accepting an
existing shared buffer neither zeroes it nor recreates the sender's allocation.
A service package may export plain Omega types, layout/access policies, and
checked establishment or access machines. Its data may start at offset zero with
no generic wrapper, and crossing processes does not by itself require
`boundary data`—that keyword marks an external representation dependency, not
implicit trust in received bytes.

Exclusive write authority lets a caller initialize storage, but it does not
prove prior bytes satisfy the target type. Initialization may use Omega's
checked
[deferred-establishment recasts](https://github.com/CathedralOS/Omega/blob/main/wiki/spec/layouts/recasts.md#deferred-establishment-on-exclusive-storage-casts).
The backing or access provider states its guarantees explicitly. A receiver must
separately prove typed validity and stable or protocol-governed access through
checked validation, enforced custody, or an admitted provider contract—a cast,
matching schema, or shared source repository never supplies those guarantees.
Whenever a provider returns a typed view without checking a guarantee itself,
that guarantee belongs in its admitted contract and trust base.

Atomic fields are optional members of the service's layout rather than a
separate required allocation. They must obey alignment, authority, and
concurrent-observation rules: plain byte access cannot bypass them or gain write
rights, and reinterpreting live shared storage must preserve every outstanding
view and custody claim. A read-only mapping on the receiver does not prove
immutability while another party keeps unrestricted write access; the
checked-access rules below govern that case regardless of layout.

## Resource offers and acceptance

A resource offer binds to a specific receiving process incarnation and lists the
exact resources offered: backing extent, access permissions, and any
notification rights the protocol needs (notifications are optional for a backing
grant). The kernel's grant record—never a pointer or handle number copied into
bytes—controls what the receiver may accept. A notice pointing to that record
may travel over the Matrix connection. Accepting installs local handles and
mappings to the existing backing without copying payload bytes or handing out a
physical address as authority. Service code still checks layout, protocol
compatibility, and content validity under the custody rules below.

The receiver matches each offer against an outstanding request or an explicitly
authorized listener. Mismatched identity, rights, or protocol causes rejection;
guessing or replaying a reference, or substituting another process's offer,
never installs authority. Setup may span several operations, but code must never
publish a connection as usable until every required resource is installed.
Partial acceptance keeps explicit custody until completion or cleanup; it must
neither report success nor assume accepted grants roll back automatically.

Pending offers and their retained backing and metadata are bounded and funded.
When capacity runs out, the system refuses or applies backpressure instead of
silently dropping offers or allocating unbounded kernel memory. Offers may wait
while the receiver is not parked, and registering a wait must never miss an
offer that arrived first. This mechanism handles grant admission, not a second
kernel payload queue—queue storage, layout, and syscall batching are
implementation choices.

Unaccepted offers may be cancelled. Acceptance and cancellation must settle
which rights were installed without double transfer, premature release, or lost
custody. A sender timeout never proves refusal, cancels an accepted grant, or
allows reusing backing still owed to the receiver. Sender or receiver death and
closure obey the same retention and safe-teardown rules.

Passing a resource always requires an authorized grant that the receiver
accepts. Requests identify the receiver's granted resource along with bounded
offsets, lengths, and agreed layout; raw handle numbers or sender pointers grant
nothing. Always match payloads to their accepted grant before use, and keep or
reclaim custody on partial handoffs. Mappings may sit at different virtual
addresses in each process. Once established, backing may be reused across
messages without remapping when the checked custody rules below allow it;
hostile writers still require enforceable stable access, not a cooperative ready
flag.

## Scoped participation and identity

An application can join coordination only with granted authority. Knowing an
endpoint name, filesystem path, or executable digest grants no access. One
application must never impersonate another, squat on its protected group, or
intercept its introductions by crafting matching request bytes.

The self-coordination tuple is:

```text
{ executable restriction, location restriction, endpoint }
```

The endpoint names the rendezvous inside the granted coordination scope. It may
be a public constant compiled into every cooperating instance—it is not a
secret, a third identity proof, or a participation credential. It separates
coordination roles without creating an ambient service namespace. This logical
name is not a kernel handle; actual connection rights still come from authorized
introduction and installation.

Every group must choose at least one of two authenticated identity
restrictions:

- Exact executable content admitted for each participant.
- Matching executable path inside the relevant authorized namespace.

A group may choose both, but neither is mandatory on its own; an endpoint with
neither restriction is rejected. Knowing or copying an endpoint name never
satisfies an identity restriction, reserves another group's slot, or receives
its introductions.

Selected restrictions are conjunctive. A joining caller cannot weaken a group's
checks by omitting a restriction or asking for looser rules on the same
endpoint: the endpoint picks the rendezvous, and authenticated identity gates
entry. The parent's authority ceiling always applies on top of these checks.
Matching executable bytes does not guarantee protocol compatibility—the
accepting instance owns version checks and admission, so executable updates do
not need another universal coordination rule.

The admitting matrix reads executable and path identity from authenticated
launch records and the admitted immutable image, never from a PID, path, or hash
claimed in a request. Identical path strings in separate namespaces do not imply
identical identity. Executable identity is separate from the granted storage
realm, and a nested matrix's claim about its children cannot prove upstream
identity or widen authority.

A matrix may store identity lookup data alongside each direct child's slot and
connection incarnation at admission. Retiring or replacing that child
invalidates its registration. This avoids exposing global process or storage
IDs. Digest algorithms, path canonicalization, rename behavior, and endpoint
encoding are not yet specified; this tuple requires no shared-secret protocol.

## First participant and introductions

Self-coordination is live registration, not a persistent lockfile that requires
crash cleanup. The service ties each registration to an authenticated process
incarnation. An application may register after launch and then exit or ask the
existing instance to activate if one is already registered. This contract does
not stop a second process from starting; launch-time exclusion would need a
separate admission integration.

Registration atomically picks a first participant and sets up its incoming
connection mailbox before reporting success. While the first participant
initializes, its registration may stay in a Starting state so no other caller
can also become first; it then marks itself Ready to accept offers. Pending
introductions are bounded and may report starting or unavailable.

The service checks later callers against the group's fixed restrictions and
delivers connection offers to the first participant, which may accept a
connection or reject it with an application reason. Accepted peers receive
explicit endpoint rights whose roles follow their protocol; raw handle numbers
transfer no authority. Any incomplete handoff must keep or reclaim every right
and never expose a half-built connection as ready.

The incoming mailbox handles introductions only; each accepted connection
isolates its peer's traffic and lifetime. Ongoing messages travel over those
connections without further broker lookups, subject to any required matrix
mediation. Each app decides whether to reject another launch, handle it inside
the existing instance, or run concurrently. Launching an app never implicitly
clones a realm.

Confirmed death of the holder retires its registration, whereas silence or
timeout never elects a second live first participant. Recovery must never drop
an active registration and admit a rival while the original holder is still
running. Cross-host coordination requires explicitly shared authority; separate
parent-local registries never imply global exclusivity.

Here, a mailbox is a bounded library queue built on shared storage and
notification rights—registration does not need a kernel-owned application
message queue.

## Boundaries not selected by self-coordination

This contract does not solve general discovery or admission between unrelated
applications. Capability-controlled endpoints enforce an authorized link, but
they do not decide who may introduce callers or which provider to trust.
Self-coordination provides neither a first-registrant-wins namespace nor an
endpoint-only route.

An authenticated launch-realm association was discussed as another possible
identity lever, distinct from later storage access (such as a folder picker) and
without implying exclusive realm ownership. It is not adopted here to replace
executable or path identity; realm matching and cross-launch-authority
attestation require their own contract before exposure.

Pass-through service routing to make nested environments cheaper is still a
proposal, not an outcome of these IPC primitives. Returning a parent's locator,
sharing an external provider transparently, filtering its process-list
visibility, or emulating its lifecycle are not ratified here, and existing
scoped grants or service composition do not approve that combined design. Any
future proposal must preserve environment authority and non-disclosure without
pretending connection closure killed an independently owned process.

## Established connections and service authority

On 2026-10-23 the owner fixed this boundary: coordination governs introductions,
not ongoing control over established peers' work or resources. Revoking
discovery or join permission does not tear down existing connections or
independently held rights, and revoking communication permission never undoes
completed work.

The first participant is an ordinary app accepting connections, not a supervisor
over later participants. It may decline introductions, reject requests, stop
serving a peer, or close its own endpoints, but that role grants no power to
kill peers, unmap their memory, or revoke their independent capabilities. Any
such power requires a separate grant.

Userspace protocols own ongoing service authorization and cancellation. A
service that keeps custody of a resource can check permission on each call and
stop serving a peer; once it hands out independent access to a resource,
stopping service does not take that access back. Protocols must define whatever
cancellation, draining, or cooperative release they need, because coordination
offers no universal undo for their effects.

Callers authenticate through established communication rights, never through a
sender ID written in a payload. Unrestricted, mutually untrusted writers cannot
isolate themselves in separate slots of one shared writable page: direct-mapped
paths need separate backing at hardware page granularity or the checked-access
discipline below. Notification handles prove authority to signal an object, not
authorship of bytes in a shared page, so libraries must structure writers and
connection identities accordingly. Beneath these protocols, the kernel still
enforces isolation, rights, accounting, and safe mapping lifetimes.

Closing a connection never silently invalidates a live safe-language memory
view; existing custody and backing obligations end only through explicit release
or safe teardown. Notification closure finishes waits under the
[notification contract](../execution/notifications.md#closure-cancellation-and-revocation).
Whether a library drains or drops queued messages, retracts an offer, or
finishes a request is part of its own contract, not a universal kernel receive
rule. Publication, grant acceptance, and request completion are distinct commit
points. Pending handoffs must retain or reclaim every right, and closing a link
never undoes an accepted grant or completed effect.

## Shared regions and capacity

Peers establish a shared region through an authorized mapping provider. Each
peer gets rights to the same physical backing at its own local virtual address;
passing a raw pointer grants no access. Shared access, retained backing, and
pending introductions all consume explicitly funded resources.

Under the [memory-budget contract](../resources/memory_budgets.md), charges stay
active as long as mappings or pending/accepted grants retain backing. Sharing
does not duplicate physical backing, though mapping and grant metadata still
need bounded funding. This contract fixes neither an offer-queue layout nor an
allocation API.

Capacity is a negotiated parameter, not a group identity key. The creator
proposes bounded capacity, layout/protocol version, and access roles; joiners
receive that descriptor and either accept it or report incompatibility. Asking
for a different size never silently joins another group. Resizing needs explicit
funding and a protocol that protects active accesses, and backing cannot be
reclaimed while any live permitted view depends on it.

Hardware enforces mapping permissions at page granularity. Separate programs may
receive disjoint whole-page slices of one larger allocation without needing
separate allocations just to keep them apart. Every byte exposed in a mapping,
including padding, must be authorized: guard pages and distinct virtual aliases
cannot enforce a byte boundary inside one physical page, and no readable or
writable alias may bypass the intended restriction. Spatial separation alone
does not prove publication stability or completion; the custody rules below
still apply.

## Checked protocol access

The Omega path exposes protocol operations and custody-bearing values through
checked code or explicitly admitted providers. Opaque boundary data proves
neither mutual exclusion nor content validity. Each provider must establish the
storage, mapping, rights, lifetime, and protocol evidence its operations need,
and any admitted assumption becomes part of its trust base.

A mailbox may provide four custody-bearing operations:

1. Reserving a payload slot establishes exclusive write custody for that slot.
2. Publication consumes that custody and orders writes before acquisition.
3. Acquisition yields a read lease over the published, stable payload.
4. Release allows slot reuse only after all relevant read leases end.

An implementation may allow concurrent writes to disjoint owned slots on one
page and use admitted atomics for shared control fields, provided it enforces
bounds, disjoint custody, and memory ordering. Every writable access must follow
the checked protocol or sit inside the provider's explicit admission—no
unrestricted alias may coexist with a claimed stable read lease. That discipline
enables a checked shared-memory hot path without remapping per message.
Notifications and parking never by themselves prove publication or custody.

Cross-process atomics must act on the same physical backing with compatible
mapping attributes, alignment, widths, and release/acquire ordering, though
virtual addresses may differ. Shared layouts normally use offsets or indices
rather than another process's pointers. A process-private fallback lock does not
satisfy interprocess atomic requirements. Every protocol must handle crashes and
lifetimes explicitly, even among cooperative peers.

A hostile unrestricted writer cannot make data stable by supplying well-formed
bytes, claiming release, or matching an executable digest. Crossing that
boundary requires either a private copy followed by validation, or enforced
removal of write access with the required invalidation before zero-copy use.
Memory safety and sound custody do not promise fair scheduling, timely replies,
or peer progress, and failure or reclamation must honor all live obligations.

## Implementation evidence and exclusions

- [Scoped bootstrap](../../../source-rs/platform/contracts/services/README.md)
  authenticates child connections and transfers approved service rights for
  interaction and storage; coordination is not wired in yet.
- [Ordinary app channels](../../../source-rs/distribution/lab/channels/README.md)
  test channel creation, endpoint transfer, and initial handoff in the Rust lab.
  Their kernel-copied queues are migration scaffolding, not the production
  transport.
- [Page objects](../../../source-rs/kernel/contracts/memory.rs) support private
  writable storage, frozen objects, and reusable single-writer backing with
  typed, transferable read-only views. The
  [platform mailbox proof](../../../source-rs/platform/libraries/user-runtime/memory/shared/README.md)
  sends bounded payloads over two buffers and notifications on x86-64 and ARM64,
  testing malformed headers, backpressure, mapping protections, and retained
  funding. Arbitrary multi-writer mapping is not implemented.
- The [shared service connection](../../../source-rs/platform/libraries/user-runtime/connection/README.md)
  carries F5 physical input to the root matrix and root display commands plus
  immutable image grants to the display provider. It adds explicit setup,
  request correlation, mixed notification/lifetime waits, and failed-connection
  retirement. Its immutable attachment extension ties a shared frame to a typed
  grant, bounds incomplete custody, and keeps backing alive across peer death;
  display and both root/storage links use yielding clients with mixed readiness.
  The server multiplexes independently enabled control and data streams,
  including owner-supplied reconnectable links, carrying scoped storage,
  immutable bulk replies, and provider replacement. Stock matrices use shared
  connections for separate parent storage streams, including nested binding
  refresh and bulk forwarding; dynamic slot replacement rejects old
  incarnations, and setup-only notification rights release after delegation.
  Omega-facing app storage and the independent Split host share this boundary
  with persistent request sequences and funded notifications. An opt-in
  four-call pipeline exercises out-of-order replies and bounded backpressure,
  while ordinary clients still issue one call at a time. Recursive interaction,
  rendering, and other services remain to migrate; this is neither a
  coordination service nor proof of full desktop migration.
- [Omega boot](../../../source/kernel/boot/uefi/README.md) tests early memory
  ownership and mappings, not this cross-process service.

Wire formats, concrete matching and registration APIs, crash recovery,
shared-buffer layouts, and Omega providers remain engineering work. Exact
path-identity semantics need specification before implementation freezes. The
kernel-copied message ABI is not ratified. Notifications have their own accepted
contract, while individual application protocols still must define publication,
cancellation, grant acceptance, and recovery. Remote networking and durable
capabilities sit outside this local IPC contract. See the
[implementation outcome](../../../TASKS_RUST.md#shared-memory-ipc-and-notification-outcome).
