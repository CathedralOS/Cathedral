# Placement, rendering demand and presentation

| Field | Value |
| --- | --- |
| Contract status | Current |
| Specification coverage | Partial |
| Implementation coverage | Partial |
| Last reviewed | 2026-10-25 |

## Scope and ownership

On 2026-10-23 the owner accepted these presentation boundaries. They set
presentation policy and backend independence, not a production drawing
vocabulary or GPU ABI. The [focus](focus_routes.md), [input](input.md) and
[IPC custody](../communication/ipc.md) contracts own their respective areas.

A program's execution, its presentations and their placement are separate. A
presentation is content arranged inside an owner's environment. A view is an
arrangement of presentations; it need not sit on a physical display (another
desktop, offscreen workspace or nested layout can supply placement).
Distributions need not expose a desktop abstraction.

The enclosing matrix owns placement policy. Its layout manager or chrome can
implement docking, tabs, desktops or floating windows over authorized
presentations. The compositor enforces granted geometry and output authority.
These roles need not live in separate processes.

Apps draw for assigned local dimensions and may report layout preferences; they
need not know global desktop position, sibling layouts or physical display
topology. Moving a presentation between arrangements never reparents its process
or changes its storage/sandbox authority.

## Drawing commands and completed images

On 2026-10-25 the owner accepted both completed-image presentation and optional
bounded platform drawing. Apps may submit prepared drawing commands, completed
images or a mix. Custom renderers and games need not express rendering as UI
commands. This selects the two routes, not a fixed opcode set or GPU ABI.

App libraries own layout, text shaping and positioned glyph selection. The
rendering service may rasterize prepared glyphs and shapes and composite images.
Font/image file parsing and resource preparation stay isolated from final target
writes; the renderer still validates prepared resources and bounds their work.
Drawing glyphs grants no accessibility, text extraction or capture authority.

Participating matrices may forward commands and authorized resource references
with placement and clipping instead of rasterizing an image at every level,
while keeping their policy and interception rights. Effects or incompatible
resources may still require intermediate images; neither route promises
zero-copy or lower latency without measurement.

The rendering service reads admitted shared backing. The kernel provides
mapping, isolation and notifications — not image fetching, glyph interpretation
or a central rendering-resource store. Resource availability, destination
funding and submission feedback follow the
[resource contract](rendering_resources.md#unavailable-resources-and-submission-results).

## Final target writers

On 2026-10-25 the owner settled the row-leasing boundary: independent apps
submit commands or their own images, never writable sub-page slices of the final
framebuffer. The renderer owns all final target writes. It may split work into
disjoint rows among its own workers, but those internal borrows do not isolate
across processes. Shipping with Cathedral neither exempts a component from
hardware isolation nor makes a Rust slice stop arbitrary native stores.

Forwarding image references avoids copies through ancestors, though final
composition still uses memory bandwidth. Command submission lets the renderer
draw into the final target without handing that target to producers. Neither
path promises universal zero-copy. Any future direct-write optimization needs
enforceable memory boundaries and safe completion/reclamation; it is neither
part of nor a blocker for the ordinary app contract. GPU import and
synchronization are separate work.

## Owner-managed placement

Each presentation has a placement owner; other participants request changes
through granted interfaces so apps need not update for every new layout feature.
Owner-provided decorations can start movement directly. App-drawn decorations
may ask for owner-managed move or resize tied to an authorized interaction. The
owner interprets that request under its policy: floating, docking, reordering,
moving between arrangements or refusal.

Selecting an input route never implicitly raises, reveals, resizes or moves a
presentation. Chrome can combine separately authorized operations into familiar
actions. Agents follow the same rules; changing a shared presentation affects
every viewer.

Extra consumers of an image do not create independent app state. A second
independently sized or navigable presentation depends on app support; it is
neither required nor proof of independent document state. An agent's private
focus route or offscreen view does not isolate changes to a shared app.

## Rendering demand and execution

Minimize and restore are layout or distribution operations, not universal
program states. Hiding a presentation can drop display demand while keeping
placement. Inactive tabs, offscreen arrangements and mobile navigation can
likewise change demand without a desktop minimize operation.

The owner tells the producer the resulting demand for its presentation. When no
new frames are requested, the producer may skip unnecessary drawing; this never
suspends execution, withdraws input authority or blocks publishing input
acceptance and doing authorized work. Execution stays budgeted. Losing focus
alone does not remove rendering demand, and continuing to run grants no
click-through access to hidden content.

Authorized previews, capture or other visible presentations can still require
pixels. Demand need not be binary; consumers may need different update rates.
Negotiation, scheduling and supported sizes are left to implementations, with no
unlimited-production or simultaneous multi-size guarantees.

A scoped read-only shared status mapping with change notifications is a
supported way to publish dimensions, configuration and demand. An app sees only
its own authorized state, never a fullscreen PID or global sibling registry.
Publication must be coherent; notification alone is not the state, and reading
status proves neither image completion nor custody. The compositor may bound or
decline unwanted submissions; a demand hint cannot stop a program from spending
its own execution budget.

## Hit-testing and displayed state

The owner chose to route against the latest coherently accepted hit-test layout
rather than requiring exact agreement with the displayed frame. Each routing
decision uses one consistent local layout, including transforms, bounds and hit
regions. Once targeted, an event cannot silently jump to a replacement target.
Apps validate actions against their current state.

Displayed pixels may lag accepted routing state, and under load or queued
rendering that lag can exceed one frame. This baseline requires no display-frame
barrier or cross-matrix atomic scene commit. Tying a screenshot action to its
captured layout and rejecting stale actions is an optional future feature, not a
guarantee for ordinary coordinate input.

## Capture

An authorized consumer can request fresh pixels without restoring, raising or
moving a presentation. This creates bounded rendering demand subject to provider
support and grants, not immediate completion. Capture requires an explicit
capability to the supplied compositor, which returns a buffer containing only
authorized output with masks already applied. Never hand a consumer the unmasked
original paired with instructions to ignore protected pixels. Copying is not
required when backing can safely give the same guarantee. Mask format,
publication and detailed privacy policy are unspecified here.

Agents may use accepted semantic operations or granted input routes. Ordinary
visible pointer hit-testing still respects occlusion; screenshot access grants
no permission to click through another app. Coordinate targeting follows the
accepted-layout rule above, not a guarantee that a prior screenshot is current.

Input acceptance metadata describes permitted interactions; it need not hold
passwords or document contents. Apps and libraries must not publish private
values through that interface. Pixel masking does not erase data an app
independently exposes, and this contract requires no second general-purpose
confidentiality system for ordinary interaction descriptions.

## Cursor presentations

Cursor renderers can supply bounded surfaces/assets, positions and hotspots
through scoped compositor interfaces. Drawing a cursor requires no writable
access to the full output and grants no input authority. The owner enforces
placement, clipping and stacking; overlays above unrelated presentations need
authority.

Cursor preference follows each pointer's hover or capture target, not keyboard
focus. That target can request an asset/style or no cursor. A nested matrix
resolves its internal target and propagates the resulting request through its
owner-controlled presentation interface. This is a composed pointer-target path;
it does not require a separately registered cursor focus group, and ancestors
need not each render an extra cursor.

The effective leaf target picks the cursor subject to the Matrix chain's
delegation and policy. An app registers bounded assets/backing and hotspots
through its cursor interface; it need not redraw the cursor or reply on every
pointer move. An authorized final renderer can track position using the selected
asset without per-ancestor pixel copies. Actual latency still requires
measurement. Shared asset custody follows the rendering-resource contract.

Requests last only for that pointer and target lifetime. Leaving the target,
ending capture or losing the target restores owner policy; stale suppression
cannot hide unrelated pointers or protected outer UI. No-cursor requests affect
visuals only; relative-motion locking, confinement and drag capture require
their own grants. A game may request hiding and draw its own cursor in its
normal frames.

Cursors carry no required agent/remote badge or authenticated source label and
do not reveal upstream source classes; see
[input provenance](input.md#upstream-provenance-is-not-input-metadata). An
enclosing owner's separately authorized session-status UI is not the child's
cursor and cannot be suppressed by a child cursor request. This requires no
owner-side indicator policy and grants no extra capture or observation rights.

## Scoped fullscreen

Fullscreen requests the presentation owner's available content area. The owner
may grant it locally and optionally request fullscreen for its own presentation
from its parent; each ancestor applies its policy. If propagation stops, the
child is fullscreen only within the granted area. Forwarding through a sibling
compositor service requires supplied authority; process-tree adjacency grants
nothing.

The owner can hide or exclude competing presentations and update their demand,
though independent capture or other consumers can still require frames.
Fullscreen never exposes competing identities, transfers unrestricted buffer or
device access, or defeats enclosing supervision and protected recovery. The
owner may withdraw it or present authorized overlays at any time.

## Image forwarding and backend execution

Participating matrices must be able to forward authorized image/scene references
with placement and clipping without materializing a pixel image at every
ancestor. This is not a universal zero-copy guarantee: custom hosts may
intercept or render their subtree, and effects or incompatible formats may need
intermediates. Forwarding never bypasses host authority.

Software composition, GPU composition, hardware display planes and direct
scanout are execution choices beneath this contract. Fullscreen lets the backend
consider direct scanout without guaranteeing compatible formats, effects,
capture behavior or hardware support. Cursors need not each consume a hardware
cursor plane; general composition is always a fallback.

Compatible image sharing avoids transport copies while final composition still
reads and writes pixels. The protocol must not require CPU readback or a
blocking CPU completion wait at every ancestor. Authorized completion
dependencies can accompany references; concrete device synchronization is
unspecified.

Submission, render completion, presentation and safe reuse are separate stages.
Published images require enforceable custody covering writable aliases and
device access; backing stays alive until readers and devices finish. A status
flag or cooperative fence promise cannot contain a hostile writer, and spatial
isolation (including whole-page leases) does not prove temporal custody.

The [resource contract](rendering_resources.md) owns authorized image versions,
leaf-funded local sharing, remote upload and retirement/reclamation. An image
reference does not force the renderer to map producer memory directly.

## Evidence and limits

Current Rust evidence is partial:

- **Flattened placement:** The
  [Rust session experiment](../../../source-rs/distribution/lab/compositor/SESSION.md)
  exercises root-resolved placement and clipping across processes without
  ancestor pixel buffers; the
  [rendering investigation](../../../source-rs/distribution/lab/rendering/README.md)
  compares flattened leaves and ancestor copies. Neither proves general views,
  demand negotiation, capture, fullscreen propagation or GPU support.
- **Bounded cursors:** The Rust
  [owned-surface path](../../../source-rs/platform/libraries/matrix/world/surface/README.md#bounded-cursor-presentation)
  includes an experimental bounded cursor primitive preserving recursive
  clipping, subtree stacking, visibility and retirement without a full-screen
  cursor buffer. The installed Split matrix demonstrates a scoped producer and
  owner-funded cursor. The
  [pointer-target policy](../../../source-rs/platform/libraries/matrix/world/input/cursor/cursor.rs)
  accepts default/hidden preferences on delivered local pointer aliases; Stock
  and Split hosts compose the effective preference up their interaction
  connections independently of keyboard focus (demonstrated by Notes F6 in the
  ordinary desktop). Desktop fixtures test target exit without further motion,
  nesting and independent physical/producer suppression; host tests cover drag
  targeting, cancellation, geometry changes and stale bindings. Assets, relative
  lock and confinement are separate work; upstream attribution is not an
  ordinary cursor feature, and owner-side status UI is separately authorized.
- **Display demand:** The Rust
  [demand mechanism](../../../source-rs/platform/libraries/matrix/world/demand.rs)
  carries a child-local no-frames hint through `POLL`, composed across matrices
  without replacing input or surface grants. Notes and Colors defer drawing
  while continuing state work. The installed
  [Split demonstration](../../../source-rs/distribution/applications/split/README.md)
  hides its right note while an independent input participant edits it, then
  restores its updated content; the desktop fixture checks hidden edits, zero
  child drawing submissions and cold-open saved data. This is bounded display
  demand, not rate negotiation.
- **Masked capture:** The installed Split capture provider adds bounded frame
  demand to its Notes source, including while hidden. A recipient requests one
  fixed owner-masked crop, receives sealed output and presents it in its own
  rectangle. The
  [capture integration](../../../source-rs/distribution/applications/split/session/capture/capture.rs)
  uses the
  [platform lease/raster mechanisms](../../../source-rs/platform/libraries/matrix/capture/README.md).
  This is leaf-source software evidence only: no app-published masks, recursive
  source readiness, arbitrary views, remote capture or GPU synchronization.

This policy does not freeze that lab encoding. Exact drawing vocabulary,
scene/mask publication, view APIs and device-failure recovery stay outside this
contract. Alternatives live in the
[rendering proposal](../../proposals/0000_rendering_and_composition.md).
