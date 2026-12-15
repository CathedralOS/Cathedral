# Chapter 00: Windowing & Compositor

The accepted [compositor and seat contract](../../spec/human_surface/compositor_and_seat.md)
defines replaceable desktop programs and the protected outer recovery chrome.
Under [ADR 0002](../../decisions/0002-kernel-platform-distribution.md), shipped
desktop programs live in `distribution/` while shared authority checks live in
`platform/`. The broader trusted-prompt, capture, and seat ideas below remain
design work.

Three other accepted contracts cover parts of this chapter:
[input](../../spec/human_surface/input.md) owns buffered event delivery, event
formats, target registration, and nested mappings;
[focus](../../spec/human_surface/focus_routes.md) owns local focus selection and
transitions; and [presentation](../../spec/human_surface/rendering.md) owns
placement, render demand, and scoped fullscreen. Because presentation is
separate from execution, hiding a window or stopping frame requests does not
automatically suspend a subtree. Detailed view and rendering protocols below
remain design work.

> The compositor owns window arrangement, input routing, and the trusted path that lets a human know which app they are talking to.

## The Legacy Model

X11 and its descendants treat the display server as a shared, trusting bus. Any connected client can usually snoop global input, read the clipboard, screenshot other windows, register global hotkeys, and draw anywhere—a threat model built for one cooperating user on one trusted host. Wayland tightened this, yet security-critical rules still vary per compositor: who owns focus, who can read the clipboard, and whether a window can impersonate another. Worst of all, the user has no reliable way to tell which app owns the surface in front of them. Overlays, borderless popups, and fullscreen takeovers let a hostile app fake a password dialog, a system prompt, or another app's chrome. Legacy display systems have no trusted path.

## The Cathedral Model

The compositor is a privileged broker, not a shared bus. It gates input, clipboard, notifications, and window state behind capabilities, and it guarantees a **trusted path**: a screen region and interaction flow that no untrusted app can draw over, spoof, or synthesize. Input events follow capabilities. An app receives keystrokes because the compositor delegated focus to its surface, not because it subscribed to a bus. The compositor also displays app identity ([[identity_and_principals]]) directly, so the user can always answer "which app is this?" without trusting the app.

This chapter covers window management and its trust boundary. Permission-grant gestures—the file picker, share sheets, "open with"—mint authority and live in [[human_permission_ux]]. Media decode, GPUs, and the low-level display pipeline live in [[media_and_graphics]].

Beneath this interface, the [rendering and composition proposal](../../proposals/0000_rendering_and_composition.md)
sketches how scenes and pixel resources work. It separates host layout and
authority from pixel storage and final rendering without changing the rules for
input, capture, protected layers, or distribution ownership.

## Layers and system prompts

The compositor stacks surfaces in named layers instead of one flat list: normal app windows, desktop chrome (panel, dock, status) above them, transient overlays like notifications, and at the very top the **system-prompt layer** for login, unlock, permission dialogs, and secure text entry. The OS draws that top layer itself—this is the trusted path. Nothing can draw over it, capture it, or imitate it, and input aimed at it goes straight to the OS without touching any app stage. In the table below, that layer is the "system prompts" row.

The display powers, in one chart:

| Surface power | Who holds it | Notes |
|---|---|---|
| Draw into your own window | Every app | Comes with having a window; all an app ever owns |
| Everyday chrome and background | Authorized selected programs | Separate replaceable roles; system realm supplies defaults |
| Outer recovery chrome | Enclosing system | Protected OS-key long press restores it; not required inside nested matrices |
| Custom chrome | Authorized selected program | May hide recovery chrome, never disable the outer recovery gesture |
| Host other apps' windows in your scene | Sandboxes, virtual desktops, custom chromes | The hosted app can't tell; its file/network authority is untouched |
| System prompts | OS only | Above everything, including a fullscreen custom chrome |

## Default programs, overrides and recovery chrome

The system realm ships default desktop programs. Users with the right authority
can choose a custom chrome, background, or other desktop program. The background
is an independent role, not necessarily part of the chrome. Standard override
slots could hold these choices, though no slot schema or lookup order has been
accepted yet.

The outer system keeps a protected recovery chrome. A custom desktop can hide
it, but cannot remove it or intercept the physical OS-key long press that brings
it back. That input and display route stays outside the custom chrome's failure
boundary, so recovery still works even if the custom desktop's Matrix crashes.
Recovery cannot rescue a crashed kernel or every failed hardware driver; exact
controls and how the recovery process stays resident remain implementation work.

Nested Matrices do not need recovery chrome. A parent can give a child a scoped
copy of the system realm with default programs, and each child can pick its own
overrides within its authority. That copy never grants physical-input authority
or access to the outer recovery route. Forks can replace the distribution's
default programs; the platform enforces the protected boundary rather than
prescribing a second full desktop.

Drag-and-drop and permission-grant UIs stay under [[human_permission_ux]]. The
recovery contract does not freeze those protocols or the broader secure-prompt
layer above.

## Recursive composition

The retired Rust [matrix boundary lab](https://github.com/CathedralOS/Cathedral/blob/7b8c1fa8c0a88febf0a86456f5580bc65e7cca67/source-rs/distribution/desktop/README.md)
ran the same local input and grant logic at two nesting levels. Its child
protocol exposed only the child's own bounds, attenuated keys, and local input,
hiding parent position, sibling metadata, and nesting depth. It did not
implement the full recursive compositor below or full confinement; rendering
integration, delegated process admission, and the kernel metadata and timing
audit were unfinished at the time. Follow the [current workspace guide](../../architecture/distribution/workspace.md) for the installed Matrix.

The [scene-submission proposal](../../proposals/0000_rendering_and_composition/scene_submission.md)
explores forwarding authorized scene descriptions and resource handles up this
host chain so each ancestor does not have to copy an image on every frame. The
Rust rendering fixture does not yet specify or implement delegation and host
interception for that route.

Instead of a single privileged process, the compositor is a recursive interface any surface holder can implement: mint child surfaces, receive their frames, route input down, and present the result upward. Any component that owns a surface and can spawn children can offer this interface to them, so composition nests naturally.

A component imports the `Compositor` protocol (the boundary trait and its numbered wire schemas), implements it, and binds the child's compositor capability to its own endpoint at spawn time. The child resolves its compositor from its environment and submits frames as usual; it cannot tell whether the other end is the root compositor or a parent app. This is the synthetic-realm pattern ([[filesystem_as_database]]) applied to display: give a child a capability to an interface, then serve that interface yourself. A nested compositor is often a thin proxy that forwards everything it does not intercept to its own compositor, overriding layout and input without reimplementing rendering.

Compositing a child grants display and input control over it. The parent sees every pixel the child draws, feeds it input, and can lie about size, focus, and visibility. It grants nothing else: the child keeps its own file, network, and device capabilities from the real authority chain.

That is also how observation works from the host's side. A host sees what it hosts by construction because its children hand it their frames. A dev harness or test runner observes the app it spawned without needing a grant, and no privacy flag protects a surface from its own host. Privacy flags protect against capture grants and siblings, never against your compositor. That is why system prompts are safe (the OS root hosts them) and an app inside a hostile host is not.

The trusted path survives nesting. Trust prompts escalate to the root, where the OS draws them over everyone and addresses the principal using the identity in the authority graph, regardless of who composites it. A nested compositor cannot phish its children. Leases and gating follow the tree too: when a parent dies, the root tears down its subtree, and an occluded parent that stops pulling frames stops pulling from everything beneath it.

Nesting has no hard depth limit because no level knows how deep it sits. Every level adds a compose pass and an input hop, so the scheduler's CPU and resource budget ([[scheduler_and_resources]]) bounds depth naturally. A runaway nested tree blows its budget and gets throttled or killed like any other runaway.

## One axis from window to virtual machine

Sub-compositing plus synthetic interfaces turns into a virtual machine at the limit. Spawn a guest into an environment whose interfaces point to implementations you serve, and you become its world. That synthesis runs along one axis:

- **Nested compositor.** Intercept display and input. The app believes it has a normal window system.
- **Synthetic environment.** Also bind its filesystem, network, and device interfaces. The app believes it has a whole machine—the container case from [[filesystem_as_database]], extended to the screen.
- **Full virtual machine.** Synthesize hardware and run a foreign kernel.

The split sits at the bottom. A Cathedral-native guest talks through Omega service interfaces, so hosting it is cheap confinement plus local implementations. A foreign OS expecting real hardware needs the hardware-isolation wall ([[kernel_architecture]]): CPU virtualization, trapped instructions, and synthetic or paravirtualized devices whose display framebuffer becomes a surface the host composites. At every depth, the shape is identical: serve the environment the guest expects and composite its output in your window.

## Input

The [input and pointer proposal](../../proposals/0001_input_and_pointer_leases.md)
separates physical and virtual input sources from logical pointers and cursor
visuals, exploring Matrix-scoped leases and multiplexed sources. The accepted
[focus contract](../../spec/human_surface/focus_routes.md) decouples focus from
seats, and the [presentation contract](../../spec/human_surface/rendering.md#cursor-presentations)
lets leaf targets choose cursor styles under their owner's policy. Apps register
shared cursor assets through their compositor service so the final renderer can
track motion without forcing every ancestor to redraw; games can request a
hidden cursor and draw their own pixels.
[Upstream provenance](../../spec/human_surface/input.md#upstream-provenance-is-not-input-metadata)
is not exposed to children: physical, AI, remote, and analysis-tool sources all
obey the same child-facing input and cursor contract. If an owner wants a
session indicator, it draws separate UI—never mandatory cursor labels or an
anti-cheat API.

Input stays split into two layers. Below, an input driver ([[driver_model]]) holds the device's transport capability and translates raw device reports into typed events: numbered wire records for keys, relative and absolute pointers, axes, buttons, touch contacts, pressure, and the like. Every device quirk is absorbed at that boundary. Above, the compositor consumes only typed events and never touches raw hardware, so routing stays device-agnostic.

We standardize the event vocabulary even though input hardware does not standardize at the wire level. HID (Human Interface Device) lets most hardware self-describe its axes, buttons, and usages, making input far more tractable than GPUs. Per-device drivers and quirk tables contain the messy long tail—broken descriptors, vendor gesture firmware, proprietary protocols, devices that lie—so none of it leaks upward. A novel device ships a driver that translates raw input into typed events, extending the vocabulary with a new kind. These events follow the capability, profile, and action layers below; the full set of capability kinds and its registry still need a specification.

### Focus

The [accepted focus contract](../../spec/human_surface/focus_routes.md) separates
routing authority from local focus selection. A registered focus group has one
controlling owner, attaches allowed input channels, and selects a direct child.
Keyboard and pointer handlers can ask that owner to switch selection, though
selection alone grants no raise, restore, or visibility power.

Focus routes nest across Matrices without exposing the full ancestor chain.
Stopping upstream forwarding does not clear a child's local selection or make
its whole environment inactive; independent input sources keep working.

A focus switch cancels affected router-owned events, delivers cancellation to
the old target first, and suppresses held keys or buttons until release so they
cannot activate the new target. Events already queued over IPC may still arrive
(there is no strict one-event bound), and stream cleanup does not erase the
child's remembered selection. Pointer capture is tracked separately and survives
a keyboard focus change only while its own grant, target, and forwarding path
stay valid.

### Global capture and hotkeys

Global capture is a rare, audited capability for screen readers and assistive input that must see events regardless of focus. Under nesting, "global" shrinks per level: a nested compositor can grant global capture inside its own subtree, never outside it, because it only receives the input its parent routes down. "Global" always means global within the host that accepted the registration, whether that host is the root OS or a sandbox three levels deep. Global hotkeys are the narrower cousin: an app registers specific chords with its host's router instead of reading the whole key stream, and the permission is visible at install or launch. Conflict rules when two apps claim the same chord are not yet specified.

### The pipeline

Above the driver, input flows through a pipeline of typed-event stages—gesture recognition, input-method composition, accessibility remapping—on its way to the focused app. Each stage is a component. Powerful stages (global capture, an input method, a remapper, a nested compositor) require a capability to insert themselves, so "global input" is simply a high position in the pipeline, and an app gets raw or cooked events according to the capability it holds. The OS ships a stock key remapper that users can extend or replace like chrome. Third-party remappers require a grant, and system-prompt input bypasses every stage regardless.

Two pressures shape this pipeline. First is latency. Cooked stages cost wait time, not CPU: a gesture recognizer must wait to tell a tap from a drag, an input method buffers keys while composing, and the compositor coalesces high-rate samples to frame boundaries for apps that repaint per frame. High-rate devices (8 kHz pointers, pens) and games get a short-circuit capability for raw input that skips cooked stages and coalescing—nothing else. Events still cross the router, so focus rules and revocation hold; raw input is unprocessed, never unaccountable. Second is security. Because input can leak passwords, any stage that sees keystrokes requires audited authority, and "who can see my keystrokes" is an authority-graph query. System-prompt input (login, unlock, grant prompts) bypasses every app stage and goes straight to the OS, so no input method or capture grant ever sees a credential.

### The vocabulary

The vocabulary pushes device specifics down and meaning up, so the OS core never hardcodes "gamepad" or "VR controller". Those are data, not core types.

- **Capabilities (self-describing).** A device declares its physical controls in an extensible, versioned registry: buttons, typed axes (absolute or relative, linear or angular, range, units), touch contacts, 6-degree-of-freedom poses, skeletal or hand poses, pressure, and haptic outputs. Input devices are bidirectional, so rumble and force feedback are output capabilities. Following HID usages on numbered wire schemas ([[driver_model]]) makes each new capability kind a compatible schema addition. A device describes its real hardware instead of squeezing into an ill-fitting category.
- **Profiles (semantic classes).** Recognizing a set of capabilities as a standard gamepad or XR controller lives in shared, content-addressed, updatable data—like the SDL gamepad database or OpenXR interaction profiles. A new controller gets a named layout by shipping profile data rather than an OS update.
- **Actions (the app interface that does not age out).** An app declares abstract actions ("primary fire", "move 2D", "grab pose", "menu") and a remappable binding maps device capabilities onto them, like OpenXR's action system. New devices work without modifying apps, and accessibility and remapping plug into the same binding stage in the pipeline.
- **The raw escape hatch.** The unprofiled capability stream is always reachable directly, so an unprofiled device is never blocked. Each app chooses its layer: raw, profile, or actions.

These layers have real costs. The capability registry needs an open, curated namespace ([[naming_and_discovery]]). Profiles require ongoing maintenance. Action bindings add latency, so latency-critical apps can read capabilities directly. Predicting a 6-degree-of-freedom pose to a future display time is a real-time task handled by the clock layer ([[time_and_clocks]]). The payoff is a thin typed-event router in the core, where every future device is a capability kind, a profile, and bindings rather than an OS change.

## Cursor

The accepted [cursor contract](../../spec/human_surface/rendering.md#cursor-presentations)
selects each pointer's cursor from its hover or capture target, independent of
keyboard focus. Apps can ask for a style or no cursor. Each Matrix resolves its
internal target and forwards the request under its owner's policy; losing the
target restores that policy.

Cursor programs draw into bounded surfaces rather than writing the whole output.
Hiding a cursor is separate from capture, confinement, or relative-motion lock.
Children cannot hide other pointers or protected outer UI, and the child cursor
contract includes no mandatory agent labels or origin-dependent behavior. An
owner's separately authorized status UI sits outside the child's cursor
contract. Precise pointer-lock APIs remain separate design work.

### Seats

A conventional seat is a policy grouping of channels, focus groups, and pointer
visuals, not a mandatory primitive tying one cursor to one keyboard. The
[focus contract](../../spec/human_surface/focus_routes.md) allows independent
focus groups and multiple pointers sharing one selection. Apps receive scoped
channels and choose their own roles; a visible pointer need not carry input
authority. Physical-input origin and the outer recovery gesture are enforced
separately. Trusted labels and recursive cursor presentation remain design work.

## Legibility and observation

A surface consists of frames plus optional **legibility annotations**: structured descriptions of what those frames mean. Reading and acting are separate problems with separate channels—text and structure serve readers (assistive tech, agents, dev tools), while named dispatch serves action. The tiers compose, and zero annotations is valid ([[omega_substrate]] ZII):

- **Pixels (the floor).** Every surface works via pixel interpretation: a local agent uses OCR and bound detection to read the screen and synthesize actions. Only this tier has universal coverage. A ported legacy app brings its own rendering stack down to the last glyph and emits nothing, so the pixel agent is the baseline contract and structure is an optimization. The floor must work well, not as an afterthought.
- **Text runs.** Published by the text stack as a byproduct of rendering ([[media_and_graphics]]): what text exists, in which surface, and in what order. This covers reading—most of the problem—and cannot drift because the annotation comes from the same draw call that paints the pixels.
- **Semantic nodes.** A toolkit-derived tree of role, label, value, state, declared actions, named hit-targets, and intra-app focus for apps that want full interaction support. Intra-app focus logic stays in the app; the tree only reports its current answer.

Annotations are retained state, not a per-frame stream. A run or node is announced once, updated when its content changes, and removed when it dies. A 60 fps game with a swinging camera emits nothing until a string changes, so steady-state legibility costs zero. Geometry is pulled, never pushed. "Where is this run right now" is a query the emitter answers from its current transforms: per-cluster placements on request, or a coarse quad with an approximate flag when that is all it knows ([[media_and_graphics]]). Skipping this contract is expensive. Proving a tiny tic-tac-toe canary's layout without platform support forced a sibling project to write thousands of lines of headless harness, down to counting dark pixels to find grid lines.

### Observation grants

Observation follows the hosting tree. A host observes what it hosts by construction (see recursive composition above). Everyone else needs a grant from one family, parameterized by subtree, channels (pixels, text runs, nodes, input events), and system-prompt inclusion. Screen capture and read-structure share one grant shape with different parameters, and topology enforces attenuation: a sandboxed Cathedral can grant "read everything" internally and remain bounded at its own root. Only the audited assistive tier ([[human_permission_ux]]) can include system prompts, because a screen reader must speak the attested grant prompt the OS rendered rather than guess from pixels. Agent grants exclude system prompts by default—the human approves grants, not an agent looking over their shoulder. Secure text entry emits nothing to anyone ([[media_and_graphics]]).

### Dispatch

Coordinate input routes against the latest accepted hit-test layout, which may
lead displayed pixels. Each hosting level applies its own bounds and transforms.
Routing cannot silently swap targets after dispatch; pixel-exact screenshot
matching is not guaranteed, so apps validate actions against current state.

The accepted [input contract](../../spec/human_surface/input.md) also supports
advertised semantic actions and standing subscriptions. Stable target IDs avoid
coordinate guessing without freezing availability or app state. Captured-layout
actions or dry-run queries can be explored separately, though neither guarantees
the world stays unchanged before the next action arrives.

### Emission

Emission stays voluntary. The default text stack emits automatically, so most native apps are legible without extra work. Custom stacks emit if they want to. Ported legacy apps never will, and the pixel agent covers them. Incentives drive coverage, starting with the fact that a legible app is one your own coding agent can test and drive ([[testing_and_simulation]]). Organizations or stores can require tiers where buyers care ([[multi_user_and_org_control]]), while the OS core stays neutral.

Whether read-structure is viewport-scoped by default is still open. A full model tree can expose offscreen content—like scrolled-out list items—which reveals more than screen capture over the same subtree, so full-model access may require a higher grant.

## Capture and per-stream compositing

The accepted [capture boundary](../../spec/human_surface/rendering.md#capture)
requires an explicit capability and delivers appropriately masked output, never
the unmasked original. The detailed masking and indicator policies below remain
design proposals and do not change accepted hit-testing or resource rules.

Reading pixels is a grant over a node of the hosting tree. Your own windows are free because they are your output. One window comes from the share picker, where picking it mints the grant ([[human_permission_ux]]). A subtree or the whole screen needs an audited grant. System prompts are never capturable by anyone: capture composites a blank hole over a password dialog.

The compositor composites per audience. A surface can ask capture streams to show something different from the display: absent (a labeled placeholder box) or app-supplied replacement content. The streamer sees their username, the stream sees a styled blocker, and remote desktop sees the redacted composite. Because enforcement happens at composite time, the capture holder never receives the real bytes and cannot skip redaction. Placeholders look visibly like placeholders, so viewers know something is hidden. Only the app that wants a field blanked does extra work, using the same mechanism that hides system prompts. Metadata still leaks—a substituted box keeps its size, position, and update cadence—and we accept that residue rather than claiming to hide it.

Two symmetric facts close the loop. First, every active observation grant (capture, structure, input, injection) displays an OS-chrome indicator that no custom chrome can hide, so being watched is always visible. Second, any app can query for free whether anything holds an observation grant over it. That query reflects the world your host shows you: your compositor answers it, and a hostile host can lie while already seeing everything you draw. A real anti-observation guarantee therefore has two parts: verify via attestation ([[boot_and_trust_chain]]) that the real OS root hosts you, then trust the query. Under an attested root, a game or banking app can confirm it is unobserved—stronger than any legacy OS, where any process screenshots silently. Inside an unattested sandbox, the answer is advisory at best.

## Modalities

Some states pause whole classes of grants at once without revoking them. A **modality** is a master valve: grants stay intact, but the router and compositor refuse to exercise those classes while the modality holds, and leaving it restores everything immediately.

- **Locked.** Nothing is exercisable: capture sees nothing, dispatch is refused, hotkeys go silent, and the agent cursor freezes. The lock screen is a separate world, not a filtered view of the session.
- **Chrome-summoned.** The OS-key long press opens a milder valve while recalling native chrome. Which classes it pauses is still open; injection and capture stop at minimum.
- **Secure entry.** A focused password field acts as a micro-modality: capture and ordinary observers see a blank, input bypasses every app stage, and annotations stop. One carve-out keeps accessibility alive: the audited assistive tier receives masked echo and focus position—never the typed characters—so a blind user can still enter a password.

What happens when an app's self-protection (secure entry, no-capture, input shielding) conflicts with a user-approved observation grant is still open. Passwords clearly favor the app, and an anti-macro game likely does too, though the full per-class table is unwritten.

## Concerns & Design Space

- **Trusted path.** A user-recognizable, unforgeable indicator showing which principal owns the focused surface, plus a reserved region or gesture only the OS can draw (a "secure attention" owned by the compositor).
- **Legibility annotations.** Text runs and semantic nodes as optional, schema-stable channels alongside frames. The compositor brokers them without interpreting them. The pixel agent is the universal floor, and assistive tech uses the richest tier each surface provides.
- **Anti-spoofing.** No app can draw chrome that mimics system UI or another app's identity. Fullscreen, overlays, and always-on-top require capabilities and visible attribution.
- **Input routing.** Keystrokes, pointer, touch, and IME events go only to the focused surface's principal. Global input capture is a rare, audited capability (accessibility, screen readers).
- **Input normalization.** Drivers turn raw HID reports and device quirks into a typed event vocabulary, keeping the compositor and apps device-agnostic ([[driver_model]]). The exact vocabulary and the split between drivers and higher stages still need specification.
- **Input as a staged pipeline.** Gesture recognition, input methods, and accessibility remapping are capability-gated stages between the driver and the focused app. Raw or exclusive low-latency input is a short-circuit capability past the cooked stages.
- **Clipboard.** The gesture mints the grant. Ctrl+V pushes one payload to one app as a one-shot capability, so a "clipboard read" permission never exists and there is no pollable global buffer (the picker principle, [[human_permission_ux]]). OS chrome owns clipboard history. A clipboard manager watching every copy needs a rare audited observation grant, like input capture; on legacy OSes it is a silent keylogger.
- **Notifications.** Attributed to a principal, rate-limited, and spoof-resistant—a notification cannot claim another app's identity.
- **Multi-window state restoration.** Window geometry and session state restore across restarts and hot swaps ([[updates_and_hot_swap]]) as versioned data without reviving stale authority.
- **App identity display.** The compositor renders publisher and identity facts it holds directly, so labels stay trustworthy even for hostile apps.
- **Zero value.** A zero surface is an inert null object ([[omega_substrate]] ZII). Draws, frames, and input sent to it succeed as no-ops, so a child handed a zeroed compositor capability composites against nothing instead of crashing, and an uninitialized surface never faults the pipeline.

## Key Questions

- What minimal hardware or firmware assist (if any) is needed for an unspoofable trusted-path indicator on the first target devices?
- How are clipboard payload formats negotiated on paste, and what does OS-chrome clipboard history expose and to whom?
- How does session and window restoration keep geometry across restarts without reviving authority a restarted app should re-acquire?
- How is a child's compositor capability bound at spawn, and how does a trusted-path interaction escalate to the root and address the right principal at any nesting depth?
- What is the minimum a foreign-OS guest needs synthesized (devices, framebuffer) compared with a native guest intercepted at service interfaces?
- Because OS chrome goes dormant rather than being replaced, what must the OS keep active against a hostile custom chrome holding the shell grant beyond the long-press escape and the system-prompt layer?
- Should read-semantics be viewport-scoped by default (matching capture), with full-model access as a stronger grant, and where does offscreen content stop being "the screen" and start being "the app's data"?

## Omega Leverage

- Input, clipboard, and notification access are capabilities plus domains over surface and principal handles, audited through the same authority-flow report as everything else ([capabilities chapter](https://github.com/CathedralOS/Omega/blob/main/wiki/language_guide/chapter_19_capabilities_effects_boundaries.md)).
- The compositor is a boundary provider: the audited edge between proved Omega code and raw display and input hardware.
- Window and session lifecycles map directly to state machines ([machines](https://github.com/CathedralOS/Omega/blob/main/wiki/language_guide/chapter_3_machines.md), [states](https://github.com/CathedralOS/Omega/blob/main/wiki/language_guide/chapter_4_states_transitions.md)): created → mapped → focused → occluded → suspended → destroyed.
- Restored window state uses immutable historical schemas and checked conversions ([historical data](https://github.com/CathedralOS/Omega/blob/main/wiki/language_guide/chapter_14_traits.md#versioned-data)).
- The compositor is a trait ([traits](https://github.com/CathedralOS/Omega/blob/main/wiki/language_guide/chapter_14_traits.md)) any component can implement, so nesting is one interface with many implementations. A child resolves its compositor from its environment ([modules & imports](https://github.com/CathedralOS/Omega/blob/main/wiki/language_guide/chapter_15_modules_imports_visibility.md)), and sub-compositing binds that lookup to a parent endpoint.
- Surface layers (normal, chrome, overlay, system prompts) are capabilities plus domains. "Be the shell" is a separate grant from owning a normal window.
- Legibility annotations (text runs, semantic nodes) use numbered schemas and wire codecs ([wire protocols](https://github.com/CathedralOS/Omega/blob/main/wiki/language_guide/chapter_14_traits.md#wire-protocols)), keeping the wire schema stable instead of blessing one library and letting new node kinds evolve compatibly.
- Omega does not yet define an unspoofable trusted-path primitive; Cathedral enforces that across the compositor and firmware.

## Open Questions

- Can commodity GPUs guarantee a trusted path purely in software, or does the OS need a dedicated hardware overlay plane?
- Should the compositor be one component or a small federation (input router, surface manager, identity renderer) linked by capabilities?
- At what nesting depth does recursive composition hurt input latency or frame scheduling in practice when the scheduler's budget is the only bound?
- What is the normalized input event vocabulary, how does it extend to novel devices, and how much interpretation (gestures, composition) belongs in drivers versus shared higher stages?
- What latency does the staged input pipeline add, and when must a raw or exclusive short-circuit bypass cooked stages for pointers, pens, and games?

## Related
- [[human_permission_ux]] — the grant gestures the compositor must host on a trusted path.
- [[media_and_graphics]] — the display pipeline and GPU beneath window management.
- [[identity_and_principals]] — the app identity the compositor displays authentically.
- [[capability_model]] — input/clipboard/notifications as held capabilities.
- [[filesystem_as_database]] — realms and the synthetic-root move that recursive composition mirrors; the Desktop location the OS chrome holds.
- [[kernel_architecture]] — the hardware-isolation wall a foreign-OS guest needs at the bottom of the synthesis spectrum.
- [[scheduler_and_resources]] — budgets and the occlusion/power gating for background and nested surfaces.
- [[driver_model]] — input device drivers normalize raw HID into the typed event vocabulary.
- [[audio]] — the shared low-latency concern for the input and audio pipelines.
