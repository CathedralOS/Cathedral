# Rendering resources and backing lifetime

| Field | Value |
| --- | --- |
| Contract status | Current |
| Specification coverage | Partial |
| Implementation coverage | Partial |
| Last reviewed | 2026-12-01 |

## Identity, authority and backing

The owner accepted these boundaries on 2026-10-23. The
[presentation contract](rendering.md) owns placement and rendering demand; the
[IPC contract](../communication/ipc.md) owns access custody and mapping obligations.

A resource reference identifies an image/version available through an authorized
provider. Identity and access authority are distinct from storage location. A
handle, digest or version number alone neither grants access nor makes mutable
bytes stable. The provider must enforce the publication/access rules for the
particular backing before consumers rely on stable contents.

Producer/leaf-funded backing is a supported local route. The leaf allocates and
funds an image, explicitly shares bounded access, and the renderer acquires it for
use and releases it afterward. The renderer need not keep a duplicate permanent
image store. Sharing a raw pointer into an app heap is not sufficient: backing
custody must survive every actual reader under the IPC contract.

## Command backing and submission custody

The owner accepted caller-funded shared command backing on 2026-10-25. Producers
allocate/fill a batch, publish stable read access and submit it through their
authorized rendering connection. Resource grants and bounded offsets identify the
agreed representation; raw pointers and handle bytes do not grant access. The
renderer validates commands and referenced resources before execution. Publication
must prevent conflicting mutation through all aliases during validation and use,
following the [IPC custody contract](../communication/ipc.md#checked-protocol-access).

One-shot command backing can be released after consumption only when no outstanding
CPU/device use still references it. Retained scenes retain funded stable backing
for as long as they depend on it; replacement retires old backing after its users
finish. Completion/release permits reuse, not request receipt or notification alone.
The destination host funds received command backing for remote submissions just
as it funds uploaded images. The kernel is not a command-buffer store or interpreter.

The renderer may build validated execution records, device commands and caches
under explicit budgets. Caller-backed submission does not prohibit necessary
derived storage, nor require automatic duplication of every batch. Submission
records and resource leases remain bounded even when the payload is caller-funded.

## Local import and remote transfer

The common resource model admits different mechanisms:

| Backing relationship | Supported route |
| --- | --- |
| Compatible local memory | Authorized shared mapping or image import |
| Incompatible local representation | Explicit conversion or staging allocation |
| Remote consumer | Upload into destination-side storage |

Registration and making backing available are distinct from acquiring stable
access and completing use. Protocols describe supported imports/transfers;
remote memory is not presumed to be a locally dereferenceable pointer. The exact
registration API, version encoding, network transport and GPU representation
remain implementation work, not required copies for the compatible local case.

Uploaded or converted copies have destination-side storage and lifetimes. The
producer's death does not physically delete an already received copy. Retention,
retirement and authorized reuse follow the applicable resource/session policy.
Private-resource identity must not grant unrelated consumers import or capture.

### Remote hosting

The owner accepted the remote-hosting boundary on 2026-10-25. A destination-side
viewer/host owns or explicitly sponsors local backing for uploaded resources and
submits through the ordinary local drawing/image interface. It may forward
validated commands to the rendering service; it need not rasterize them itself.
Remote names resolve only to authorized local resource versions, never directly
to local memory authority. Hosting one app or a desktop subtree uses this boundary.

Commands can reuse uploaded images/font resources until their versions change or
their backing is released. Arbitrary changing framebuffers still need pixel
transfer, possibly through a negotiated codec. Network transport, compression and
device import remain engineering choices; there is no network-shared pointer.

## Unavailable resources and submission results

The owner accepted omission rather than implicit fallback on 2026-10-25. If a
resource is unavailable when needed for drawing, skip the draw requiring it and
continue unrelated work. Do not silently substitute a stale version, a reused
identifier's new object, a placeholder or retained old pixels for that draw.
The host may explicitly submit authorized fallback content as ordinary work.
Output generation must not accidentally retain an omitted draw from an older
frame merely because the renderer uses incremental updates.

Report unavailable resources in a result associated with the exact submission;
asynchronous completion is allowed. A global last-error slot is not sufficient.
The host can supply/reacquire resources and submit again. Slow or absent providers
must not indefinitely block unrelated rendering. This is an availability outcome,
not permission to accept invalid commands or unauthorized resource access.

Missing before acquisition differs from disappearance during use. Successful
acquisition retains stable, authorized backing until CPU/device readers finish;
eviction, producer exit and reuse cannot invalidate an active reader. Registration
alone does not promise residency. Results, outstanding requests and resource
lists require bounded accounting along with backing and render work.

## Retirement and physical reclamation

The service associates outstanding submissions and dependent resources with their
connection incarnation, not a reusable PID alone. Observable endpoint closure or
confirmed peer death triggers retirement: stop accepting work on that connection,
discard safely cancellable queued work, and finish or safely stop active work
before releasing its leases and bookkeeping. A page fault is not the client-death
protocol; acquired backing must stay valid through reader completion. Notification
and connection lifetime mechanisms wake the service for cleanup.

Closure does not by itself prove process death or revoke independently accepted
rights/copies. Losing a separate broker alone does not revoke acquired service
connections. Actual provider/mediator loss or the matrix subtree teardown rule
can independently end those paths. Cleanup must preserve those distinctions.

Confirmed death of a leaf retires its live resource registrations for new work.
Queued work that has not acquired backing can be discarded, and future output
can remove the producer's contribution. This does not reclaim backing that a
CPU reader, accepted memory view or device still uses.

Physical reclamation waits for readers to release and device work to complete
or be safely stopped. Process death and IPC disconnection do not themselves prove
that those accesses ended. Retirement bookkeeping and storage custody must remain
valid through the failure; an untrusted producer cannot promise them away.
This governs live registrations, not deletion of durable source files or separately
authorized copies already transferred to another owner.

A remote outage or timeout is not confirmed process death. Locally available,
authorized copies do not become missing solely because the remote source is
silent. Unavailable resources follow the omission rule above. Whether a disconnected
session retires its entire presentation is separate lifecycle policy; this does
not promise distributed death detection. Retaining bytes never extends expired
presentation/capture authority.

## Bounded retention and work

Source allocations, destination storage, imported/pinned backing, registration
metadata and queued transfer/render work require bounded accounting. Leaf-funded
pixels do not fund unlimited compositor descriptors or submissions. Destination
capacity must be admitted even when source memory is already funded.

Memory charges stay with the allocating process until every active reader
releases the pages and the pages are freed; killing or restarting that process
does not free or clear accounting for still-pinned pages. When an app shares an
allocated page with the compositor or renderer — including through a child
process that also shares that page with the compositor — the original allocator
still owns the backing page under the
[memory retention boundary](../resources/memory_budgets.md#retention-and-the-accounting-boundary).
Destination hosts own and budget their local uploads; source memory is not
destination credit.

The owner closed shared render-cache billing and cross-frame residency guarantees
on 2026-12-01. Any derived cache the renderer allocates internally (such as
decoded images, glyph atlases or staging copies) belongs to the renderer's own
bounded memory and may be evicted whenever no active draw or reader uses it.
Cathedral defines neither a multi-app shared render-cache accounting service nor
cross-frame residency guarantees for derived renderer caches or GPU objects.
Registration is not a promise that decoded resources stay resident across frames;
active acquisitions pin backing only through completed use.

## Evidence and limits

The [Rust page contract](../../../source-rs/kernel/contracts/memory.rs) and
[memory lab](../../../source-rs/distribution/lab/memory/main.rs) exercise private
writes, sealed transferable reads and reader lifetime. They do not implement the
general image-provider service, remote upload or GPU completion contract above.

The Rust [capture mechanisms](../../../source-rs/platform/libraries/matrix/capture/README.md)
now have host-tested bounded lease/result lifetime and masked software output.
The installed Split provider now connects source frame acknowledgment to funded
private raster output and sealed IPC delivery to a separate viewer. The viewer
checks actual redaction and padding under a disposable probe feature. Retained
source images stay sealed and are mapped only during the provider's bounded
raster dispatch. Source/recipient failure tests and ordinary delivery are recorded
in [the handoff](../../../TASKS_RUST.md). Fixed owner-selected masks and one Notes
source do not establish a general privacy metadata protocol, recursive capture
readiness, remote transfer or GPU lifetime behavior.
Internal renderer cache eviction, negotiated capacities and precise
publication/transfer schemas remain implementation work. The
[resource proposal](../../proposals/0000_rendering_and_composition/resource_custody.md)
retains design notes for those internal choices.
