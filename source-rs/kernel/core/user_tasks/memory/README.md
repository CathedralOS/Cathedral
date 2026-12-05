# Page objects and local mappings

Start at [memory.rs](memory.rs): traps defer mapping and allocation work to the boot
stack. [Regions](regions/regions.rs) own names, quotas, and object lifetime;
[readers](regions/readers.rs) separate read rights from virtual mappings.
[Objects](objects.rs) handle freeze, map, and unmap; [retirement](retirement.rs) removes
aliases before freeing physical frames. [References](references.rs) clean up dropped
executable references; [escrow](escrow.rs) holds discarded IPC attachments until cleanup.

`SHARE_MUTABLE` permanently marks live single-writer backing as distinct from frozen
objects. The producer keeps RW/NX; typed shared-view transfers install only RO/NX rights
and cannot be received as immutable images. Both modes share one funded lifetime and
escrow arena. Mapping checks the mode even for an existing mapping; freeze and executable
loading reject mutable backing. See the
[runtime and mailbox](../../../../platform/libraries/user-runtime/memory/shared/README.md)
for publication and hostile-writer rules. This does not add multi-writer sharing or
replace ordinary service transport.

[Allocation](allocation.rs) reserves funding once and zeroes at most eight pages per
boot-stack step. The caller stays blocked and the region stays unmapped until every page
is ready. Cancellation refunds the unbacked reservation and frees allocated pages before
slot reuse. See [deferred work](../execution/deferred/README.md) for scheduling,
interrupt windows, and remaining non-preemptible paths.

Backing cleanup frees at most eight frames per visit. Explicit release removes the
caller's mapping first and blocks until final frame cleanup finishes. Task exit inherits
any pending release; allocation failure or exit refunds the unbacked reservation once and
frees initialized pages in batches. A retiring region keeps its metadata slot and full
logical quota until finished, while physical funding returns to its sponsor batch by
batch. Other tasks can run memory calls between visits.

Executable-reference cleanup rotates across pending objects. IPC discard takes a finite
snapshot and cleans one object at a time while later discards wait in IPC. Both paths
keep unpublished reader slots reserved across receiver exit so a stale discard bit cannot
hit a reused slot. Once a slot is consumed, it can be reused while the old object's
backing finishes freeing. Each path has its own eight-frame budget per visit, not a
shared eight-frame cap per boot turn. Unmapping stays atomic and always finishes before
frames are freed.

## Transfer contract

`Private::freeze` consumes write access and returns an immutable `Object`.
`Handle::send_memory` sends up to 64 metadata bytes plus a copied read right on an
ordinary channel while the sender keeps its own right. The receiver gets a fresh,
unmapped local handle through `receive_memory` or `try_receive_memory`. Holding or
forwarding that handle never maps or copies backing bytes. `Object::map` installs RO/NX
pages; `unmap` removes only the local mapping; dropping the object releases the read
right. Neither unmap nor sender exit revokes other holders' rights. Only the last
reference frees backing.

[The syscall transaction](../syscalls/ipc/capabilities.rs) checks the user packet,
endpoint, and free queue slot before reserving recipient quota. Commit is then infallible
on the single-CPU kernel. The queue holds an escrow reference that the receiver cannot
access until checked copyout succeeds. Wrong attachment types and bad output buffers keep
the message queued. [IPC teardown](../../ipc/lifecycle.rs) hands discarded escrow to the
deferred memory owner, including discards along an escrowed endpoint chain.

The wire packet matches endpoint transfer: length and local handle as two little-endian
u64 words, then 64 payload bytes. Memory and endpoint transfers use separate receive
calls; plain messages work with either. A raw handle integer in message bytes grants
nothing. These are experimental syscalls 56 through 61 in
[the shared ABI](../../../contracts/user.rs), not stable OS APIs.

## Funding and limits

Backing stays charged to its original persistent account even after the producer exits or
drops its handle. Each copied read right charges the recipient's reader-page quota and
one reader-capability slot whether queued, mapped, or unmapped. Multiple rights to the
same object each carry their own charge. Unmapping frees only a virtual slot, not the
capability or page reservation. An object holds up to 128 pages; private and reader
budgets cover multiple objects so matrices can pin images and lend budget downward.
Current per-task and global limits live in the
[memory contract](../../../contracts/memory.rs). Forwarding allocates no extra frames. A
retained reader can block returning or reassigning its sponsor's funding.

Read rights can be forwarded further. This does not implement revocable reads, writable
sharing, ownership transfer, or sponsor migration. Boot-link `seal`/`accept_from` remains
only as a compatibility path for older storage and rendering fixtures, keeping its
single-reader completion rule.

## Evidence and consumers

[Host transaction tests](regions/transfer_test.rs) verify lifetime, sponsor charges,
recipient quota exhaustion, unpublished handles, independent mappings, type mismatches,
and nested queue discard. The [boot proof](../../../boot/uefi/lab/shared_memory.rs) runs
[three ordinary programs](../../../../distribution/lab/shared-memory/main.rs) on x86-64
and ARM64: A produces one page, B forwards it unmapped, and C maps it after A and B exit.
It checks repeated map/unmap, invalid copyout, queued discard, reader write faults, and
full frame and heap cleanup.

The [retirement suite](retirement_tests/retirement_tests.rs) tests max-size release,
death during release, competing allocation, two pending discard batches, receiver exit,
and reader-slot reuse against real frames on both ISAs, verifying frame limits and
funding conservation on every visit. The [allocation sweep](rollback.rs) fails every
frame limit and cancels at every partial batch;
[reference retirement](references_test.rs) drains 140 references across 70 objects while
keeping a live owner's sealed mapping. The sweep also seals and unmaps max-size aliases
in every guarded slot, including slots crossing leaf tables.
[ISA range edits](../../../arch/README.md) walk each leaf table once; PTE updates and the
core ledger update remain atomic with backing pinned throughout, keeping publication and
refund order unchanged. Runtime mapping checks the full range before writing any leaf and
updates the core ledger only on success. The
[mapping refusal proof](../address_space/regions_test.rs) tests every collision across a
max-size range spanning two tables and rejects invalid backing, verifying clean retry and
an unchanged ledger on both CPUs.

The [matrix image path](../../../../../source/platform/libraries/matrix/world/surfaces.omg)
uses this API for retained bitmaps. Matrices clip metadata and hold unmapped read rights;
only the root compositor maps the pixels. The app owns the content and funds its
lifetime without pixel copies at intermediate matrices. Software rasterization still
reads pixels and writes scanout.
