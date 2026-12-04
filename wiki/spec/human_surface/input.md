# Input delivery and interaction

| Field | Value |
| --- | --- |
| Contract status | Current |
| Specification coverage | Partial |
| Implementation coverage | Partial |
| Last reviewed | 2026-10-25 |

## Scope and ownership

On 2026-10-23 the owner accepted this input foundation. Each layer owns a clear
role:

- **Platform:** common input/interaction contracts and reusable mapping
  libraries.
- **Drivers:** device decoding.
- **Matrices:** supplying and attenuating input environments.
- **Applications:** interpreting permitted inputs and doing work.
- **Kernel:** isolation, IPC, scheduling and resource enforcement — not
  application action meanings.

These are roles, not a required process pipeline. A cursor renderer, mapping
stage or service broker need not sit as an extra hop on every delivery.
[Scoped bootstrap](../../../source-rs/platform/contracts/services/README.md)
provides authorized connections; a manifest requests interfaces without creating
authority. There is no ambient lookup of the physical operator's input devices.

The same interfaces apply across nested matrices. A matrix may forward,
transform or synthesize input. A child cannot bypass its owner to grab an
upstream stream. IDs stay local to granted authority and do not expose global
devices, participants or sibling state just to handle input.

The [input channel contract](input_channels.md) defines independently routed
logical streams, stable IDs, scoped discovery and compact references. Apps can
receive multiple channels through one acceptance interface without creating an
interface or view per participant. Below, interaction context means scoped
routing and interpretation state, not a required app-created session.

An input compositor/router owns the channel registry and admits authorized
producers. Receiving apps publish acceptance descriptions, not the channels they
receive. Nested routers may run independent registries; their clients use the
service their matrix gave them rather than reaching an outer one ambiently.

## Upstream provenance is not input metadata

Receiving input grants interaction through that stream, not inspection of its
upstream origin. Ordinary events, discovery, cursor services and channel IDs
must not automatically disclose physical versus synthetic input, AI, remote
control, accessibility or sandbox status. No origin flag, hidden provenance
query or anti-cheat exception bypasses the supplied environment.

Local pointer/channel IDs and control descriptions stay available to interpret
and distinguish authorized input. They describe the supplied interface, not the
real-world producer behind it. An explicitly shared label is not authenticated
provenance, and descriptor schemas must not require disclosing an upstream
source class to use the stream.

An owner enforcing a physical-only recovery gesture may keep private source
evidence. A child's synthetic input cannot trigger that upstream power, and
enforcing it never gives the child a physical-origin oracle. Likewise, an owner
may show remote-session controls or status in its own UI. The cursor contract
requires no such indicator and does not expose it to the child, including
through capture interfaces outside the child's granted scope.

Cursor selection and hiding behave identically regardless of what drives the
pointer. The
[matrix information boundary](../execution/components_and_matrices.md#supplied-interfaces-do-not-reveal-upstream-construction)
also applies outside input. This is deliberate non-disclosure, not a guarantee
that every timing pattern or observable behavior is indistinguishable.

## Preserve distinct meanings

The common vocabulary separates four layers:

- Device controls: key/button identity, axes, relative/absolute motion, contact
  lifecycle and source availability, with declared units, ranges and
  conventions.
- Layout-interpreted keyboard symbols.
- Text composition updates and committed text, including multi-event
  composition.
- Application actions and semantic operations with declared values and meaning.

Device normalization must not merge independent controls or drop data an
authorized consumer needs. Common profiles need extensible control descriptions
because no finite gamepad profile covers every device. Labels are descriptive
metadata, not control identity or authority. Physical key identity, spatial
layout, printed legend and interpreted symbol are not interchangeable. This
contract assumes no fixed keyboard geometry and does not guess an ideal movement
cluster.

Apps may bind physical controls, bind interpreted symbols or consume text. Text
entry must not force every app to rebuild layout and composition from raw key
presses. Scope layout and composition state to the relevant interaction context
rather than a single global keyboard state.

## Buffered delivery and current state

Input collection and delivery run independently of display frames. Consumers can
drain queued events, read a current-state snapshot and wait for input or
lifecycle changes. Polling a buffered stream is supported; latest-state-only
sampling cannot replace retaining observed transitions.

For each admitted stream, the delivery contract must define ordering, timestamp
meaning and how snapshots relate to event history. Timestamps must not silently
switch from source-observation time to downstream receipt time. No total
physical-time ordering across independent devices is implied. Filtering and
coordinate transforms must preserve the ordering and meaning they promise.

Queues and retained history consume bounded, funded resources. Overflow must be
observable and have a defined cancellation/resynchronization outcome; it cannot
silently overwrite unread button transitions while claiming continuous history.
Any coalescing policy must state what it keeps: latest absolute position,
accumulated relative displacement and full stroke history are different data.
Snapshots must not silently consume or replace transition history.

Delivery guarantees start with events the provider actually observed; it cannot
reconstruct transitions missing from device reports. Nor does this contract
promise unlimited retention, lossless hardware sampling, same-frame delivery or
a hard latency bound.

Apps can hold standing subscriptions to permitted controls and process them in
their own update loops. Momentary gameplay checks do not require advertising a
new binding before every input window. No render barrier, synchronous callback
or per-event broker exchange is required.

## Accepted interactions and target lifetime

Ordinary routed input uses an interaction endpoint and an accepted description
of targets, operations or standing subscriptions. Advertising asks for delivery
within existing grants and cannot widen them. A broad canvas or controller
subscription is valid. No ordinary matching input is delivered without an
accepted target or subscription. Lifecycle/cancellation delivery and the owner's
independent supervisory controls do not depend on advertisement.

Descriptions may expose semantic roles, labels, values and operations alongside
raw-event targets. Standard libraries should derive useful descriptions from
their controls. Rich semantic coverage differs from protocol validity: an opaque
canvas does not become autonomously operable just by accepting raw events.
App-supplied metadata is neither trusted system identity nor proof of
cooperation.

Router updates take effect atomically when applied. The router targets against
its current accepted state; updates need not happen every frame and no universal
app-visible revision number is required. Once dispatched, an action keeps its
intended target; retired or reused IDs must not redirect it to a replacement
element or connection. The concrete identity/retirement scheme is not chosen
here.

Apps validate operations on receipt and report defined outcomes instead of
silently retargeting them, since availability may have changed since
publication. Operation-specific preconditions can guard state-sensitive work
without requiring a global revision on every input. Recognizing or releasing
input is separate from accepting and completing app work; retries never imply
side effects are safe to repeat.

Removing a target, source or connection must resolve held or captured input
through defined lifecycle handling rather than stranding it. Cancellation never
undoes already-executed work. The
[focus transition contract](focus_routes.md#selection-changes-and-outstanding-input)
defines router-owned cancellation and held-input suppression; concrete transport
publication/closure rules are separate.

## Mappings, actions and recursive policy

An outer input environment, hosting matrix or app may apply mappings within its
authority. A matrix may transform input before local routing, consume local
bindings and forward the rest of the permitted stream — for example, turning
granted stick motion into a local pointer or invoking a child's advertised
action when separately authorized.

The interface must identify which representation it sends downstream. Committed
text must not accidentally go through another keyboard-layout conversion, and
mapped actions must not pose as physical keys. A child may request another form,
but cannot bypass the form or restrictions its parent supplies.

Mappings separate typed actions from device bindings. Reusable libraries can
provide active binding sets, explicit value modifiers, stateful triggers and
user overrides. Priority resolves conflicts within authority; it cannot capture
an ungranted source or the protected outer recovery gesture. Custom app
processing need not run inside the privileged router, and no OS-wide catalogue
of app action names is required.

A binding set selects interpretations within an interaction context; it is not a
participant identity, focus grant or permission to drive another context.

Each stateful mapping owns its held-source contributions and transitions.
Changing bindings while a control is held must release/cancel the old
interaction or preserve it explicitly — never strand old state. When several
sources drive one logical control, releasing one cannot silently erase another's
contribution. Exact trigger vocabularies, aggregation modes and mapping-update
APIs are left to implementations.

Motion, button/action injection, observation and keyboard authority are separate
grants; visible cursor pixels grant none of them. Source, connection and
interaction-context IDs must stay distinguishable where authority or state needs
them, without requiring a full seat for every visual marker. Mappings and
injected actions cannot forge authenticated physical origin for an upstream
operation. A child cannot intercept or remap the
[outer recovery path](compositor_and_seat.md#protected-outer-recovery-chrome).

## Transport and implementation evidence

A bounded shared-memory event ring is a good transport candidate, not a frozen
ABI or the only option. Any ring must enforce slot custody, publication order,
peer-index validation, mapping permissions and backing lifetime under the
[IPC contract](../communication/ipc.md). Notifications can wake a consumer
without carrying every event. Unrestricted writers sharing a page are not made
safe just by agreeing which bytes each owns.

Current Rust evidence is partial and does not prove conformance to every timing,
semantic and lifecycle rule above:

- The [Rust physical-key transport](../../../source-rs/platform/contracts/input/input.rs)
  is a small experimental key-event ABI without the full text/layout model.
- The [matrix child queues](../../../source-rs/platform/libraries/matrix/world/children/children.rs)
  buffer 16 ordinary events per stream across four bounded streams plus one
  reserved keyboard-cancellation boundary. They preserve button edges and
  group-local order during motion coalescing, emit scoped cancellation on
  overflow, and fetch events via IPC replies rather than a shared cross-process
  event ring.
- [Input routing](../../../source-rs/platform/libraries/matrix/world/input/input.rs)
  exercises independent local targeting and held-state suppression.
- Owner-only registration has explicit channel/group retirement notifications
  that drain before table storage is reused; nested routers pause upstream
  polling during that drain while continuing local dispatch.
- Still open: restricted app producer grants, discovery and per-producer quotas.

## Boundaries not selected here

The [focus contract](focus_routes.md) defines group associations and recursive
local selection. The [presentation contract](rendering.md) defines
accepted-layout hit-testing, served masked capture and pointer-target cursor
preferences.

Not settled here: multi-controller app arbitration, multi-size rendering, exact
scene/mask publication protocols (the shared interaction description does not
fix them), wire encodings, key/control registries, timestamp clocks, queue
limits, snapshot protocols, action schemas and text-input protocols. Existing
Rust numeric constants are not production standards.
