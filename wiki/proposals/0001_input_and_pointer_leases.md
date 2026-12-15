# Input sources and scoped pointer leases

The accepted [input foundation](../spec/human_surface/input.md),
[channel contract](../spec/human_surface/input_channels.md), and
[focus contract](../spec/human_surface/focus_routes.md) govern delivery,
registration, exclusive group control, channel links, and nested selection,
overriding any conflicting seat or focus text below. The accepted
[input provenance rule](../spec/human_surface/input.md#upstream-provenance-is-not-input-metadata)
also supersedes mandatory attribution: upstream source details stay private
unless explicitly disclosed. The rest of this proposal works out protocol
details without adding an app-visible physical-vs.-synthetic split. The
[presentation contract](../spec/human_surface/rendering.md) now covers
accepted-layout hit-testing and per-target cursor preferences.

Input should flow through logical pointers driven by authorized sources — a
hardware mouse is just one source. A Matrix can delegate a pointer inside its
subtree without handing an app the operator's mouse or keyboard focus.

| Status | Scope |
| --- | --- |
| Proposed | Candidate design, not an accepted contract |
| Specification owners | Partial [input](../spec/human_surface/input.md) and [compositor/seat](../spec/human_surface/compositor_and_seat.md) contracts; remaining choices here stay proposed |
| Implementation evidence | [Pointer lab](../architecture/distribution/labs/compositor.md#logical-pointer-experiment) tests one physical and one scoped synthetic pointer; seats, multiplexing, and nested leases are unbuilt |

## Separate the objects

The [windowing design](../design/part_6_human_surface/00_windowing_and_compositor.md)
already expects multiple cursors, agents, and remote collaboration. Accepted
specs split motion, cursor visuals, keyboard focus, and action rights so a
cursor never requires a full seat.

| Object | Responsibility |
| --- | --- |
| Input source | Emits normalized events from hardware, an agent, a remote peer, or replay |
| Source binding | Lets a source drive a logical pointer; keeps enforcement details private to owners |
| Logical pointer | Tracks ID, position, button state, and capture inside an allowed coordinate space |
| Cursor visual | Draws the pointer sprite, hotspot, and visibility with no automatic origin tag |
| Pointer lease | Grants bounded control or observation inside a Matrix subtree and lifetime |
| Focus group | Local channel grouping and selection; see the [focus contract](../spec/human_surface/focus_routes.md) |

A pointer ID is not a capability: knowing it grants no motion, click injection,
observation, or capture. A visual-only collaborator cursor needs no right to
click buttons, and moving an active pointer does not automatically grant
keyboard focus or control of another pointer.

```mermaid
flowchart LR
    hardware[Physical input provider] --> bindings[Platform source bindings]
    virtual[Agent or remote source] --> bindings
    bindings --> pointer[Logical pointer state]
    pointer --> routing[Scoped input routing]
    routing --> app[Authorized Matrix or app]
    pointer --> visual[Authorized cursor renderer]
    assets[App cursor resource] --> visual
```

The platform enforces binding, routing, and disclosure rules. Distributions set
default device profiles and visuals within those rules. The kernel handles
isolation, device access, and IPC — it never knows cursor names, acceleration
curves, or which child sits under the pointer.

## Default pointer and multiplexing

Startup policy can create an operator pointer driven by local mice, or give
each device its own pointer. A remote session or app can receive a separate
lease without replacing that default binding.

ZII gives an inert empty state, not ambient authority: a zero or missing
pointer lease does nothing. Creating the default pointer and binding hardware
takes explicit authority, matching the
[substrate's zero-state rule](../design/part_0_foundations/01_omega_substrate.md).

Multiplexing sits above normalized device events. Track each source's identity
and held buttons until the binding combines them: if two sources share one
pointer, releasing a button on one must not clear the other's held button, and
unplugging a device must drop its held state. The contract must pick a merge or
exclusive-control rule and define event order.

The owner enforcing physical recovery may track hardware origin privately. A
child cannot forge that right by naming a pointer "operator", and apps get no
physical-origin flag or query: they consume authorized input without knowing
whether it came from a human, software, a remote user, or an analysis harness.

## Delegation inside a Matrix

A host can only delegate pointer rights it already holds. A child lease scopes
the subtree, coordinate space, allowed actions, and lifetime — it cannot reach
outside its bounds, hit siblings, or click root protected prompts.

Each host applies its own transforms and routing rules; flattening the scene
for drawing never skips input interception, clipping, or occlusion. Under the
[accepted-layout rule](../spec/human_surface/rendering.md#hit-testing-and-displayed-state),
displayed pixels may lag hit-testing: each routing step uses coherent layout
geometry and fixes its target without requiring exact displayed-frame matching
or screenshot-context checks.

Capture is scoped to one pointer, target, and grant. A pointer lease does not
hide the operator's cursor, hijack another pointer, or move keyboard focus.
Click-to-focus can be an explicit policy, not an automatic power of every
cursor.

For example, a collaborative editor can host three participant pointers and one
agent pointer: participants get visual markers only, the agent gets bounded
motion and clicks inside the document, and the local operator keeps their own
pointer and reserved escape path.

## Cursor attribution and indicators

The [presentation contract](../spec/human_surface/rendering.md#cursor-presentations)
covers bounded cursor surfaces, per-target cursor choices, hide requests, and
owner-controlled handoff. Hiding a cursor does not lock or capture the pointer,
and keyboard focus does not pick the cursor shape.

A host may display session info it already knows in its own chrome without
granting observation rights to children. No mandatory agent label, remote
badge, or hidden-target tag is required. Apps can supply custom cursors or ask
to hide the cursor without learning what drives it; app text is never trusted
identity.

Cursor assets follow [resource lifetime](../spec/human_surface/rendering_resources.md).
Cursor pixels never grant input rights or cover protected prompts.

## Lifetime and bounded work

Pointer state and queued events must separate lease generations so reusing an
ID after a crash never delivers stale clicks to the replacement app.
Revocation, source disconnect, target exit, and host death all need clean
capture release and cancellation; aborting a drag must never turn into a click
on another window.

The current focus doc says already-queued events drain; pointer revocation must
reconcile that with cancellation and the
[rules for already accepted operations](../spec/communication/ipc.md#established-connections-and-service-authority).
This proposal does not make revocation undo already-committed input — the final
spec must pin the commit point and how both sides clear held state without
triggering new actions.

Cap pointer count, event queues, update rates, and cursor memory separately.
Holding a big shared bitmap is not permission to spawn unlimited cursors.
Motion may coalesce where event mode allows, while button and capture changes
need strict order or an explicit reset. Always reserve platform capacity so a
flooding source cannot block operator recovery.

## Accepted topology and remaining presentation choices

The [focus contract](../spec/human_surface/focus_routes.md) replaces
mandatory-seat designs with explicit channel links and private groups. The
[channel contract](../spec/human_surface/input_channels.md) defines
channel-tagged delivery and app-owned roles. Cursor handoff is settled in
[presentation contract](../spec/human_surface/rendering.md#cursor-presentations),
and upstream privacy in the
[input provenance rule](../spec/human_surface/input.md#upstream-provenance-is-not-input-metadata).
Compatibility adapters must preserve those boundaries.

## Acceptance evidence

Before accepting this proposal, prove:

- Two hardware sources sharing one pointer, and two separate pointers, with
  clean button state across disconnects and rebinds.
- A visual-only lease that cannot click controls, and a child lease that cannot
  hit siblings, parents, or protected prompts.
- Nested transforms, clips, occlusion, and scene edits with matching cursor
  position and hit targets.
- Capture cancel, source/target/host crashes, and stale queues with no stuck
  buttons, leaked rights, or stray clicks on replacement targets.
- Shared app cursor assets, bounded memory, and owner restore on target exit
  without forced origin badges or per-parent redraws.
- Identical input from hardware, remote, and software sources exposes no origin
  flag to children, while blocking children from forging physical recovery
  gestures or reading unrelated state.
- Explicit seat/focus and compatibility rules, with quotas stopping a noisy
  source from starving routing or cursor updates.

The [pointer lab](../architecture/distribution/labs/compositor.md#logical-pointer-experiment)
tests separate physical/synthetic IDs, clipping, capture, cancellation, and
app/source crashes, but its two app slots, fixed cursors, and boot-wired source
do not prove production seats, multi-device input, protected prompts, or nested
delegation. The [session lab](../architecture/distribution/labs/compositor.md#persistent-input-and-hosting-experiment)
adds separate host/child processes, input regions, waits, and narrowed keyboard
focus (the child gets only Enter, synthetic clicks cannot steal focus, and host
death revokes child input). Queue cancellation on focus change gives partial
evidence for
[focus transitions](../spec/human_surface/focus_routes.md#selection-changes-and-outstanding-input),
not full multi-group support. Acceptance updates the compositor/seat spec,
contracts, and conflicting seat/agent design prose.
