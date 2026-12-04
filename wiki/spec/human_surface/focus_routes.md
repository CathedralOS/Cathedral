# Focus groups and recursive routes

| Field | Value |
| --- | --- |
| Contract status | Current |
| Specification coverage | Partial |
| Implementation coverage | Partial |
| Last reviewed | 2026-10-23 |

## Scope and ownership

On 2026-10-23 the owner accepted this topology and transition baseline on top of
[input delivery](input.md) and [logical channels](input_channels.md). Platform
protocols supply scoped registration, routing and transition mechanisms; matrix
programs pick local selection policy. The kernel supplies generic isolation, IPC
and scheduling, not window cycling or application focus policy.

A focus group binds authorized channels to a shared local selection. A focus
route is the chain of selected direct children across matrices. Neither is a
global user identity, view, cursor image or kernel IPC channel. The system
supports a funded number of groups with no privileged human/agent classes. Apps
need not create a separate input interface per group.

## Registration and exclusive control

Registering a group requires a grant from the supplying matrix. Creating a group
returns private authority to set its local selection, bind permitted channels
and unregister it. Creation grants no authority over other groups or over
sources, destinations or presentations outside existing grants. Knowing an ID
grants neither control nor observation rights.

Each group has one controlling owner; shared control is outside this baseline.
Cursor and shortcut handlers may send requests to that owner, which decides
under its policy; sending requests or drawing a cursor grants no control. The
enclosing matrix keeps supervisory authority within its grants and may constrain
or terminate the group.

The owner serializes accepted selection changes and input routing. Requesting a
change does not prove it took effect. Input depending on that change must be
ordered after the accepted transition or tied to the intended valid selection;
delayed requests must not silently redirect input meant for an earlier target.
The acknowledgement and ordering wire mechanism is not frozen.

Unregistering a group retires its binding and resolves active interactions.
Reused storage or delayed requests cannot control a replacement group. Owner
failure follows
[subtree lifetime](../execution/components_and_matrices.md#matrix-failure-and-subtree-lifetime)
and IPC custody rules instead of leaving orphaned route ownership.

## Local selection and recursion

Each matrix selects one direct child, or none, per group. Selecting a child
matrix lets input flow into that child's router. A child cannot select itself in
its parent, and a parent's local group control gives no access to the child's
internal selection controls; explicit supervisory grants are separate.

Children receive scoped channels and authorized routing associations, never the
full ancestor route, global group IDs or sibling state. Cross-boundary
associations must be explicit, never inferred from matching names or IDs.

Local selections persist when an ancestor stops forwarding. Breaking the
upstream route does not clear a child's selection or require a global
inactive-focus state; the child can still receive input from independent
authorized sources. When forwarding resumes, retained local selections apply if
their targets and grants remain valid. Silence alone signals no focus or
authority change.

Ending an incoming interaction does not change local selection. Cleanup of a
stopped stream propagates to prior recipients as needed without clearing
unrelated groups, independent sources or remembered selections.

## Targeting and presentation are distinct

Channels can share a group while targeting events differently:

- Keyboard-like input follows the group's selected route.
- Pointer motion uses that pointer's position and permitted hit targets.
- An active drag follows that pointer's capture.
- Controller input follows selection or an explicitly authorized fixed target.

A keyboard and pointer can share selection while an agent has its own group.
Several pointers can share selection while keeping separate positions and
captures. Drawing a cursor grants no submission, selection or capture authority.

The router resolves clicks against authorized scene/hit-test data. Local policy
picks select-only or select-and-deliver behavior. A selecting gesture's target
is fixed when routed; later movement or replacement cannot retarget it.
Forwarding into a child matrix continues the gesture rather than synthesizing a
duplicate press. Consumed selection gestures must never leave an unmatched
release or activate a recipient that never saw the press.

Changing keyboard selection alone does not automatically cancel an independently
authorized pointer capture. Capture stays bounded by its grant and target
lifetime; if its forwarding path is withdrawn, the router resolves the active
interaction instead of stranding it or transferring it to a new target.

Selection grants no restore, raise, stacking, visibility or capture rights.
Stock chrome may combine separately authorized presentation and selection
changes. The [presentation contract](rendering.md) separates rendering demand
from input authority; detailed hidden-target and scene/hit-test rules are
separate.

Several groups may select an app at once. Selection notifications, where
exposed, must name the scoped association rather than offering only one app-wide
boolean. Apps assign channels to internal roles and may use shared state,
independent carets/players or explicit exclusive control. Independent routing
does not promise independent app state.

## Selection changes and outstanding input

Standing routing grants are separate from whoever is currently selected.
Switching selection never mints general authority over the new recipient.

When a switch interrupts an interaction:

- Cancel affected events still owned by the router.
- Send an ordered loss/cancellation boundary to the old recipient and resolve
  held state there.
- Suppress already-held controls until release so they cannot activate the new
  recipient; a release ends an old interaction rather than starting a new action
  at the new target.
- Keep independent source contributions intact.

Cancellation applies only to the affected stream or association. A nested matrix
can propagate cancellation while keeping its local selections. Cancellation is
protocol state — not a new click, permission to select elsewhere, or rollback of
executed work. A failed recipient need not acknowledge before the owner stops
delivery, though cleanup must preserve memory and transport custody.

Events already published into IPC may still be read and cannot be assumed
retractable. Router-owned events and published messages are different commit
stages. Concrete IPC enqueue/closure and shared-ring publication rules must
define that boundary and ordering before freezing their APIs. There is no
universal one-event exposure limit, and this contract does not solve general IPC
revocation by claiming delivered work can be undone.

## Evidence and limits

Current Rust evidence:

- The [local router](../../../source-rs/platform/libraries/matrix/world/input/input.rs)
  and [child queues](../../../source-rs/platform/libraries/matrix/world/children/children.rs)
  test separate targeting, cancellation and held-key suppression across four
  bounded upstream streams. Host proofs cover independent selection, scoped
  overflow, fair draining and recursive cancellation without dropping the next
  fresh press.
- Explicit associations let channels share a group's selection while keeping
  independent capture. Group-local order survives recursive forwarding, and
  keyboard-only cancellation leaves a pointer drag active. Host proofs cover
  these transitions and refuse silent stream reassociation. The normal desktop
  pairs distinct pointer and keyboard channels in one group.
- The owner control endpoint creates/releases groups, registers/retires channels
  and selects a local target. Group retirement follows channel retirement;
  replacing the last channel preserves remembered selection through nested
  routers. Ordinary child connections cannot call these operations.
- Explicit producer grants supply a private group, with click-to-focus separate
  from pointer delivery. Manifest/broker acquisition uses a separate producer
  connection with bounded stock grants; default apps get no production
  authority.

Still unimplemented: general independent controller delegation, live
reassociation, full capture semantics, wire schemas, group limits and transition
acknowledgements. Recursive event forwarding is an implementation baseline, not
a mandated production transport, and host proofs do not yet cover a full
multi-group desktop or producer registration service.

[Placement and rendering demand](rendering.md) live in a separate partial
contract that also defines accepted-layout hit-testing and pointer-target cursor
preferences independently of keyboard selection. Exact mask publication,
protected indicators and protected-prompt protocols are not selected here.
