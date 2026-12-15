# Compositor labs

[Distribution guide](../index.md) · [Specification](../../../spec/README.md)

For runnable commands use the [Omega test selector](../../../../tools/boot-harness-rs/README.md#choosing-a-test).

## Retained compositor experiment

[Source](../../../../source/distribution/lab/compositor/)

Two isolated pure-Omega clients send bounded scenes to the pure-Omega display
compositor service. Each client controls its own content; the distribution
supervisor handles placement and recovery. This is an experimental protocol, not
a stable Cathedral display contract.

Select `compositor-test` in the [boot harness](../../../../tools/boot-harness-rs/README.md).

This profile leaves the ordinary status distribution untouched. Its supervisor
runs drawing and failure probes, then leaves two labeled panels on screen. The
[pointer profile](#logical-pointer-experiment) adds mouse input and a scoped synthetic cursor.
The [persistent session](#persistent-input-and-hosting-experiment) adds sleeping apps, live compositor
restarts, narrowed keyboard focus, and a child process hosted inside an app. The
base test saves `build/boot-harness-rs/compositor-test/display.png` and verifies
every scanout pixel.

### Follow execution

Start at [process/main.omg](../../../../source/distribution/lab/compositor/process/main.omg) (selected by the thin standalone
wrappers [native/main.omg](../../../../source/distribution/lab/compositor/native/main.omg) and
[native-probes/main.omg](../../../../source/distribution/lab/compositor/native-probes/main.omg)), then
[supervisor.omg](../../../../source/distribution/lab/compositor/process/supervisor.omg). Startup launches a framebuffer-owning
display provider and two client instances. `drawing_checks` tests scopes and
snapshots; `client_recovery` and `provider_recovery` crash or replace
participants while peers keep running. [client.omg](../../../../source/distribution/lab/compositor/process/client.omg) sends
valid and hostile requests; [scene.omg](../../../../source/distribution/lab/compositor/process/scene.omg) defines the panels.
The [profile](../../../../tools/boot-harness-rs/profiles/compositor.json) wires
devices and connections.

[transport.omg](../../../../source/distribution/lab/compositor/process/transport.omg) sends commands over retained shared
connections. Each owner-control link has its own mailbox and notifications;
app-to-compositor links allow four in-flight calls. Snapshot pages still use
verified sealed offers (`MEMORY_SEAL` / `MEMORY_MAP`). Kernel channels open
connections and move rights; commands and replies travel via shared memory and
notifications.

The [display service](../../../../source/platform/services/display/process/main.omg) picks
[compositor execution](../../../../source/platform/services/display/process/compositor.omg)
from its boot mode, backed by the pure-Omega
[display wire contracts](../../../../source/platform/contracts/display/composition.omg).

### Bounds and lifetime

The compositor has three client slots (two used here). Each client allows up to
16 nodes, one 16x16 RGB image, and a 256x256 scope. Nodes are rectangles, ASCII
text (scales 1-4), images, groups, or input regions. Groups may reference only
earlier nodes to prevent cycles; local translations and intersected clips
resolve during drawing without per-group buffers. Later nodes and the second
client draw on top. Only the control connection sets placement, background, and
lab pixel readback.

One sealed page carries a full snapshot. `MEMORY_MAP(offer, service_link)`
returns a reader-local handle and verifies the producer offer against the
receiving client link, so a client cannot trick the compositor into mapping a
neighbor's page by guessing its handle.

Revisions belong to a connection instance. On disconnect, the compositor drops
that client's scene and redraws exposed peers; replacements start at revision 1
on a new connection. Drawing writes directly to GOP; scene acceptance is atomic,
but scanout is not tear-free.

### Evidence

QEMU checks framebuffer pixels after clipping, movement, overlap, and exposure,
rejects stale and foreign handles, and repeatedly frees and reallocates a
client's snapshot page beside its two mailbox writers. It faults (contained
stack-guard page fault), spins, and fills one client's four-call window without
reading replies, replaces that client, then replaces the compositor while both
clients survive and reconnect. The host reconstructs the final image and checks
every pixel.

The [rendering proposal](../../../proposals/0000_rendering_and_composition.md)
defines candidate production behavior. This lab provides narrow evidence without
settling text, admission, residency, or trusted-chrome policy.

## Persistent input and hosting experiment

[Source](../../../../source/distribution/lab/compositor/)

Three isolated pure-Omega apps retain their own desired state. The pure-Omega
display compositor draws their scenes, routes input and enforces delegated focus
and placement authority. The distribution supervises the session. This extends
the [drawing](#retained-compositor-experiment) and [pointer](#logical-pointer-experiment) labs; it is not a stable
desktop or Matrix contract.

Select `session-test` in the [boot harness](../../../../tools/boot-harness-rs/README.md).

Normal startup goes straight to APP ONE and HOST containing a clipped CHILD.
The on-screen instructions identify the controls; `KEYS` names the current focus
recipient, and the status line reports recovery. The white cursor follows the
mouse; the gold cursor belongs to the host. Clicking an input region gives its
app keyboard focus. Right-dragging inside HOST drives the gold cursor.

The [probe build](../../../../source/distribution/lab/compositor/native-probes/main.omg) enables startup checks.

| Interaction | Result |
| --- | --- |
| Click ADD / CLEAR | Increment / reset that app's counter |
| Left / Right, then Enter | Select and activate a button in APP ONE or HOST |
| Enter in CHILD | Activate its selected button (initially ADD); the host delegated Enter only, so arrows do nothing |
| Drag below the counter | Move a dark square; capture keeps delivery with its owner outside the panel |
| Click a title or decorative background | No app input target or keyboard focus |
| F4 | Replace the compositor; all three app processes and their counters/drag content survive |
| F5 | Exit and replace the input source; cancel input and focus |
| F6 | Replace HOST; CHILD survives, hides while its host is absent, then is placed and authorized again |
| F7 | Ask HOST to click its own ADD through its synthetic pointer; keyboard focus stays unchanged |
| Escape | Cancel physical capture and keyboard focus |
| Hold left and right in APP ONE, with the probe build | Opt-in contained app fault; supervision replaces it |

### Follow execution

The [profile](../../../../tools/boot-harness-rs/profiles/session.json) supplies
separate app, display and input connections. Start at
[process/main.omg](../../../../source/distribution/lab/compositor/process/main.omg), then
[supervisor.omg](../../../../source/distribution/lab/compositor/process/supervisor.omg), which selects
[desktop.omg](../../../../source/distribution/lab/compositor/process/desktop.omg). That coordinator admits participants,
establishes grants, optionally runs [probes.omg](../../../../source/distribution/lab/compositor/process/probes.omg) (boundary,
wait-set, idle, and 8-repaint probes), then supervises health and recovery.
[session_client.omg](../../../../source/distribution/lab/compositor/process/session_client.omg) waits, handles control and
input, and publishes desired state.

Across IPC, the pure-Omega
[compositor](../../../../source/platform/services/display/process/compositor.omg)
dispatches requests, delivers pending waits and observes disconnects using the
[interaction contract](../../../../source/platform/contracts/display/interaction.omg). The
pure-Omega [input source](../../../../source/platform/services/input/process/pointer.omg)
owns PS/2 decoding and normalized source updates.

### Evidence and limits

The [QEMU test](../../../../tools/boot-harness-rs/qemu-runner/qmp_pointer_session.omg) injects real
emulated input, exercises counters and capture, replaces the compositor during a
drag, replaces HOST without killing CHILD, and replaces the input source while
Enter is held. It checks preserved app identities/state, child-only key rights,
synthetic focus isolation and every scanout pixel at several stages, plus 120
relative motion reports at roughly 100 Hz while dragging. The final image is
`build/boot-harness-rs/session-test/display.png`.

This profile has three app slots, two pointers and eight-event queues. It does
not implement text input/IME, USB, multiple seats, trusted prompts, arbitrary
service discovery or a production ABI.

## Logical pointer experiment

[Source](../../../../source/distribution/lab/compositor/)

The pointer profile adds the pure-Omega mouse provider and two root-rendered
cursors to the [retained compositor lab](#retained-compositor-experiment). The kernel transports
tagged controller bytes. The platform owns decoding, pointer state, targeting
and capture. The distribution chooses placement, grants the synthetic pointer
and restarts failed apps. This supplies experimental evidence without accepting
a seat contract. The newer [session profile](#persistent-input-and-hosting-experiment) builds on this with
attenuated keyboard focus, explicit input regions, a hosted child and live
compositor recovery.

Select `pointer-test` in the [boot harness](../../../../tools/boot-harness-rs/README.md).

Wait for the two overlapping panels after the startup probes. White cursor `1`
follows QEMU's mouse; gold cursor `2` belongs to app two. Both are drawn by the
compositor. Dragging paints a small dark square at the last delivered location.

| Interaction | Result |
| --- | --- |
| Left drag in either app | That app requests capture; moving over its neighbor keeps delivery with the drag owner |
| Right drag in app two | App two drives cursor `2`, offset by 40 pixels and clamped to its own scope |
| Escape | Input provider cancels the physical drag; release held buttons before starting another |
| Left and right held in app one | Deliberate contained app fault during capture; the supervisor replaces it |
| Middle press in app one | Deliberate IPC flood; a health deadline causes replacement |
| F5 | Deliberate mouse-provider exit and replacement; active physical capture is cancelled |

### Follow the path

The [profile](../../../../tools/boot-harness-rs/profiles/pointer.json) gives the
input process exclusive controller access and its own connection to display.
Apps have separate connections and no device grant.

1. Kernel controller transport preserves the auxiliary-port tag over the PS/2
   controller.
2. Pure-Omega input [startup](../../../../source/platform/services/input/process/main.omg)
   selects [mouse mode](../../../../source/platform/services/input/process/pointer.omg).
3. Pure-Omega display
   [compositor](../../../../source/platform/services/display/process/compositor.omg)
   authenticates source and app roles from accepted connections using the
   [pointer contract](../../../../source/platform/contracts/display/pointer.omg).
4. Distribution supervision in [pointer_sup.omg](../../../../source/distribution/lab/compositor/process/pointer_sup.omg) grants
   and recovers the lab; [interactive.omg](../../../../source/distribution/lab/compositor/process/interactive.omg) consumes
   local events and updates retained content.

### Evidence and remaining scope

QEMU injects real emulated mouse reports and checks local delivery, cross-app
dragging, Escape, stale/wrong-owner lease denial, source replacement, app fault
and flood recovery. The root cursor progresses during the flood. The host
independently reconstructs all 786,432 final pixels, including cursor overlays,
retained app content and exposed backgrounds.

The [pointer proposal](../../../proposals/0001_input_and_pointer_leases.md)
and [cursor contract](../../../spec/human_surface/rendering.md#cursor-presentations)
describe the design history and accepted behavior respectively.

## Resource pressure beside a live session

The [pressure peer](../../../../source/distribution/lab/compositor/process/pressure.omg) consumes resources while the session stays interactive.
See the [original pressure experiment](../../../history/distribution/labs/compositor.md) for its setup and results.
