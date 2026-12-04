# Matrix mechanisms

Start at [lib.rs](lib.rs), then [world/world.rs](world/world.rs): it accepts a parent
grant, places children, invalidates revoked views, and dispatches local requests. The
caller chooses child capacity via `World<N>`; no slot has a built-in launcher, app,
login, or desktop role.

[Local commands](world/commands.rs) run placement, revocation, and input once the host
verifies its owner or source endpoint. Child requests take a separate path and cannot
call these operations. Both the stock matrix and the
[independent three-peer program](../../../distribution/lab/matrix-composition/README.md)
use this library over the runtime IPC server.

- [Input](world/input/input.rs) handles up to four local or inherited streams, each with
  its own capture and held-input state. [Group associations](world/input/groups.rs) let
  channels share keyboard selection. Pointer hit-testing follows surface ranges (slot
  order breaks ties for input-only children). [Children](world/children/children.rs) get
  view-local channel names and drain groups fairly while preserving cross-channel order
  within one group. Each stream has a 16-event [FIFO](world/events.rs) plus one reserved
  keyboard-cancel slot. Consecutive motion merges only within one stream and button state
  (keeping first timestamp and newest coordinates), blocked by any other channel's event
  in that group. Overflow cancels that stream across its recipients without touching
  other streams. Cancellation keeps selection, while revoking a selected child clears it.
  Inherited CANCEL resets held state (the upstream sender suppresses residual holds);
  local interruptions suppress holds here.
- [Input directory](world/children/directory.rs) lists only channels routed into the
  caller's view. Revision-checked reads return a coherent snapshot or BUSY, with wake
  hints signaling changes. Retiring rows remain until their boundary drains. Reading
  neither consumes events nor grants injection. The
  [runtime reader](../user-runtime/matrix/input.rs) makes one bounded pass and leaves
  retries to callers. Descriptions hold a bounded UTF-8 label and advisory pointer/key
  categories, published by producers for their own channel ordinals before first input;
  the [description owner](world/input/descriptions.rs) rejects edits to live descriptions
  or late first publications. A retained DESCRIBED boundary precedes the first event on
  each receiving edge, survives overflow and retirement, and stays cached in nested
  routers without extra lookups. Unrouted channels stay hidden. Directory snapshots
  include these immutable descriptions under the same revision. General controls, mutable
  descriptions, delegated registry reads, and shared read-only tables remain future work;
  the directory's key field is only the view-wide key mask, and labels are not
  credentials.
- [Reception](reception.rs) tracks app-side pointer button edges per scoped channel.
  Apps feed each event through it before widget dispatch; cancellation clears only that
  pointer, and keyboard cancel keeps pointer holds. Notes, Colors, chooser, Split, and
  recovery share this helper while owning their own document and UI state.
- [Surfaces](world/surface/surface.rs) conserve allowances, assign disjoint rank ranges
  (explicit placement or free-space fit), and clip/translate retained drawing. Changing
  one child's allowance never moves another child's live range; fragmentation can refuse
  allocation rather than silently compacting live ranges.
- [Layout](world/layout.rs) applies validated owner-computed rectangles and supports a
  delegated layout controller, with no strip widths, margins, launcher paths, or config
  schemas.
- [Rendering demand](world/demand.rs) combines parent demand with child visibility into
  a child-local `POLL` hint, waking the child without changing its view, size, surfaces,
  or input binding. Hiding blocks new pointer hits while keeping keyboard selection and
  active pointer capture (`deactivate_input` is a separate policy). Owner frame requests
  hold demand until acknowledged and released, invalidated by view or surface-allowance
  changes. This is a cooperative hint, not a CPU cap or submission lock.
- [Capture mechanisms](capture/README.md) provide endpoint/view-bound capture leases and
  cropped/masked software rasterization. They are host-tested building blocks; service
  acquisition, scene pinning, and desktop consumers are separate work.
- [Storage scopes](world/storage/storage.rs), [management](world/management.rs), and
  [launch observations](world/launches.rs) use caller-chosen capacities with no display
  dependency. `Scopes::prepare` handles connection/revision checks and scope stamping for
  stock and Split; bounded containment proofs follow the binding and provider lifetime
  (see [forwarding and invalidation rules](world/storage/README.md)).
- [Funding](funding.rs) computes shortfalls and checks growth against caller ceilings
  with no desktop limits or automatic grants. `FUND` runs over the interaction endpoint;
  the kernel's `RESOURCE_GROW` executes the conserving transfer.

This is a reusable library, not a required init process or desktop server—other
distributions can compose it differently or implement the public contracts themselves.
The [stock matrix executable](../../../../source/distribution/matrix/README.md) is F5's consumer and
owns desktop slots, config, control routing, and recovery. Shared wire formats live in
[platform contracts](../../contracts/matrix.rs).

Host tests verify a three-child vertical layout with the third child as layout
controller, stable surface ranges across sibling changes, and four-child headless scope
and management tables (mechanism tests, not a phone or embedded port). Input tests verify
independent selection and typing, scoped cancel and overflow, local names, fair drain,
recursive forwarding, fresh presses after cancel, shared-group selection with separate
capture, nested click-before-key ordering, keyboard-only cancel, and refusal to silently
reassign groups. [Registration](world/input/registration.rs) allocates local channels and
groups on the owner control stream; ordinary child endpoints cannot register, select, or
inject by name. Internal [names](world/input/names.rs) tag local vs. inherited origin so
matching numbers never share capture, holds, or selection. `RETIRED` drops pending events
and holds for one channel, keeping its slot reserved until every recipient drains that
boundary or drops its binding; `GROUP_RETIRED` retires a group after its channels drain
so replacing the last channel keeps selection. Fresh IDs rise monotonically per binding,
and compact-name exhaustion fails closed. App reception drops retired pointers, letting
tests churn channels and groups past table size without rebinding geometry.

Stock and Split check `input_ready` before polling upstream: while a retirement drains,
local requests continue and upstream input polling waits. This bounds tables but adds
head-of-line delay behind slow recipients rather than latency isolation—consumers must
keep draining lifecycle events.

[Producer grants](world/input/producer.rs) reserve a channel quota and private group for
an authenticated child endpoint. Requests use grant-local ordinals and a per-child
generation, so producers cannot name owner channels or act for other producers.
Click-to-focus is a separate right. Disconnect, view change, release, or revocation
retires channels and then the group, and regrant never skips pending retirement. Only
this grant reveals the producer's authorized input extent.

The stock root reserves fixed source channels at BIND before dynamic grants. Nested stock
hosts negotiate an incoming channel/group cap first:
[capacity calculation](world/input/capacity.rs) counts live and retiring local entries,
and the [stock adapter](../../../distribution/matrix/service/parent/input.rs) awaits
parent approval before committing local grants and raises the cap again after retirement.
Other hosts must run that negotiation themselves.

`INPUT_CAPACITY` binds to the caller's connection and view epoch and persists across view
changes. Shrinking below retained aliases returns BUSY without changing limits (an empty
queue does not free an active channel ID). Deliveries over the cap fail before altering
focus, capture, or holds: explicit producers get an error, while already-read device or
upstream events interrupt that stream and suppress residual holds without killing the
adapter or parent grant. Retirement and cancel still reach recipients.

The stock broker provides
[explicit producer acquisition](../../contracts/services/README.md) on a separate pair
with manifest/owner checks and disconnect cleanup; default apps never get it. Group
controller delegation, dynamic reassociation, descriptor discovery, and multiple desktop
cursors remain future work—never lend an owner control endpoint to an app. The
[F5 source adapter](../../../distribution/matrix/service/requests/source.rs) feeds
separate pointer and keyboard channels in one group; no ID in a child packet grants
injection. The independent matrix exercises real IPC, bad requests, revocation, and peer
replacement in QEMU via the shared runtime's
[admission coordinator](../user-runtime/matrix/admission/README.md), without stock code
(nesting and rendering stay outside that proof).

[Split](../../../../source/distribution/applications/split/README.md) is a second visible consumer
using the [parent snapshot handler](world/upstream.rs), runtime admission, service
offers, and [retained image custody](../user-runtime/matrix/upstream/README.md). Desktop
tests cover stock transactions and persistence separately.

[Cursor policy](world/input/cursor/cursor.rs) tracks each pointer's hover or drag target
independently of keyboard focus. `CURSOR_PREFERENCE(view_epoch, receiver_channel, mode)`
sets default or hidden only for a pointer alias already delivered to that live view,
applying only while that view is targeted and clearing on cancel, retirement, or view
replacement so late requests from former targets have no effect. Placement changes and
exit recompute policy without waiting for motion. This is a visual hint, not pointer
capture, confinement, relative motion, or participant attribution.

Owners read bounded `Cursor` rows (not a global app registry). Nested adapters use the
[change-only forwarder](../user-runtime/matrix/upstream/cursors.rs) on their interaction
pair, keying its cache by view, alias, and cancel cycle so post-cancel input never reuses
stale preferences. Only the stock root translates its physical pointer into display's
control-only `MATRIX_POINTER_STYLE`.
