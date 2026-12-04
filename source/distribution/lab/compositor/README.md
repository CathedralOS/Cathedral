# Retained compositor experiment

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
[pointer profile](POINTERS.md) adds mouse input and a scoped synthetic cursor.
The [persistent session](SESSION.md) adds sleeping apps, live compositor
restarts, narrowed keyboard focus, and a child process hosted inside an app. The
base test saves `build/boot-harness-rs/compositor-test/display.png` and verifies
every scanout pixel.

## Follow execution

Start at [process/main.omg](process/main.omg) (selected by the thin standalone
wrappers [native/main.omg](native/main.omg) and
[native-probes/main.omg](native-probes/main.omg)), then
[supervisor.omg](process/supervisor.omg). Startup launches a framebuffer-owning
display provider and two client instances. `drawing_checks` tests scopes and
snapshots; `client_recovery` and `provider_recovery` crash or replace
participants while peers keep running. [client.omg](process/client.omg) sends
valid and hostile requests; [scene.omg](process/scene.omg) defines the panels.
The [profile](../../../../tools/boot-harness-rs/profiles/compositor.json) wires
devices and connections.

[transport.omg](process/transport.omg) sends commands over retained shared
connections. Each owner-control link has its own mailbox and notifications;
app-to-compositor links allow four in-flight calls. Snapshot pages still use
verified sealed offers (`MEMORY_SEAL` / `MEMORY_MAP`). Kernel channels open
connections and move rights; commands and replies travel via shared memory and
notifications.

The [display service](../../../platform/services/display/process/main.omg) picks
[compositor execution](../../../platform/services/display/process/compositor.omg)
from its boot mode, backed by the pure-Omega
[display wire contracts](../../../platform/contracts/display/composition.omg).

## Bounds and lifetime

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

## Evidence

QEMU checks framebuffer pixels after clipping, movement, overlap, and exposure,
rejects stale and foreign handles, and repeatedly frees and reallocates a
client's snapshot page beside its two mailbox writers. It faults (contained
stack-guard page fault), spins, and fills one client's four-call window without
reading replies, replaces that client, then replaces the compositor while both
clients survive and reconnect. The host reconstructs the final image and checks
every pixel.

The [rendering proposal](../../../../wiki/proposals/0000_rendering_and_composition.md)
defines candidate production behavior. This lab provides narrow evidence without
settling text, admission, residency, or trusted-chrome policy.
