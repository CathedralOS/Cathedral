# Compositor labs

[Distribution guide](../index.md) · [Specification](../../../spec/README.md)

For runnable commands use the [Omega test selector](../../../../tools/boot-harness-rs/README.md#choosing-a-test).
The Python commands and Rust comparisons below record earlier runs and are retired.

## Retained compositor experiment

[Source](../../../../source/distribution/lab/compositor/)

Two isolated pure-Omega clients send bounded scenes to the pure-Omega display
compositor service. Each client controls its own content; the distribution
supervisor handles placement and recovery. This is an experimental protocol, not
a stable Cathedral display contract.

From the repository root:

```text
python tools/boot-harness-rs/run.py --compositor-test
python tools/boot-harness-rs/run.py --compositor-test --release
python tools/boot-harness-rs/run.py --profile tools/boot-harness-rs/profiles/compositor.json --window
```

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

From the repository root:

```text
python tools/boot-harness-rs/run.py --profile tools/boot-harness-rs/profiles/session.json --release --window
python tools/boot-harness-rs/run.py --session-test --timeout 60
python tools/boot-harness-rs/run.py --session-test --release --timeout 60
python tools/boot-harness-rs/run.py --session-test --release --startup-probes --timeout 60
```

Normal startup goes straight to APP ONE and HOST containing a clipped CHILD.
The on-screen instructions identify the controls; `KEYS` names the current focus
recipient, and the status line reports recovery. The white cursor follows the
mouse; the gold cursor belongs to the host. Clicking an input region gives its
app keyboard focus. Right-dragging inside HOST drives the gold cursor.

Destructive startup checks require `--startup-probes` (which selects
`distribution/lab/compositor/native-probes/main.omg`). Add `--pressure` to run
the [resource-pressure experiment](#resource-pressure-beside-a-live-session) alongside this session.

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
| Hold left and right in APP ONE, with `--startup-probes` | Opt-in contained app fault; supervision replaces it |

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

From the repository root:

```text
python tools/boot-harness-rs/run.py --pointer-test
python tools/boot-harness-rs/run.py --pointer-test --release
python tools/boot-harness-rs/run.py --profile tools/boot-harness-rs/profiles/pointer.json --window
```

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

[Source](../../../../source/distribution/lab/compositor/)

The linked Rust or Python fixtures below are historical. See the
[current harness](../../../../tools/boot-harness-rs/README.md) for runnable checks.

This opt-in workload exercises kernel resource limits and service progress while
the [session](#persistent-input-and-hosting-experiment) remains interactive. It adds a seventh user process,
not another scene slot or a privileged input source.

```text
python tools/boot-harness-rs/run.py --session-test --release --pressure --timeout 60
python tools/boot-harness-rs/run.py --profile tools/boot-harness-rs/profiles/session.json --release --pressure --window
```

The display says `PRESSURE ACTIVE`. The normal controls remain available. The
automated run checks the same complete scanouts, sustained dragging, keyboard
focus and compositor/host/input recovery as the ordinary session test. Results
are under `build/boot-harness-rs/pressure-session-test/`.

### Workload and custody

[The harness](https://github.com/CathedralOS/Cathedral/blob/15509b98c3120c22066e465683212dacf09a57c0/tools/boot-harness-rs/run.py) augments the session
profile with one bounded launch grant and one compositor link. The peer receives
514 private pages, two reader pages, two notification allowances, a clock and
separate shared control/data connections. Two private pages fund the mailbox
writers; the other 512 (`MAX_PAGES`) fund the full-size work object. It receives
no device, scene, focus, placement or child-lifecycle authority.

Start at [process/main.omg](../../../../source/distribution/lab/compositor/process/main.omg), role four, then
[pressure.omg](../../../../source/distribution/lab/compositor/process/pressure.omg):

1. Allocate 22 one-page objects beside the two mailbox writers; require another
   object to fail at the 24-object ceiling despite spare page budget. Release
   them.
2. Repeatedly allocate a full 512-page (2-MiB) object, verify zeroing, fill it
   with `0xa5`, require an extra page to fail with `NO_MEMORY`, then release and
   repeat.
3. Flood unauthorized compositor requests without consuming any replies. Count
   successful publications and `WOULD_BLOCK`/`BUSY`; other clients must still
   receive service.
4. On supervisor command, retain the allocated buffer and either spin without
   syscalls/yields or trigger a contained stack-guard page fault.

[Desktop supervision](../../../../source/distribution/lab/compositor/process/desktop.omg) continues ordinary health checks and
input policy. Its [pressure controller](../../../../source/distribution/lab/compositor/process/pressure_sup.omg) checks
progress counters, keeps the spinner alive through another supervision cycle,
then cancels and collects it. Alternate rounds fault instead. Each round admits
a fresh instance that must acquire its full grant again. Kernel teardown owns
reclamation.
