# Ordinary application channels

This page covers copied-channel controls and shared-service guest tests. The
[IPC](../../../../wiki/spec/communication/ipc.md) and
[notification](../../../../wiki/spec/execution/notifications.md) specs put payload
protocols in shared-memory libraries and keep grant transfer, mapping, and parking in the
kernel. The
[migration outcome](../../../../TASKS_RUST.md#shared-memory-ipc-and-notification-outcome)
must preserve the transfer and permission tests below without turning copied-queue
syscalls into a second permanent transport. The notification and connection proofs below
test wakeups, shared payloads, and exact grant ownership.

Run from the repository root:

```powershell
python tools/boot-harness-rs/run.py --ipc-test --timeout 90
python tools/boot-harness-rs/run.py --ipc-test --release --timeout 90
```

This headless profile tests runtime channel creation and endpoint transfer between
ordinary apps. Its [profile](../../../../tools/boot-harness-rs/profiles/channels.json)
reserves worker and recursive-supervisor instances of one binary with parent/worker boot
links. The initial account's 50 ms CPU burst refills at 50% of one CPU and caps the whole
fixture through recursive loans. Request and reply channels are created dynamically—no
matrix, registry, driver, or PID lookup is involved. Logs go to
`build/boot-harness-rs/channels-test/serial.log`.

## Follow the exchange

[main.rs](main.rs) picks a role. The parent [suite](scenario.rs) runs resource,
[delivery](delivery/delivery.rs), sponsorship, startup, and recursive-tree tests
(delivery owns [worker.rs](delivery/worker.rs)). The
[shared connection suite](connection/connection.rs) includes
[yielding client setup](connection/opening.rs), where a child calls its parent before
accepting control so the parent must keep serving while opening that link, plus
partial-phase failures and abandoned handoffs checking exact refunds and surviving
published backing. The parent starts the worker, creates two one-way channels, and sends
the worker its request receiver and reply sender over their bootstrap link so the worker
can reply directly. The [startup scenario](startup/startup.rs) repeats that with both
endpoints already installed before `main`. The [tree scenario](tree/tree.rs) lends launch
grants down three instances of [node.rs](tree/node.rs). The
[reply-retention worker](replies.rs) fills response queues, checks ordering and
backpressure, replaces a connection with a retained old reply, and exceeds the two-call
cap—verifying stale replies never reach or drop replacements, excess pipelining drops
only that client, the server reports the last disconnect before control-only wait, and
channels reclaim cleanly.

Public APIs live in
[user-runtime IPC](../../../platform/libraries/user-runtime/ipc/ipc.rs) and
[channels.rs](../../../platform/libraries/user-runtime/ipc/channels.rs), trapping through
[syscalls.rs](../../../kernel/core/user_tasks/syscalls/syscalls.rs) to
[checked IPC copies](../../../kernel/core/user_tasks/syscalls/ipc/ipc.rs). The pure
[kernel model](../../../kernel/core/ipc/ipc.rs) handles checks, transfer reservation, and
commit via [grants.rs](../../../kernel/core/ipc/grants.rs),
[channels.rs](../../../kernel/core/ipc/channels.rs), and
[lifecycle.rs](../../../kernel/core/ipc/lifecycle.rs).

```rust,ignore
let (requests, worker_input) = ipc::channel()?;
let (worker_output, answers) = ipc::channel()?;
bootstrap.send_with(b"requests", worker_input)?;
// Protocol waits for the worker to receive before sending the next attachment.
bootstrap.send_with(b"answers", worker_output)?;
requests.send(b"work")?;
// Worker obtains installed Handles with receive_with(), then replies on worker_output.
```

## Initial child environment

A parent can pass an ordered bundle of up to five dynamic endpoints:

```rust,ignore
let (requests, worker_input) = ipc::channel()?;
let (worker_output, answers) = ipc::channel()?;
let child = launch.spawn_with(argument, &[worker_input, worker_output])?;
requests.send(b"work")?;
```

A child opts into the environment entry point like this:

```rust,ignore
cathedral_user_runtime::entry_with_environment!(main);
fn main(role: u64, argument: u64, environment: task::Environment) -> u64 {
    let input = environment.endpoint(0).expect("request receiver");
    let output = environment.endpoint(1).expect("reply sender");
    // Receive requests and send replies using these already-installed handles.
    0
}
```

The app protocol defines bundle order and meaning; the kernel sees only endpoint rights.
It checks the full bundle, loads and maps the executable, and moves all endpoints before
the child executes its first instruction. Duplicate, stale, unauthorized, or
queued-receive handles reject the bundle; bad records, busy slots, name exhaustion, or
ELF/frame failures leave every endpoint with the parent for retry. Success removes the
parent's names while preserving transferred rights.

Follow [launch.rs](../../../platform/libraries/user-runtime/task/launch.rs) through
[syscall staging](../../../kernel/core/user_tasks/syscalls/tasks/launch.rs) to
[boot-context admission](../../../kernel/core/user_tasks/lifecycle/lifecycle.rs) and
[whole-bundle commit](../../../kernel/core/ipc/initial/initial.rs). The syscall copies a
56-byte record (argument, count, five names; unused words zero) before blocking the
parent. Commit runs on the single boot CPU with interrupts masked so no task sees a
partial bundle, and IPC arenas never grow at launch.

`Environment::load` reads a 48-byte local startup snapshot (count and five names) without
enumerating parent grants, looking up providers, or reinstalling handles; reading after
closing or moving returns the now-stale name, and task exit clears the snapshot.

This supplements boot links and clock/device grants without describing all process
authority. `entry!` and `Launch::spawn` still work with empty bundles, and launch grants
still fix executable and child slot. Next comes recursive launch lending.

## Recursive child admission

```rust,ignore
let child = launch.spawn_tree(argument, &[input, output], &[worker_budget])?;
// Child uses Launch::at(0) to admit its worker, with the same API.
```

Callers choose idle launch grants to lend—each is one concurrent child slot with a fixed
executable, first argument, admission frame cap, and per-slot device/clock/page grants.
Borrowers can launch, wait, cancel, restart, or re-lend unused grants without changing
images or ceilings. Launch and consenting peer must belong to the same lender. Busy
slots, uncollected outcomes, duplicates, foreign/stale grants, and cycles fail upfront.

The spawn-tree record is fixed at 176 bytes (up to 14 loans) independent of task-arena
size, separate from dynamic reservations; the tree probe passes nonzero trailing bytes
after that record to catch accidental ABI growth.

Endpoint moves and launch loans commit together after mapping; failure preserves all
endpoints, launches, and ports. Success removes the lender's launch and peer rights.
`Launch::at` and `Port::at` list current grants in reserved slot order (separate from the
endpoint-only `Environment` snapshot).

Exit, fault, or cancel tears down the entire owned subtree before wait/cancel returns,
returning loans to the nearest surviving lender after physical cleanup with fresh names
(reacquired via `Launch::at`; old handles and outcomes never revive, and dead
intermediate lenders are skipped). Already-moved dynamic endpoints keep their own
lifetime rules.

Follow [launch.rs](../../../platform/libraries/user-runtime/task/launch.rs),
[lifecycle.rs](../../../kernel/core/user_tasks/lifecycle/lifecycle.rs),
[whole-loan validation](../../../kernel/core/user_tasks/lifecycle/delegation.rs), and
[loan lifetime](../../../kernel/core/user_tasks/lifecycle/supervision/delegation.rs).
Syscall 40 takes the 56-byte endpoint prefix plus a count and 11 launch names (152 bytes;
unused words/flags zero), reserving fresh return names before mapping so teardown cannot
fail from name exhaustion.

This is a finite launch-budget lab, not arbitrary ELF loading, manifest resolution, or
general RAM/CPU subdivision. The [scheduler](../../../kernel/core/scheduler/README.md)
nests CPU turns under the current launch owner (loans subdivide the borrower's turns and
return on cleanup), and configured burst/refill caps charge every current ancestor with
debt surviving restarts—neither guarantees reserved CPU. Boot reserves task slots, and
requiring recipients' slots to precede lent slots keeps cancellation acyclic. IPC channel
reservations stay on persistent launch accounts, and shared mappings or moved endpoints
can outlive their creator. The matrix service uses these loans in its
[integrated proof](../../matrix/CHARTER.md); lifetime and loan-return policy remain open
in [OWNER_QUESTIONS.md](../../../../OWNER_QUESTIONS.md).

## Experimental contract

IPC handles are process-local names resolved by the scheduler's caller identity (never a
syscall PID) with no global slot, index, or epoch fields. Matching numbers across
processes can name different rights, raw bytes confer nothing, and closed/moved names
never repeat in a session (even after slot replacement); raw names are not persistent
across reboots. Boot enumeration lists only boot grants.

`send_with` moves one dynamic endpoint after validating queue space, attachment, and
recipient capacity, leaving everything intact on failure. Success invalidates sender
copies and places a hidden grant in kernel escrow. `receive_with` checks the full
writable output buffer before dequeuing and installing the handle; guessing the name does
nothing, and plain `receive` returns `TOO_SMALL` without consuming capability messages.

Moved endpoints can forward across authorized channels with no special service privilege.
Boot endpoints cannot move; dynamic endpoints cannot yet duplicate or revoke separately
(authority transfers rather than forming a revocable tree). Moving a receive handle with
queued data returns `BUSY`, and sending a channel's end through itself returns `DENIED`
to avoid unreachable receive cycles. Escrow teardown runs iteratively without kernel
stack recursion.

Closing a sender drains queued messages before `PEER_CLOSED`; closing a receiver drops
queued payloads and closes unaccepted attachments. Accepted moves survive sender death
(even in escrow), while receiver death, boot revocation, or replacement discards
unaccepted attachments without restoring sender names. Process exit closes all owned and
escrowed grants; closing both ends frees the channel slot. These are lab queue rules, not
the final notification spec—migration must preserve exact transfer and rejection rules
while moving payload policy to shared-memory libraries.

## Bounds and remaining work

The lab has 32 boot endpoint slots and 36 dynamic one-way channels (one 64-byte message
and one attachment each). Each task holds or reserves up to 24 dynamic grants including
escrow. Each account reserves four channels by default (`ipc_channels` in 0..32); all
accounts (including dormant children) must fit in 36, enforced upfront so no account can
steal another's reservation. Creation also needs two handle slots and fresh names,
returning `NO_MEMORY` cleanly on exhaustion.

Channels stay charged to their original account across endpoint moves, creator death, and
replacement until both ends close—so retained receivers can exhaust a replacement
creator's budget without hurting siblings. IPC storage preallocates at session admission;
runtime calls never allocate.

[`ipc::budget()`](../../../platform/libraries/user-runtime/ipc/budget.rs) (syscall 41)
copies four little-endian u64 words (channel limit/charge, handle limit/charge) into a
32-byte buffer with zero reserved args and no task selector or global counts.

Backed accounts are a lab mechanism, not final sponsorship: transfers do not move
funding, and loan returns keep active charges. CPU, shared hardware, and clocks still
expose timing. Devices, shared pages, and launch grants cannot move via this call.
`receive_with` blocks (use clock-authorized `wait_many` beforehand); each channel has one
receiver and one thread per process.

Next: resolve manifests into connections and generalize beyond fixed executable slots.
Apps can already build typed environments over ordered startup endpoints.

## Evidence

[Sponsorship](sponsorship/sponsorship.rs) restarts [worker.rs](sponsorship/worker.rs) eight
times while keeping its channels, checks the ninth creation fails while a sibling fills
its own quota, closes one channel to restore capacity, and repeats after cleanup.
[Kernel accounting](../../../kernel/core/ipc/budget/budget.rs) and
[tests.rs](../../../kernel/core/ipc/budget/tests.rs) fill all 32 reserved channels and
test escrow charges, creator death, discard, and refunds.

QEMU runs 32 exchanges and 16 cancels with escrowed endpoints, exhausts/reuses channel
quotas, parks/wakes capability receives, verifies raw-name denial, sender invalidation,
post-exit reply survival, and queue preservation on bad output buffers;
[probes.rs](delivery/probes.rs) tests malformed records.

The startup suite adds 16 bundled exchanges, 8 cancels, empty/4-entry bundles, bad
pointers/counts/trailing words, busy launches, duplicate/bad tail handles, queued
receivers, and non-reviving snapshots. Recursive tests run 16 subtree cycles covering
ancestor cancel, parent exit with live children, inner restart, surviving sibling, hidden
omitted launches, stale names, busy loans, malformed records, and a leaf-only check
channel closing before ancestor wait returns. Supervision smoke mixes plain, endpoint,
and loan launches with bad ELFs and frame caps 0, 1, and 10, checking intact grants and
restored baselines. [Initial-bundle tests](../../../kernel/core/ipc/initial/tests.rs)
verify atomic refusal, ordering, name exhaustion, slot reuse, and cleanup.

[Host policy tests](../../../kernel/core/ipc/tests/channels.rs) verify exhaustion,
forwarding, sender/receiver exit, nested escrow discard, self/cyclic moves, revocation,
replacement, and full cleanup; grant-table tests verify name exhaustion and isolation.
Smoke and matrix tests exercise boot links through the same grant tables.

[Resource subdivision](resources/resources.rs) runs first, splitting, exhausting, and
reclaiming page and channel budgets across nested tasks; see
[kernel accounting](../../../kernel/core/user_tasks/resources/README.md).

`admission.json` runs standalone pure-Omega
[dynamic admission](../../../../source/distribution/lab/admission/process/admission.omg)
with code grants separate from five unbound accounts; see
[admission pool](../../../kernel/core/user_tasks/admission/pool/README.md).

## Notification proof

[Shared payload proof](shared/shared.rs) tests variable-sized request/reply, backpressure,
hostile headers, typed grants, RO/NX faults, and post-exit funding over two reusable
buffers and [mailbox.rs](../../../platform/libraries/user-runtime/mailbox.rs) (a
transport proof, not the desktop path).

[notifications.rs](notifications/notifications.rs) runs 64 payload-free signal/wait round
trips after one-time typed right setup, plus two-worker wake-one/all, terminal outcomes,
parked-task exit, and creator-replacement funding; see
[kernel notifications](../../../kernel/core/notifications/README.md).
[Connection proof](connection/connection.rs) tests shared payloads, immutable grants, and
replacement via user-runtime; [capacity.rs](connection/capacity.rs) holds six streams
live, checks setup-right cleanup, refuses excess, and refunds all resources (profile
funds 32 owner channel/notification slots—10 queues, 6 connection notifications, 10 extra
notifications, 6 spare—plus 6 worker notifications to hit handle caps before object
funding, with queue exhaustion derived from the profile).
[Replacement](connection/replacement.rs) tests preselected empty slots, remove/reinstall,
and late old-instance object replies including queued pipeline replies.
[Pipeline](connection/pipeline.rs) tests four concurrent calls, backpressure,
out-of-order replies, render/input separation, attachments, peer exit, and unselected
refusal. See
[ordinary consumers and evidence](../../../platform/libraries/user-runtime/connection/README.md#ordinary-consumers-and-evidence)
for desktop migration.

[Notification grants](connection/notification_grants.rs) test shared typed replies, a
wait-only hint surviving unrelated replies, coalescing, guard cleanup, wrong API kinds,
and metadata exhaustion/reuse.
[Notification faults](connection/notification_faults.rs) test wrong IDs/kinds, incomplete
halves, delayed grants, and post-commit signal failure—keeping provider source rights and
refunding everything—plus nonblocking syscall validation without consuming escrow.

[Capacity](connection/capacity.rs) also funds 20 live streams, tests readiness at index
47, bad final entries after an earlier ready source, metadata exhaustion, and exact
refunds (profile funds 64 private/reader pages and 96 channel/notification objects,
moving peer pairs at launch to avoid endpoint-handle caps and holding wait-only rights on
extra notifications until final release).

[Owner failure isolation](connection/owner_failure/owner_failure.rs) keeps a shared
client running across copied closure, bad/unsupported setup, expiry after writer grant,
disconnect, and pending replies (pausing owner reads to surface closure on publish),
checks replacement rejecting old replies, sender retention on refused endpoint moves,
deadline-only waits after retirement, bad caller interests, and exact refunds while
unselected control still propagates errors.
