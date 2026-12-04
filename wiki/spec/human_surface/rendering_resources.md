# Rendering resources and backing lifetime

| Field | Value |
| --- | --- |
| Contract status | Current |
| Specification coverage | Partial |
| Implementation coverage | Partial |
| Last reviewed | 2026-12-01 |

## Identity, authority and backing

On 2026-10-23 the owner accepted these resource boundaries. The
[presentation contract](rendering.md) owns placement and rendering demand; the
[IPC contract](../communication/ipc.md) owns access custody and mapping
obligations.

A resource reference names an image or version available through an authorized
provider. Identity and access authority are separate from storage location. A
handle, digest or version number never grants access on its own and never makes
mutable bytes stable. The provider must enforce the backing's publication and
access rules before consumers rely on stable contents.

Producer/leaf-funded backing is a supported local route: the leaf allocates and
funds an image, shares bounded access, and the renderer acquires it for use and
releases it afterward without keeping a permanent duplicate store. Sharing a raw
pointer into an app heap is not sufficient; backing custody must outlive every
reader under the IPC contract.

## Command backing and submission custody

On 2026-10-25 the owner accepted caller-funded shared command backing. Producers
allocate and fill a batch, publish stable read access and submit it over their
authorized rendering connection. Resource grants and bounded offsets identify
the agreed layout; raw pointers and handle bytes grant no access. The renderer
validates commands and referenced resources before executing them. Publication
must prevent conflicting writes across all aliases during validation and use
under the [IPC custody contract](../communication/ipc.md#checked-protocol-access).

One-shot command backing can be released only once no CPU or device reader still
references it. Retained scenes keep funded stable backing for as long as they
depend on it; replacement retires old backing after active users finish.
Completion and release permit reuse, not request receipt or notification alone.
For remote submissions, the destination host funds received command backing just
as it funds uploaded images. The kernel is neither a command-buffer store nor an
interpreter.

The renderer may build validated execution records, device commands and caches
within explicit budgets. Caller-backed submission neither forbids necessary
derived storage nor forces duplicating every batch. Submission records and
resource leases stay bounded even when callers fund the payload.

## Local import and remote transfer

The common resource model supports three routes:

| Backing relationship | Supported route |
| --- | --- |
| Compatible local memory | Authorized shared mapping or image import |
| Incompatible local representation | Explicit conversion or staging allocation |
| Remote consumer | Upload into destination-side storage |

Registering and publishing backing are separate from acquiring stable access and
completing use. Protocols describe supported imports and transfers; remote
memory is never assumed to be a locally dereferenceable pointer. Registration
APIs, version encoding, network transport and GPU representation are left to
implementations, without forcing copies in the compatible local case.

Uploaded or converted copies have destination-side storage and lifetimes. A
producer's death does not delete an already-received copy; retention, retirement
and reuse follow local resource/session policy. Private resource IDs must never
let unrelated consumers import or capture them.

### Remote hosting

On 2026-10-25 the owner accepted the remote-hosting boundary. A destination-side
viewer or host owns or explicitly sponsors local backing for uploaded resources
and submits through the ordinary local drawing/image interface. It may forward
validated commands to the rendering service without rasterizing them itself.
Remote names resolve only to authorized local resource versions, never directly
to local memory authority. Hosting one app or a desktop subtree uses this same
boundary.

Commands can reuse uploaded image and font resources until their versions change
or their backing is released. Continuously changing framebuffers still need
pixel transfer, optionally via a negotiated codec. Network transport,
compression and device import are engineering choices; there is no
network-shared pointer.

## Unavailable resources and submission results

On 2026-10-25 the owner chose omission over implicit fallback. If a resource is
unavailable when needed for drawing, the renderer skips the draw requiring it
and continues unrelated work. Never silently substitute a stale version, a new
object behind a reused ID, a placeholder or retained old pixels. The host may
explicitly submit authorized fallback content as ordinary work. Incremental
output updates must not accidentally retain an omitted draw from an older frame.

Report unavailable resources in a result tied to the exact submission;
asynchronous completion is allowed, and a global last-error slot is not enough.
The host can supply or reacquire resources and submit again. Slow or absent
providers must not block unrelated rendering indefinitely. Omission handles
unavailability only; it never permits invalid commands or unauthorized resource
access.

Missing before acquisition differs from disappearing during use. Once acquired,
stable authorized backing stays valid until every CPU and device reader
finishes; eviction, producer exit and reuse cannot invalidate an active reader.
Registration alone does not promise residency. Results, pending requests and
resource lists require bounded accounting alongside backing and render work.

## Retirement and physical reclamation

The service associates pending submissions and dependent resources with their
connection incarnation, never just a reusable PID. Observable endpoint closure
or confirmed peer death triggers retirement: stop accepting new work on that
connection, discard safely cancellable queued work, and finish or safely stop
active work before releasing leases and bookkeeping. A page fault is not the
client-death protocol; acquired backing must stay valid until readers finish.
Notification and connection-lifetime mechanisms wake the service for cleanup.

Closure alone neither proves process death nor revokes independently accepted
rights or copies. Losing a separate broker does not revoke acquired service
connections, though actual provider/mediator loss or the matrix subtree teardown
rule can end those paths independently. Cleanup must preserve those
distinctions.

Confirmed leaf death retires its live registrations for new work. Queued work
that has not acquired backing can be discarded, and future frames can drop the
producer's contribution — without reclaiming backing still used by a CPU reader,
accepted memory view or device.

Physical reclamation waits until readers release and device work finishes or
stops safely. Process death and IPC disconnection do not prove those accesses
ended. Retirement bookkeeping and custody must stay valid across failure; an
untrusted producer cannot waive them. This governs live registrations, not
deletion of durable source files or separately authorized copies already
transferred to another owner.

A remote outage or timeout is not confirmed process death. Locally available,
authorized copies stay usable even while the remote source is silent;
unavailable resources follow the omission rule above. Whether a disconnected
session retires its entire presentation is separate lifecycle policy, and this
contract promises no distributed death detection. Retaining bytes never extends
expired presentation or capture authority.

## Bounded retention and work

Source allocations, destination storage, imported/pinned backing, registration
metadata and queued transfer/render work all require bounded accounting.
Leaf-funded pixels do not fund unlimited compositor descriptors or submissions,
and destination capacity must be admitted even when source memory is already
funded.

Memory charges stay with the allocating process until every active reader
releases the pages and they are freed; killing or restarting that process
neither frees nor clears accounting for still-pinned pages. When an app shares
an allocated page with the compositor or renderer — including through a child
process that also shares it — the original allocator keeps owning the backing
page under the
[memory retention boundary](../resources/memory_budgets.md#retention-and-the-accounting-boundary).
Destination hosts own and budget their local uploads; source memory is not
destination credit.

On 2026-12-01 the owner closed shared render-cache billing and cross-frame
residency guarantees. Any internal derived cache the renderer allocates (decoded
images, glyph atlases, staging copies) belongs to the renderer's own bounded
memory and may be evicted whenever no active draw or reader uses it. Cathedral
defines neither a multi-app shared render-cache accounting service nor
cross-frame residency guarantees for derived caches or GPU objects. Registration
is not a promise that decoded resources stay resident across frames; active
acquisitions pin backing only through completed use.

## Evidence and limits

The [Rust page contract](../../../source-rs/kernel/contracts/memory.rs) and
[memory lab](../../../source-rs/distribution/lab/memory/main.rs) exercise
private writes, sealed transferable reads and reader lifetime, not the general
image-provider service, remote upload or GPU completion contract above.

The Rust
[capture mechanisms](../../../source-rs/platform/libraries/matrix/capture/README.md)
have host-tested bounded lease/result lifetime and masked software output. The
installed Split provider connects source frame acknowledgement to funded private
raster output and sealed IPC delivery to a separate viewer, which checks
redaction and padding under a disposable probe feature. Retained source images
stay sealed and map only during the provider's bounded raster dispatch.
Source/recipient failure tests and ordinary delivery are recorded in
[the handoff](../../../TASKS_RUST.md). Fixed owner-selected masks and one Notes
source do not establish a general privacy metadata protocol, recursive capture
readiness, remote transfer or GPU lifetime behavior.

Internal renderer cache eviction, negotiated capacities and exact
publication/transfer schemas are left to implementations. Design notes for those
internal choices remain in the
[resource proposal](../../proposals/0000_rendering_and_composition/resource_custody.md).
