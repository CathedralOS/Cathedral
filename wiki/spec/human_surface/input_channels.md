# Input channels and discovery

## Channel model

This contract refines the [input foundation](input.md) with logical input
channels. A logical input channel is an independently routed control stream
within granted authority. It is not a user account, device ID, app view,
rendering frame or kernel IPC channel; multiple logical channels can share one
IPC connection or event ring.

The protocol supports a resource-bounded number of channels instead of two
built-in human/agent classes. Sources may be physical devices, agents, remote
connections or other authorized producers. An owner can bind two controllers to
separate channels, combine keyboard and mouse into one, or let one source drive
several channels. Multi-source bindings must track each source's held-state
contributions as the input foundation requires.

A matrix may merge authorized upstream sources into one downstream channel or
swap the source behind a stable channel. The child sees only the virtual stream,
not necessarily the physical devices or participants. This cannot forge upstream
authority or authenticated physical origin. Source switching and merging keep
held-state, ordering and cancellation obligations; sharing an identity does not
create independent app interaction state.

Every channel follows the same authority rules; there is no privileged default
channel. Startup policy may wire physical devices to a channel, while missing or
zero-initialized bindings grant no implicit operator input authority.
Physical-origin evidence used by an upstream owner stays private to that
authorized path; never infer it from a channel's name, ID or default role, and
never publish it automatically to consumers. The
[provenance rule](input.md#upstream-provenance-is-not-input-metadata) bars
automatic source-class flags and ambient origin queries.

## Producer registration and registry ownership

The input compositor/router owns its channel registry. Authorized producers —
keyboard or gamepad drivers, agents or other input routers — register channels
over IPC and receive scoped authority to submit events for admitted channels.
Registration and submission are capability-gated and resource-bounded; writing
descriptor bytes or claiming a channel ID grants neither.

Receiving apps do not publish the channels they consume. Their acceptance
description declares what input they handle; producer registration creates the
supplied channels. One program can hold both roles when granted both separately.
Registration, submission, directory observation and event consumption are
distinct rights, even on one service connection.

Only the service mutates the registry. It may grant consumers read-only shared
views for cheap lookup while handling registration and updates through its
protocol. A mapped view must contain only metadata that recipient may observe;
mapping a global table and asking readers to ignore other rows provides no
isolation. This implies neither a fixed single-page size nor a shared writable
registry.

The outer hardware-owning environment gives physical drivers registration
authority to its input compositor as needed. There is no ambient or privileged
lookup for a universally `"real"` input compositor. A nested matrix can run its
own input compositor with independent registrations, synthetic producers and
authorized forwarding from its parent, or run drivers against delegated physical
or virtual devices. Input registration grants no hardware access on its own and
cannot bypass the outer recovery path or upstream provenance rules.

## Acceptance and application roles

The [focus contract](focus_routes.md) defines privately controlled groups that
bind permitted channels and compose local selections into recursive routes.
Registering a channel grants no control over another group's selection.

An app can publish one acceptance description and receive channel-tagged events
through it without creating a bespoke interface, view or context per
participant. Modalities (accepted input kinds) and channel count (independently
routed streams) are separate dimensions.

App policy maps channels to player slots, carets, a shared selection or an
exclusive controller. Independent channels do not force an app to maintain
independent UI state or unlimited concurrent control, though capacity and
contention must have defined outcomes. An app can handle all admitted channels
uniformly or keep per-channel state where needed.

The routing owner admits producer registrations and source bindings within its
grants; apps assign their own roles. Knowing or writing a channel ID into event
bytes does not authorize driving it; the receiving boundary authenticates the
sender's permitted channels. Inner apps need not see upstream IDs or physical
device topology.

## Identity and lifetime

Each channel has an opaque, stable identity never silently reused for another
channel within the authority scope exposing it. This contract prescribes no
integer width, UUID format, generation scheme or global ID. Nested owners may
assign local IDs without exposing ancestor IDs.

Temporary source loss and channel retirement are distinct. An owner may keep an
unavailable channel alive and later bind an approved source, or retire it and
create a new channel. A port change or matching friendly name never proves
continuity on its own; continuity is declared owner policy, not an automatic
reassignment rule.

Retirement permanently ends that channel identity. Rebinding a preserved channel
must cancel or resynchronize the prior source's held state and distinguish
in-flight input from the old binding so delayed events are not attributed to the
new source. New channels get new identities; app-held references never silently
point to replacements.

## Scoped discovery

The input service supplies a directory of channels granted to its consumer, plus
lifecycle and change notifications. Descriptions may include friendly names,
supported controls and labels, interpretation metadata and availability. They
describe the supplied interface (which may be transformed or synthetic), not the
underlying physical hardware. Names are not credentials.

Metadata needed to interpret already-granted input can accompany that authority
without separate permission or a per-event round trip. Listing unrelated devices
or private source details requires separate authority. A channel can expose the
same control vocabulary whether driven physically, remotely or by software;
disclosing which one is not required to use it.

Initial enumeration and ongoing notifications must compose without dropping a
change. Overflow or reconnection recovery must restore channel bindings,
availability and input state; stale directory data must never silently revive
retired input. Exact snapshot and change-notification encodings remain open
under these rules.

## Compact events and shared descriptions

Routine events carry a compact channel reference, event payload and whatever
timing/order fields their stream contract requires; they do not repeat names,
descriptors or full unique IDs. Consumers establish or query descriptions
separately and may cache them.

An explicitly granted read-only shared channel table beside an event ring is a
supported direction. IPC access alone never grants that mapping. Variable-sized
metadata can live separately, referenced by validated offsets or handles rather
than provider-local pointers. Reads and updates must follow the
[shared-memory custody contract](../communication/ipc.md).

A stream-local index encodes an identity; it is not identity itself. Reusing an
index requires a safe retirement/binding scheme preserving the meaning of unread
events and retained references. Table identity and descriptor records must stay
stable for valid readers, with safe publication for updates. The service must
never overwrite an entry still referenced by unread events and call it a new
channel. Directory storage, retained records and event capacity are funded
resources.
