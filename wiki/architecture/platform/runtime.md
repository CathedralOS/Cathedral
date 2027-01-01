# Process runtime

[Platform guide](index.md) · [Specification](../../spec/README.md)

## Omega process runtime

[Source](../../../source/platform/libraries/user-runtime/)

[Native gate issuance and hosted execution](../../spec/execution/components_and_matrices.md#native-gate-issuance-and-hosted-execution)
governs [the three closed gate domains](../../../source/platform/libraries/user-runtime/kernel.omg). Installed startup passes
the executable's syscall table to the program, as in [x86-64 entry](../../../source/platform/libraries/user-runtime/arch/x86_64/entry.S).
A parent can select synthetic providers behind the connector and virtualize
kernel operations at launch. An isolated foreign runtime may supply the ABI
itself. A hosted test can also drive application logic through a
[separate adapter](../../tools/hosted/colors.md).

[spawn_virtual](../../../source/platform/libraries/user-runtime/task/main.omg) uses the same 176-byte tree spawn and the
same native gate as [ordinary launches](../../../source/platform/libraries/user-runtime/task/main.omg). Word 7 is either a
plain loan count or a tagged descriptor. Bits 63–48 are `0x564b`, bits
47–16 are an unsigned shift in 10 ms ticks, bits 15–9 are zero, bit 8
selects diagnostic redirection and bits 7–0 hold the count (0 through 14). This encoding works for synchronous
and asynchronous tree requests. An older kernel rejects the extended count.
[Session policy](../../../source/kernel/core/session/virtualization.omg) composes
the offset at spawn. The backing scheduler and wait registry always use
physical time.

For `redirect_writes`, move a send endpoint in the first startup slot.
Each diagnostic write becomes one ordinary, nonblocking message of at
most 64 bytes. The kernel checks that sender on every write. Oversize
messages return `TOO_SMALL`, with no partial delivery. The parent must
treat the data as untrusted bytes. The channel also permits ordinary IPC.
Descendants cannot recover serial access by omitting the option. They
need their own sink to write.

Start at [main.omg](../../../source/platform/libraries/user-runtime/main.omg) to read and validate the process's installed endpoint names. [ipc/main.omg](../../../source/platform/libraries/user-runtime/ipc/main.omg) owns channel creation, bounded copied messages, receive results, and pair cleanup. [time.omg](../../../source/platform/libraries/user-runtime/time.omg) owns tick reads, wrapping deadlines, and deadline-only parking; its `stamp` read returns ticks, monotonic microseconds, and this account's CPU time using the caller's clock grant without exposing other accounts. Ordinary tick reads keep their 8-byte fast path. Elapsed minus CPU time includes waiting and preemption, while CPU time includes all other work by the caller—neither isolates one handler alone. [memory/main.omg](../../../source/platform/libraries/user-runtime/memory/main.omg) owns shared writers, accepted readers, and explicit release; [notification/main.omg](../../../source/platform/libraries/user-runtime/notification/main.omg) owns wake rights and typed handoff. Both separate local ownership from the peer's independent rights, so releasing a producer never revokes an accepted reader remotely.

[connection/main.omg](../../../source/platform/libraries/user-runtime/connection/main.omg) manages a v4 client connection: setup, bounded in-flight requests, mailbox/notification sync, and cleanup. `begin` helpers allow one unanswered request. `connect_pipeline` negotiates Rust's `cathedral.shared.pipeline.v4` hello when the provider opts in; `submit` (or `submit_bytes`) then allows two in-flight requests, returning a request ID, backpressure (nothing published), or failure. On a non-pipelined link, `submit` stays capped at one unanswered request. Replies may arrive out of order and are dispatched by `Frame.id`. Both mailbox fullness and typed-grant slot fullness return backpressure before delegating a reader, keeping the link and source intact for retry while the server keeps its ticket and backing. Failures after frame writes begin are terminal and never retried. [requests.omg](../../../source/platform/libraries/user-runtime/connection/requests.omg) tracks that two-slot table; finishing a request frees its slot, never its ID. Reading a pipelined reply also wakes the provider so releasing the mailbox cannot strand its next reply when no new request follows (best-effort; a complete final reply still succeeds after peer close). Never mix blocking call helpers onto an overlapping link; the caller's loop must dispatch all replies. Ordinary setup also supports a nonblocking two-step handshake so callers can keep serving until the peer replies.

Descend into `setup.omg` for the Rust-compatible handshake, `mailbox.omg` for sequence/ack writes, `incoming.omg` for typed-grant pairing and partial-reply timeouts, and `custody.omg` for teardown. The mailbox copies up to eight words per call: length and payload write in two steps before release publication, and receive copies prefix and tail before rechecking sequence numbers. This matches the Rust wire layout while cutting one checked write and one checked read per message (saving five kernel traps on the current x86 adapter, with no cached addresses across release or handle reuse). Requests carry up to 64 bytes (`begin_bytes` supports fixed smaller frames like the display's six words); replies carry up to 64 bytes plus an optional notification right, moved endpoint, or sealed object reader. Unsupported attachment types close the link. An outgoing request can delegate one sealed object. Providers that explicitly enable shared readers can also accept a read-only view of a live writer with `begin_shared` or `submit_shared`. The server matches both the request ID and the attachment kind. Mailbox space is checked before delegation. Failure after delegation closes the link without replay. Callers pass a fresh zero-initialized `Peer`, close it before drop, and create a new one to reconnect.

[services/main.omg](../../../source/platform/libraries/user-runtime/services/main.omg) retrieves the process's launch-established Matrix connector via `Kernel::matrix_connector` (binding it with `connection::connect_installed` with zero child-side allocation, handshake, or startup-endpoint fallback), acquires the interaction notification, and reuses that peer for later calls. `has_connector` probes whether a launch-established connector is installed. The provider grants permission; requests only name an interface and version. `acquire.omg` validates the reply and wait-right kind before saving it. [endpoints.omg](../../../source/platform/libraries/user-runtime/services/endpoints.omg) acquires one endpoint half at a time (callers must release the first half if the second fails) and exports reply validators for app-owned multiplexed waits. Refusal leaves the broker usable; malformed grants close it and free received rights. Callers supply a zero-initialized `Services` and close it even after errors. Repeat calls return the cached grant; closure is permanent (`PEER_CLOSED`), and a failed broker never returns cached success.

[connection/call.omg](../../../source/platform/libraries/user-runtime/connection/call.omg) sends once and parks until reply or terminal error. Its wake interval is not a request timeout, so a slow live provider never triggers replay or close (incomplete typed reply pairs still time out). This blocking helper does not serve owner control while waiting; callers that need responsiveness must drive begin/poll/wait in their own loop, as [Background's exchange](../../../source/distribution/applications/background/process/exchange.omg) does using `services::received` for reply validation.

[server/main.omg](../../../source/platform/libraries/user-runtime/server/main.omg) manages each accepted v4 client. Providers hold one `Server` per client and choose their own dispatch order and limits; the runtime has no global registry or matrix policy.

- `begin` takes endpoint ownership and starts setup without blocking; `begin_installed` binds pre-installed launch-established Matrix connector handles directly into the ready state with no opening IPC handshake. `begin_pipeline` (or `enable_pipeline` before the first frame arrives) opts into pipelining; a plain hello still selects single-request mode. `poll` steps [opening.omg](../../../source/platform/libraries/user-runtime/server/opening.omg) one handshake message at a time when not already ready; `accept` wraps it synchronously.
- [incoming.omg](../../../source/platform/libraries/user-runtime/server/incoming.omg) pairs a mailbox frame with its optional sealed-object grant in either order (attachments require opt-in at `begin`). Wrong kinds, duplicates, mismatches, or incomplete pairs close the link and release retained rights.
- Each pending request carries a `Ticket` bound to receiver endpoint, connection incarnation, and request ID. Delayed replies use `reply_to`, `reply_object_to`, `reply_endpoint_to`, or `reply_notification_to` and may attach one sealed object, moved endpoint, or wait right (sent before the frame). Reuse the **closed Server value** for replacement clients so its incarnation advances; never reset it while old tickets exist.
- [deferred.omg](../../../source/platform/libraries/user-runtime/server/deferred.omg) holds one request ticket and sealed input while `poll` accepts a second request. `hold` requires pipelined mode and refuses a second held request. Reply helpers settle only the named ticket, leaving the other intact. Borrow held input via `deferred::object`; replying or closing releases it. Keep calling `poll` while work is held to accept new requests or detect close.
- `Server.object` borrows current-request backing until reply or close; apps must never release it directly. Delegating it in a reply gives the peer an independent reader; publish errors after handoff close the link without replay.
- `maintain` checks liveness while holding a request. `watch` adds IPC, notification, and setup/partial deadlines to a caller-owned [waiting::Set](../../../source/platform/libraries/user-runtime/waiting.omg). One kernel wait holds up to 48 interests and fails explicitly on overflow.

Start with a zero-initialized `Server` and close it explicitly; protocol errors already release its resources. Requests carry up to 64 bytes; replies carry 64 bytes plus at most one attachment. Up to two full requests and one partial frame/grant pair can exist at once over one acknowledged mailbox per direction. Unsolicited extra requests, endpoint/notification attachments on requests, and copied-request fallback remain unsupported. [owner.omg](../../../source/platform/libraries/user-runtime/server/owner.omg) selects only kernel-installed owner endpoints, separate from app services, and accepts plain requests only.

[task/main.omg](../../../source/platform/libraries/user-runtime/task/main.omg) exposes child-task operations over lent launch authority: index a launch, spawn a child (up to five startup endpoints and fourteen loans), accept owner control, cancel, and collect exit status. It also exposes funded reservations for self-admitted children: catalogue or sealed-object image grants, quota/slot/load-cap/frame reservations and release, and idle launch pool, image allowlist, CPU, and limit setup. A funder can grow a launch (idle or live) atomically across five counts and query its remaining private pages, reader pages, channels, process slots, and uncharged frames. [link.omg](../../../source/platform/libraries/user-runtime/link.omg) opens boot-approved provider links by index. `cancel_begin` requests abrupt retirement of an owned child, and `try_wait` returns `Pending`, `Ready` (with exit status), or `Failed` without blocking or needing a clock; poll once per turn, schedule a wake while pending, and keep ticket and backing until collection succeeds. `admission::stop` and `pending::drain` remain explicit blocking wrappers over that path.

[admission/main.omg](../../../source/platform/libraries/user-runtime/admission/main.omg) runs brokered child admission: allocates grant request/reply channels, optional storage/producer/capture pairs, the interaction bell, and the parent-funded Matrix connector pages (`c2m` unmapped before install, `m2c`) and notification bells (`conn_c2m_bell`, `conn_m2c_bell`), installs the Matrix connector onto the idle child launch via `Kernel::matrix_install` (`install_connector`), spawns the child with zero startup endpoints (`endpoint_count = 0`), accepts owner control, and binds the ready listener via `server::begin_installed`. Failure in any phase frees everything still held (cancelling and collecting the child if already spawned). `stop` cancels, collects, and releases; `release` drains construction before closing the bundle, keeping it if construction cannot be observed or a live child remains.

[admission/pending.omg](../../../source/platform/libraries/user-runtime/admission/pending.omg) splits admission into `begin` and `poll`, keeping the startup bundle beside an owner-scoped kernel receipt so other connections keep running. `Ready` means the child is published and its listener is installed. `Failed` can still leave a published child or unconsumed receipt: stop serving that slot, drive `retirement::poll` across turns, and release the bundle only after `Ready`. [Publication setup](../../../source/platform/libraries/user-runtime/admission/publication.omg) keeps the task ticket, control, and remaining endpoints on failure without waiting to collect; pre-publication failures free the bundle immediately so retirement sees an empty slot. Loading still charges the same parent and child. `release` and `stop` remain blocking helpers. Because receipts have no wait right yet, callers must schedule bounded timer wakes while admission or retirement is pending.

[admission/retirement.omg](../../../source/platform/libraries/user-runtime/admission/retirement.omg) cancels and collects both submitted construction and live children. `poll` makes one nonblocking check: `Pending` keeps the bundle; `Ready` distinguishes empty slot, aborted construction with status, and collected child with exit status. If publication beat cancellation, it keeps the task ticket, clears moved endpoints, and requests cancellation. Rejected observations return `Failed` without dropping ownership. Release the bundle only after `Ready`. `wait` is the blocking helper used by `stop` and `pending::drain`. Closing the final listener and mailbox still calls blocking memory syscalls.

Below that, `task::begin_spawn` and `task::poll_spawn` expose the raw mechanism without service policy. Completed results are consumed once: `Rejected` means observation failed without consuming; `Failed` carries the consumed failure. Pending cancellations wait for private rollback; if publication won, the result still returns the live child for the caller to stop and collect. `admission::release` drains pending receipts and handles that race before dropping the bundle. Owner death cancels the receipt and entire subtree.

Interaction is mandatory and storage is the only optional service (no input producers or capture). [admission/offer.omg](../../../source/platform/libraries/user-runtime/admission/offer.omg) answers acquisition from preallocated rights using the [shared selection](../../../source/platform/contracts/reference/services.omg): wait right delegates once then drops locally, each storage end moves once, and repeat requests find the right gone. Offers never widen grants or read caller ID from packets; the receiving listener identifies the child.

[entry.omg](../../../source/platform/libraries/user-runtime/entry.omg) defines the temporary entry `Program::run(gate, first, second)`. Both kernel arguments are plain data; endpoint names come from the kernel environment snapshot, and re-reading never revives closed or transferred capabilities.

The [kernel boundary](../../../source/platform/libraries/user-runtime/kernel.omg) declares the native call table embedded in the executable (not a matrix service bundle or global locator). Matrix links still arrive as installed capabilities; calls never infer or trust packet PIDs.

The x86-64 implementation lives under [calling.omg](../../../source/platform/libraries/user-runtime/arch/x86_64/calling.omg) and [entry.S](../../../source/platform/libraries/user-runtime/arch/x86_64/entry.S), providing process startup, the gate table, and `INT 0x80` wrappers. Buffer wrappers stage 64-byte messages, 80-byte typed packets, 176-byte spawn records, 40-byte exit records, and account resource/notification snapshots through page-contained scratch without writing back read-only inputs or keeping borrows (output wrappers preserve unused tails). Counts are checked Omega ranges. Blocking calls declare blocking; spawn/cancel submission and polling do not. Launch, port, and child handles are task-scoped kernel tickets—numeric values alone grant nothing.

[storage/main.omg](../../../source/platform/libraries/user-runtime/storage/main.omg) holds a child's binding revision and realm and encodes scoped requests with the end-to-end deadline. The [reference timing contract](../../../source/platform/contracts/reference/storage/timing.omg) gives clients 2,400 ticks while capping root provider work at 1,200 so error replies return without collapsing nested links. It owns no schemas, retries, or app save policy.

[memory/object.omg](../../../source/platform/libraries/user-runtime/memory/object.omg) builds bounded immutable objects (up to 16 KiB) from one private buffer by copying into fresh zeroed pages, sealing, and unmapping before returning a handle (freeing failed allocations and exposing no raw pointers). Callers keep their source right through completion while remote readers live independently. Sealed replies transfer ownership to callers; `object::read` checks the handle, sealed mode, and full word span before copying up to eight words and preserving the tail. Readers stay valid after producer release or link close until released. Plain service, interaction, and endpoint acquisition reject and release unexpected objects before closing the link.

[memory/staging.omg](../../../source/platform/libraries/user-runtime/memory/staging.omg) builds larger immutable objects off-stack: allocate exact logical byte length, copy chunks up to 8 KiB, then seal and unmap into an `Object`. The writer checks logical bounds while the native layer checks full physical span and private-owner rights via `MEMORY_PRIVATE_ADDRESS`; shared, sealed, and expired handles cannot write. Tails stay zero. Sealing consumes staging ownership on both success and failure; abandonment releases it. This uses the same funded page mechanism, not a separate allocator.

This runtime replaces the Rust app host for chooser, Background, Colors, and Notes, with no general allocator. Owner-control transport works while apps own their policy and event loops. Copied IPC is for setup and grants only, never a fallback for shared desktop rendering. Child admission and offers are tested by the [admission witness](../distribution/labs/tasks.md#child-admission) and used by the standalone Omega stock matrix; normal F5 keeps the Rust matrix until parity finishes. Only x86-64 is qualified.

The [process witness](../distribution/labs/tasks.md#standalone-omega-process-witness) tests these calls on the real kernel. [The builder](../../tools/packaging/programs.md) links the Omega component with this native adapter without Rust, using `linux_x86_64` output only as a SysV container without Linux entry or runtime code.

Shared reads/writes copy one to eight aligned words through authenticated handles without exposing raw addresses, verifying full bounds and (for writes) live mutable producer rights so forged reader handles fail. Each word uses x86 acquire/release ordering; multiword consistency belongs to the mailbox protocol. Because the current kernel runs one thread per task, local unmap cannot race; a threaded runtime will need explicit mapping pinning.

This adapter pays kernel map/validation calls per word batch rather than caching mappings, and is not meant for per-pixel syscalls. A future checked mapping boundary can eliminate those traps without changing ownership or the mailbox protocol.

## User Heap

[Source](../../../source/platform/libraries/user-heap/)


Opt-in first-fit coalescing heap allocator over up to `MAX_EXTENTS = 4`
explicitly funded, non-overlapping memory grants. Performs zero hidden
growth or syscalls, enforces alignment, overlap, and extent bounds, and
tracks live/peak/largest/failure accounting. The caller must return the
exact live allocation. A duplicate return or any overlap with free space
fails before the free list or statistics change. The allocator does not
keep a per-allocation ledger. See the [overlap and coalescing
test](../../../source/platform/libraries/user-heap/heap_test.omg).

## Cathedral Ordinary Backing

[Source](../../../source/platform/libraries/ordinary-backing/)

A [linear claim](../../../source/platform/libraries/ordinary-backing/main.omg)
carries the mapped address, usable byte count and kernel handle. Its two
erased proofs track different obligations. Omega's writable, backed and
vacant region supports local subdivision. The Cathedral lease binds the
original range to the handle. The release and transfer APIs consume the
whole claim, so a caller must reassemble the range after carving.

`allocate_bytes` rounds requests to 4,096-byte pages within the caller's
budget. Both allocation and exclusive receive validate the kernel mapping
before the private grant function can authorize a request.
[Provider selection](../../../source/platform/libraries/ordinary-backing/build.omg)
admits the implementation of Omega's `BackingAcquisition`. Received memory
can contain existing bytes, so the shared API exposes `UnknownFill`.

`split_backing` and `merge_backing` use Omega's checked vacant interval
operations without kernel calls or provider IPC. On handoff, the provider
unmaps its view before transferring exclusive writable custody. The
provider's account remains charged. The client maps the grant writable
and non-executable. The [budget lab](../../../source/distribution/lab/memory_budgets/process/ordinary_backing.omg)
exercises these paths, including task cleanup and a hardware execution fault.
