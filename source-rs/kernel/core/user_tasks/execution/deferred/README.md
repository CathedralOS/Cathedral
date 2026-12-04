# Deferred kernel work

Start at [deferred.rs](deferred.rs): each step advances cleanup, then (once cleanup is
done) at most one child admission, one memory call, and one pending
[wait-completion batch](../waits/README.md). [The boot loop](../execution.rs) supplies
the yield boundary after each step. [Traps](../traps.rs) only route to boot—they never
touch the frame bank or build page tables on an interrupt stack.

## Pending work and lifetime

[Pending](pending.rs) keeps fixed bitmaps for admissions, memory calls, cancellations,
retired tasks, abandoned drafts, collection, and launch returns. Accepted syscalls set
their task/launch bit. Close clears pending memory calls and queued admissions before
slot reuse, and queues physical cleanup plus cancellation of live children. Cancellation
drains newly queued descendants before the first cleanup pause. Collection and loan
return wait until physical cleanup finishes. Child-to-launch routes stay fixed by
composition (including dynamic slots); lending changes owners, not child identities.
Admission rechecks peer consent after queueing: if that peer instance exited during
another step, the blocked owner gets `PEER_CLOSED` before building tables or moving
endpoints, and restarting the peer slot never revives old consent.

Admission, memory, and physical retirement rotate across set bits so low-numbered tasks
cannot starve others by requeueing; withdrawal and final collection keep increasing slot
order. Bitmaps are selection indexes only—capability and lifecycle tables remain the
source of truth. The task arena still caps at 31 slots.

Traps check maintained flags and bitmaps without scanning tasks, launches, or retired
memory words. Escrow cleanup and deferred executable-reference drops scan set bits in
bounded word arrays. Full-session conservation checks run during cleanup, not on every
return to the boot loop.

The waiter registry keeps overflow candidates from completion bursts, keeping boot work
pending so each step retries up to eight candidates without needing another interrupt.
Other paths (like task close) can also trigger wait completion in the same boot turn, so
eight is per call rather than a whole-turn cap.

## Consistent suspension

Each step returns with no exclusive session borrow, stack-local transaction, or heap lock
held. While work remains, the ISA opens a brief IRQ window before the boot loop yields to
an eligible user task. An IRQ in boot context returns to boot while work stays pending; a
boot yield may run a user task whose next trap returns to boot for the next step. Thus
runnable peers cannot starve deferred work, and deferred work need not finish before
peers run.

The IRQ window returns masked without guaranteeing every pending IRQ ran, and avoids
sleeping a full timer tick when all users are blocked. The pinned session uses the raw
`ACTIVE` pointer across suspension while the frame bank stays on the boot stack outside
trap handlers.

[Startup](../../startup/startup.rs) returns a heap-allocated session initialized in place
by [arena construction](../../startup/arena.rs) with fallible scheduler, deadline,
diagnostic, and IPC buffers, passing pointers instead of copying whole sessions on the
stack. The owner stays pinned until execution removes the switch handler and clears
`ACTIVE`, then drops its arenas normally.

## Incremental private allocation

[Allocation](../../memory/allocation.rs) reserves quota, physical frames, and a private
region once, then acquires and zeroes at most eight pages per step, keeping progress in
session state and requeueing the blocked caller. No mapping or handle publishes until all
pages finish; the caller stays blocked and no other task can see the region.

Physical accounting tracks both allocated frames and unbacked reservations, and
conservation checks verify both. Each batch charges the requester. On failure or caller
exit, cleanup refunds the unbacked part once and frees up to eight allocated frames per
visit, finishing before the dead caller's address space, funding, or slot can be reused.
Final mapping commits atomically with full rollback on error.

## Incremental executable admission

[Spawn](../../lifecycle/spawn.rs) rechecks the owner, peer consent, and startup endpoints,
then steps a private [construction](../../admission/construction.rs). Step one decodes
the image via [image.rs](../../admission/image.rs) and allocates an inactive root. Next,
x86 copies up to 64 supervisor image/heap/stack leaves per step (keeping boot flags)
while ARM64 borrows its permanent supervisor branch immediately; the ISA stores owned
ranges/cursors with no held page-table borrows, and x86 refuses to activate an unfinished
root. Later steps copy, zero, and map up to eight image/stack pages and at most 8 KiB of
file bytes per turn (a page exceeding the byte budget waits for the next turn; BSS and
stack spend only the page budget), initializing every byte once before cache sync or
mapping. Construction then reserves runtime mapping tables and maps any approved
framebuffer in batches of up to 64 leaves via
[framebuffer.rs](../../address_space/framebuffer.rs) (core tracks only the byte offset;
the ISA validates slices and sets device/cache flags, tracking only table frames). No
context or device route publishes mid-build, and the generic cursor knows segments, not
ELF. Initial boot admission runs this same engine synchronously because no users are
runnable yet. Yielding can lengthen launch latency under load—it gives peers a chance to
run rather than speeding up launches.

The launch keeps the immutable code source across steps, and the draft owns its segment
plan, cursor, root, and frame ledger with no borrowed pointers. Frames charge the child
as allocated; CPU charges the owner per step. Root, context, and moved endpoints publish
only at the final serialized commit, with delegation plans and epochs prepared after the
last yield. If a queued message makes an initial receive handle unmovable mid-load,
refusal keeps the message and handle with the owner and rolls back the draft.

On refusal, the launch keeps the first error and draft, freeing up to eight frames per
later turn (charging cleanup CPU to the requester and refunding the child) while keeping
the parent blocked and the launch busy until the last frame returns. Changing peers or
transferable handles never restart a refused draft. If the parent exits mid-rollback,
close clears the queued admission and moves the draft to ordinary abandonment, dropping
or keeping the code reference per normal loan cleanup rules.

Failure and owner/peer death free every private frame once. Owner exit aborts drafts
before returning launch capacity to a surviving ancestor (dropping the code reference
only if no lender survives). Conservation checks count both live roots and drafts.

## Incremental subtree reclamation

[Lifecycle](../../lifecycle/lifecycle.rs) withdraws authority, advances one cleanup step,
and checks conservation. [Reclamation](../../lifecycle/reclamation.rs) stops every newly
canceled descendant before yielding so none runs under a dead owner, closing endpoints,
waits, and device routes immediately (this authority pass still scans the bounded arena
atomically).

[Task withdrawal](../../lifecycle/withdrawal.rs) strips one stopped task's rights and
queues affected descendants without retrying waiters. The cancellation sweep drains all
descendants first, then runs one completion batch for surviving observers so canceled
descendants cannot dequeue data mid-sweep. Standalone close runs its own completion
batch, and final collection or boot steps retry any overflow.

Physical cleanup rotates across dead tasks. [Alias cleanup](../../memory/closing.rs)
scans up to 32 reader/region entries and removes at most one page object's mappings and
references per step (live readers keep backing after producer death). Dropping a dead
reader's last reference unmaps atomically and frees up to eight backing frames per visit,
keeping its cursor, index, and logical quota until done; canceled allocations and
interrupted releases share that eight-frame cap. After aliases clear, private image,
stack, and table frames free up to eight per step in reverse order, and abandoned drafts
also free up to eight per step. Freed frames refund their owning accounts; retirement CPU
charges the dead task and draft cleanup charges its requester. Half-retired roots can
never execute or serve checked copies.

Dead slots stay `Exited` and outcomes stay hidden until the cleanup wave ends. Final
commit collects tasks, returns launch loans, and wakes cancel callers. New admissions
wait during the wave so slots cannot recycle early or extend the wave forever, while
other tasks' memory and IPC continue. The boot loop drains work even when no user is
runnable. Final collection and conservation checks remain atomic.

## Limits and evidence

This is not a bounded-time kernel: image decoding, bare-root allocation, runtime table
reservation, final commit, authority withdrawal, final collection, initial/bare-root
rollback, final object mapping, sealing/unmapping, and heap calls still run
uninterrupted. Waiter retries batch at eight, while due-timer extraction, scheduler
deadlines, direct device wakes, and authority sweeps stay atomic. Subtree and object
backing cleanup, executable references, and IPC discard snapshots each free up to eight
frames per visit (several paths can run in one boot step). Eight pages is a practical
work slice, not a certified latency bound, and adds no priority, reservation, or ABI.

Smoke buffers phase timings in [execution timing](../timing/timing.rs) and prints them
after exit; see [timing audit](../../../scheduler/timing.md). Seal and unmap walk the
ledger once atomically, keeping unrelated mappings intact before refunding backing.

[Host tests](tests.rs) verify coalescing, fair requeueing, cancellation, reuse, dynamic
descendants, and boot/user routing. Real-frame [rollback](../../memory/rollback.rs) fails
every frame step and cancels every batch of a max-size object, verifying no mappings and
exact refunds. [Admission rollback](../../admission/rollback/rollback.rs) tests
multi-batch images, every frame cap, every phase cancel, unpublished state, zeroed BSS,
final permissions, exact refunds, and (on x86) framebuffer batching and aborts while
keeping guard/NX/RAM-copy checks. [Reference burst](../../memory/references_test.rs)
frees 140 references across 70 objects while preserving a live sealed mapping and
checking the eight-frame cap each visit.
[Object retirement](../../memory/retirement_tests/retirement_tests.rs) tests release,
death, competing allocation, two discard batches, and reader-slot reuse. Admission tests
cover owner/peer death, busy initial rights, and object-code abandonment on both ISAs.
[Refusal tests](../../admission/rollback/refusal.rs) test late errors, the eight-frame
cap, blocked parents with runnable peers between turns, intact rights/messages, retry, and
owner death mid-rollback; [authority tests](../../admission/rollback/authority.rs) keep
object code alive through partial rollback before owner withdrawal. Parent/child teardown
checks the eight-frame cap, early endpoint removal, unaffected peers, locked slots, and
exact refunds. [Lent-subtree](../../lifecycle/withdrawal_test.rs) fills all 31 slots (1
owner, 1 survivor, 29 descendants in two branches respecting loan caps) and checks one
completion batch, no canceled-child copies, upfront authority withdrawal, surviving
delivery, and full cleanup on both ISAs. IPC close scans only boot grants and the task's
dynamic slots; [host tests](../../../ipc/tests/withdrawal.rs) cover 192 dynamic channels,
a 48-grant escrow chain, discarded memory, unrelated queues, and restarts (escrow chains
and launch/link scans stay atomic). Existing smoke and desktop suites also cover IPC,
deadlines, restarts, and subtree teardown.
