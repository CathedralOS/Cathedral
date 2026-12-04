# Notifications and parking

| Field | Value |
| --- | --- |
| Contract status | Current |
| Specification coverage | Partial |
| Implementation coverage | Partial |
| Last reviewed | 2026-10-25 |

## Ownership

The owner selected one capability-controlled notification facility for local and
cross-process parking. Shared memory carries IPC data; kernel notifications wake
waiters. A notification never delivers an application message, acquires a lock,
proves a memory invariant, or promises immediate scheduling. Libraries own
queues, mailboxes, request/reply protocols, publication, and backpressure. See
[coordination and IPC](../communication/ipc.md).

The names below are semantic, not frozen syscall numbers, signatures, or source
syntax. One facility provides `signal`, `wait`, and combined `signal_and_wait`,
rather than separate IPC transports.

## Object creation and authority

Funded creation allocates a kernel notification object before any handles are
published. Wait and signal are separate rights, and neither implies close or
control authority. Callers delegate only rights they hold within their authority
ceiling. Acceptance installs the grant in the recipient's handle table; sending
an identifier in shared memory never installs a right.

Handles index the authenticated caller's handle table, so processes may hold
different numbers for the same object. Neither a guessed handle, claimed PID,
nor shared page lets a caller signal an unrelated object. Same-process calls
follow the same rule: threads may share a process handle table, but matching
PIDs grant no object authority. Retired handles never name replacement objects
after slot reuse.

Connections typically create notification rights once and reuse them instead of
allocating a fresh wakeup ID per wait, though libraries may use per-request
objects when independent lifetimes help.

## Remembered signals and wait registration

Each live object holds a pending flag and registered waiters. The pending flag
coalesces—it is neither a message count nor an unbounded queue. Signals and wait
registrations serialize against that state:

- `wait` consumes a pending flag and returns Signaled, or registers and parks
  the caller. No window exists where an intervening signal can be lost.
- Signal-one wakes one registered waiter if any exist; otherwise it sets the
  pending flag. Waiter selection carries no FIFO or fairness guarantee.
- Signal-all wakes all currently registered waiters if any exist; otherwise it
  sets the pending flag. It grants no lasting entitlement to future waits.
- Repeated signals while pending may coalesce. Once a signal wakes a waiter, it
  is not kept pending for a later waiter.

Dedicated consumers use their own notification. Broadcast and work-distribution
libraries pick signal-one or signal-all and maintain their own message counts,
epochs, and cursors. A wakeup only signals the caller to recheck its predicate,
as another consumer may have already taken the work. Libraries must coordinate
predicate checks, publication, and waits so coalescing cannot strand ready work.

Publication uses the shared protocol's release/acquire ordering; a notification
never substitutes for memory ordering or payload custody. Cross-process atomics
on shared physical backing need compatible mapping attributes, alignment, widths,
and true interprocess hardware support—a process-private fallback lock does not
qualify. Virtual addresses need not match.

## Combined signal and wait

`signal_and_wait(peer_signal, own_wait)` signals the peer's notification and
waits on the caller's notification under the same rules as the separate calls.
The kernel validates both rights before committing the signal. Both operands are
notification rights, not an IPC page pointer, message, or buffer layout, and the
call never creates or publishes a wakeup ID on the caller's behalf.

Publish the payload before calling `signal_and_wait`. The kernel retains any
signal arriving for the caller before its wait registers. A direct scheduler
handoff is an optional optimization, not a semantic or latency guarantee.
Request/reply exchanges need no user code between signal and wait.

Once the signal commits, a later timeout, closure, or cancellation on the wait
never undoes it. Results must distinguish failure before signalling from a
committed signal followed by a wait outcome, so callers never mistake a
timed-out reply for an unsent request. Each wait completes once even when
signal, closure, and deadline race; the kernel resolves races at defined commit
points rather than returning multiple outcomes.

Example protocol, after authorized connection setup (pseudocode):

```text
Client owns: signal(request_ready), wait(reply_ready)
Server owns: wait(request_ready), signal(reply_ready)

Client:                              Server:
                                     wait(request_ready)
repeat:                              repeat:
    write and publish request            acquire and consume request
    signal_and_wait(                      perform work
        request_ready, reply_ready)       write and publish reply
    acquire and consume reply            signal_and_wait(
                                             reply_ready, request_ready)
```

The client's first signal starts the loop. Early replies and early next requests
stay pending if the receiver has not parked yet. The library handles errors,
request correlation, and stale replies. Standalone `signal` suits a sender that
keeps working; standalone `wait` handles the server's initial wait. Callers must
end any exclusive mutable borrow before publication when it would conflict with
peer access to that slot.

## Closure, cancellation and revocation

Closing an object under control authority blocks further signals and waits and
completes registered waits as Closed. Dropping one handle does not close the
shared object. Cancellation or a deadline ends only that wait, not the object or
application request; other waiters keep their rights. Revoking a wait grant must
also resolve waits registered through it with an authority-loss outcome instead
of parking them forever.

Processes observe peer death through an explicit lifecycle relationship, never
by inferring it from silence or another process sharing a page exiting. A
connection owner may use that relationship to close or signal notifications, but
ending communication neither revokes independent grants nor cancels active work.

Revocation is a claim about actual enforcement, not just a table update. The
authority owner states what it stops—future admission, a pending wait, or mapped
access. A hard revoke finishes only once the promised withdrawal takes effect; a
soft drain or timeout policy is a separate explicit contract. No universal rule
governs whether admitted work finishes or aborts. Committed signals and
completed application effects are never undone. Safe-language views and backing
custody follow the mapping contract.

## Funding and implementation acceptance

Notification objects, wait registrations, and retained backing consume
explicitly funded resources. Charges survive handle transfer, creator death, and
replacement until the resource is actually released. Transferring funding needs
explicit funded acceptance rather than moving a handle; an accepting peer must
know what retention obligations it takes on. Closing a wait never releases
independent backing pins.

The Rust [notification primitive and ordinary-worker proof](../../../source-rs/kernel/core/notifications/README.md)
implements bounded notification objects, separate rights, checked grant handoff,
remembered signals, combined calls, and lifetime completion, with live round
trips exchanging notifications. The [shared mailbox proof](../../../source-rs/platform/libraries/user-runtime/memory/shared/README.md)
moves real payloads over those notifications on x86-64 and ARM64. The
[first service connection](../../../source-rs/platform/libraries/user-runtime/connection/README.md)
uses non-consuming mixed readiness waits for the F5 physical-input/root-matrix
link. Broader desktop migration stays open, and old copied-channel tests are not
evidence for it. Complete implementation must prove early signals,
signal/register races, coalescing, wake-one/all, combined-call failure phases,
closure/cancellation/deadline races, denied unrelated signals, stale handles,
authorized cross-process transfer, and charge conservation through death and
release. A shared-memory ping-pong must run alongside ordinary desktop services
without kernel payload copying. Track work in
[the Rust queue](../../../TASKS_RUST.md#shared-memory-ipc-and-notification-outcome).
