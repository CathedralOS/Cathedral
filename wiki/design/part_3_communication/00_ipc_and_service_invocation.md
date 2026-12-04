# Chapter 00: IPC & Service Invocation

The accepted contracts are [coordination and shared-memory IPC](../../spec/communication/ipc.md) and [notifications and parking](../../spec/execution/notifications.md), ratified on 2026-10-24. This chapter explains that split without freezing syscall names, ring layouts, or service wire ABIs.

## Two responsibilities, one communication model

Shared memory moves data; capability-controlled kernel notifications wake waiters. Queues, mailboxes, pipes, request/reply, publication, backpressure, and cancellation are library protocols over those two primitives, not an ever-growing catalog of kernel transports.

| Owner | Responsibility |
| --- | --- |
| Kernel / mapping provider | Authorized backing, mappings, grants, isolation, notification objects, parking and resource accounting |
| Platform libraries | Shared layouts, atomic publication, slot custody, queues, request/reply and connection lifecycle |
| Services / distribution | Accepted requests, ongoing permission checks, cancellation policy, quotas and recovery |

Existing Rust kernel-copied channels are temporary scaffolding, not a second production transport. Libraries may still copy from shared memory into private storage whenever they need stable data from an untrusted writer. Kernel mediation covers authority transfer, not arbitrary payloads.

## Bootstrap, then service-owned protocols

Each child starts with an established **Matrix connection** retrieved via syscall. The matrix broker resolves declared imports — not necessarily as a separate process or global name registry — and parent-funded bootstrap backing avoids needing an allocator before opening one.

The accepted [setup and resource-offer rules](../../spec/communication/ipc.md#matrix-access-and-connection-setup) follow this flow (mechanisms, not final API names):

```text
Parent: provision/fund/init Matrix connector; install child rights; start child.
Child: retrieve established Matrix connection; request its allocator import.
Matrix/provider: provision allocator connector using existing allocation authority.
Matrix/provider: register recipient-bound grants; reply with allocator-connection offer.
Child: accept offered mappings/notification rights; establish allocator connection.
Child: use allocator; later connections can use backing the child now provisions.
```

An offer reference is neither backing nor a sender pointer: the kernel checks its recorded recipient and rights before installing local handles and mappings. Each service defines its own shared-buffer layout and protocol using ordinary data — `boundary data` is not required just because bytes cross processes. Validity and synchronization always come from an explicit check or admitted provider contract, never from casts or assuming both peers use Omega.

A one-shot handoff needs no ring or transport header: allocate, initialize, freeze read-only, offer backing, accept/map, read, and release (with stability guaranteed if any writer remains). Reusable mailboxes add publication, acknowledgement, and backpressure over the same grant primitive.

## Reusable notification-driven exchange

Connections set up shared backing and notification rights; peers can map the same physical backing at different virtual addresses using offsets or indices instead of raw pointers.

A notification is a kernel object with separate wait and signal rights installed only through grant acceptance. Copying a sender's handle number into shared memory grants nothing; holding a shared page, PID, or guessed ID never authorizes waking another process.

Connections usually allocate notifications once at setup, avoiding per-message wakeup IDs (though libraries may create per-request notifications for independent lifetimes).

Conceptual request/reply (not literal Omega syntax):

```text
Client:                              Server:
                                     wait(request_ready)
repeat:                              repeat:
    write and publish request            acquire and consume request
    signal_and_wait(                      do the requested work
        request_ready, reply_ready)       write and publish reply
    acquire and consume reply            signal_and_wait(
                                             reply_ready, request_ready)
```

Client holds signal(`request_ready`) and wait(`reply_ready`); server holds the reverse. Both names denote the same kernel objects regardless of local handle numbers.

`signal_and_wait` takes two handles after userspace publishes the payload. Early signals stay pending so immediate replies never strand callers; coalescing is allowed because queue state records real work, and waiters recheck their predicate on wakeup. Standalone signal and wait handle non-alternating paths, while the combined call trims syscalls without introducing a new IPC model or forcing immediate CPU handoff.

## Publication and custody

Mailboxes reserve a slot, write, publish (ending incompatible write custody), acquire a read lease, and release for reuse. Notifications neither prove publication nor allow exclusive mutable borrows to survive handoff.

Libraries provide release/acquire ordering and race-free predicate waits. Cross-process atomics require compatible mapping attributes, alignment, and widths — never a hidden process-private lock fallback. Shared memory alone never solves peer crashes, queue bounds, or reclamation.

One-to-one, many-to-one, work-stealing, and broadcast queues are all library protocols. Signal-one and signal-all wake waiters without promising FIFO fairness; dedicated consumers can use separate notifications.

## Trust and stable contents

Two peers both being written in Omega does not guarantee matching providers, mappings, or protocols. A checked handoff must account for all aliases and both sides' custody, or admit the gap explicitly.

If a peer keeps write access, it can mutate bytes after validation. Copy into private memory first, or revoke write access with full coherence acknowledgement, before claiming stable contents. Pixel streams may allow tearing where values cannot steer memory access, while lengths, offsets, and tags still require sound validation.

## Lifetime, failure and authority

Closing a notification wakes its waiters; cancellation and deadlines end only that wait without undoing committed signals or running work. Combined calls distinguish pre-signal rejection from wait failure, while libraries handle draining, stale replies, and timeouts.

Peer death is authenticated only through an explicit lifecycle link — one holder dying never silently closes everyone else's notifications or mappings, and notification rights stay independent of memory rights.

Revocation must control the actual enforcement point: invalidating a handle blocks future calls but never unmaps live memory or erases copied bytes. Graceful drain and hard mapping revocation are distinct owner-chosen contracts.

Retained backing and wait registrations stay billed until released; death or handle transfer never cancels charges without authorized funding acceptance, and closing a connection never invalidates an active independent borrow.

## Reaching a service

A service connection pairs authorized backing and notifications with a library protocol; the kernel stays agnostic to schemas, app names, and singletons.

Scoped brokers introduce peers under supplied authority without keeping control over accepted rights afterward. Filtering services still run their own checks — shared memory never bypasses policy or exposes ancestor data.

Passing a capability requires installation and acceptance in the recipient's authority table; raw numbers in payload buffers confer nothing. Libraries must separate publication, acceptance, and completion, retaining custody on partial failure without letting notification closure retract accepted rights.

Hardware isolation stays governed by the [program isolation contract](../../spec/execution/isolation.md); this chapter does not revive PCC-based SAS invocation, and remote networking adapts service contracts separately rather than turning local shared memory into a network transport.

## Self-coordination, not general endpoint discovery

The accepted [identity rules](../../spec/communication/ipc.md#scoped-participation-and-identity) let related instances coordinate through `{ executable restriction, location restriction, endpoint }` (matching executable contents, authorized path, or both). The endpoint name is a public rendezvous label, never a secret; the environment verifies launch facts within supplied authority, and endpoints lacking both restrictions fail closed.

Live registration atomically elects the first incarnation and holds it until confirmed death — timeouts never elect rivals. A second launch can exit or hand work to the existing instance, though launch admission does not yet block starting the second process. This is neither a persistent lockfile nor a general service-discovery API.

## Proposals outside that settlement

An authenticated launch-realm association could separate boot-assigned realms from folder-picker grants, but has not replaced executable/path checks. Introductions between unrelated apps likewise remain unsettled beyond supplied services and custom hosts.

Transparent pass-through routing to reuse upstream providers in nested environments is not ratified: exposing parent locators, scoping process lists, and mapping exit to disconnection raise open authority and disclosure questions. Keep explicit delegation contracts in force rather than assuming cheap nesting without measurements.

## Implementation boundary

The [implementation outcome](../../../TASKS_RUST.md#shared-memory-ipc-and-notification-outcome) tracks migrating off copied queues into ordinary services. Exact ABIs, layouts, grant transactions, fast paths, and coordinated registration remain engineering work under these contracts — not grounds to add another transport.

## Related

- [[scheduler_and_resources]] — parking, wake selection and execution accounting.
- [[capability_lifecycle]] — grants, acceptance and effective withdrawal.
- [[memory_and_persistence]] — backing, mapping and reclamation.
- [[service_activation]] — scoped introductions and service admission.
- [[distributed_boundary]] — crossing hosts rather than protection domains.
