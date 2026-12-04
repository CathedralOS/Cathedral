# Retained compositor experiment

Two isolated clients send bounded scenes to a userspace compositor. Each client controls
its own content; the distribution supervisor handles placement and recovery. This is an
experimental protocol, not a stable Cathedral display contract.

From the repository root:

```text
python tools/boot-harness-rs/run.py --compositor-test
python tools/boot-harness-rs/run.py --compositor-test --release
python tools/boot-harness-rs/run.py --profile tools/boot-harness-rs/profiles/compositor.json --window
```

This profile leaves the ordinary status distribution untouched. Its supervisor runs
drawing and failure probes, then leaves two labeled panels on screen. The
[pointer profile](POINTERS.md) adds mouse input and a scoped synthetic cursor. The
[persistent session](SESSION.md) adds sleeping apps, live compositor restarts, narrowed
keyboard focus, and a child process hosted inside an app. The base test saves
`build/boot-harness-rs/compositor-test/display.png` and verifies every scanout pixel.

## Follow execution

Start at [main.rs](main.rs), then [supervisor entrance](supervisor/supervisor.rs).
Startup launches a framebuffer-owning display provider and two client instances.
[Drawing checks](supervisor/checks.rs) test scopes and snapshots;
[recovery](supervisor/recovery.rs) crashes participants while peers keep running.
[Client](client/client.rs) sends valid and hostile requests; [scene](scene.rs) defines
the panels. The [profile](../../../../tools/boot-harness-rs/profiles/compositor.json)
wires devices and connections.

[Transport](transport.rs) sends commands over retained shared connections. Each
owner-control link has its own mailbox and notifications; app-to-compositor links allow
four in-flight calls. Snapshot pages still use verified sealed offers. Kernel channels
open connections and move rights; commands and replies travel via shared memory and
notifications.

The [display entrance](../../../platform/services/display/main.rs) picks
[compositor execution](../../../platform/services/display/compositor/compositor.rs) from
its boot mode. Follow [request dispatch](../../../platform/services/display/compositor/requests.rs)
for permission checks, [scene policy](../../../platform/services/display/composition/scene/scene.rs)
for validation and drawing, and [surface](../../../platform/services/display/surface/surface.rs)
for bounded framebuffer writes. The
[wire contract](../../../platform/contracts/display/composition.rs) imports neither side.

## Bounds and lifetime

The compositor has three client slots (two used here). Each client allows up to 16 nodes,
one 16x16 RGB image, and a 256x256 scope. Nodes are rectangles, ASCII text (scales 1-4),
images, groups, or input regions. The compositor draws spans into a scratch row and
redraws changed bounds, matching the host tests' per-pixel clipping and stacking rules.
Groups may reference only earlier nodes to prevent cycles; local translations and
intersected clips resolve during drawing without per-group buffers. Later nodes and the
second client draw on top. Only the control connection sets placement, background, and
lab pixel readback.

One sealed page carries a full snapshot. `MEMORY_MAP(offer, service_link)` returns a
reader-local handle and verifies the producer offer against the receiving client link,
so a client cannot trick the compositor into mapping a neighbor's page by guessing its
handle. Zero-link acceptance stays available for older single-client labs.

Validation writes into fixed scratch storage before swapping the whole scene into the
client's state; invalid geometry or stale revisions keep the previous scene. The small
image copies into bounded service memory during acceptance, and the read mapping drops
before replying. This is a bounded-copy lab, not demand-loaded app-funded residency or
zero-copy presentation.

Revisions belong to a connection instance. On disconnect, the compositor drops that
client's scene and redraws exposed peers; replacements start at revision 1 on a new
connection. A queued request may finish before disconnect is processed, so this does not
define production revocation timing. The server rotates clients and control fairly, and
unread replies never block another client. Each accepted snapshot has bounded decode and
draw work, with no real-time or CPU-share guarantee.

Drawing writes directly to GOP. Scene acceptance is atomic, but scanout is not tear-free:
there is no vblank, GPU, alpha blending, protected prompt, or stable surface ABI. Local
groups test nesting, and the session profile tests bounded focus and child hosting
without defining the full Matrix or seat contracts.

## Evidence

Host tests check every pixel around nested clips and scope edges, reject malformed
scenes, and test stale revisions and disconnect resets. Kernel tests verify producer
authentication without consuming foreign offers.

QEMU checks framebuffer pixels after clipping, movement, overlap, and exposure, rejects
stale and foreign handles, and repeatedly frees and reallocates a client's snapshot page
beside its two mailbox writers. It crashes, spins, and fills one client's four-call
window without reading replies, replaces that client, then replaces the compositor while
both clients survive and reconnect. The host reconstructs the final image and checks
every pixel. This proves bounded resource reuse; the session stays live for inspection
and does not report a whole-session frame/heap baseline.

The [rendering proposal](../../../../wiki/proposals/0000_rendering_and_composition.md)
defines candidate production behavior. This lab provides narrow evidence without settling
text, admission, residency, or trusted-chrome policy.
