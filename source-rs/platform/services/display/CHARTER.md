# Experimental display provider

This standalone userspace service handles bounded software drawing into a single
boot-granted linear GOP framebuffer. In direct mode, it answers dimension, clear,
rectangle, and printable ASCII text requests over shared-memory IPC. Text uses the
platform bitmap font. The service checks every packet and its full geometry before
writing to the device and never accepts raw physical addresses.

The data channel also handles `BLIT`: a sealed region token plus a destination rectangle.
The provider accepts a bounded read-only mapping, validates the pixel payload and
geometry, copies little-endian `0x00RRGGBB` pixels to scanout, and releases the mapping
before replying (whether it succeeded or failed). The kernel binds the token to this
peer, so a token alone gives no other task access. Control messages cannot invoke BLIT.
This is a CPU blit into GOP, not GPU rendering or zero-copy scanout. Producers choose
content and keep their owner reference until the call finishes. Callers must recover from
lost replies instead of reusing an in-flight region.

A private control connection serves the supervisor; a boot-approved client link serves
the application. The provider multiplexes both with bounded waits and accepts a new data
connection when the app restarts. Client exit leaves the provider and its control
connection running. Linked service setups and the single-peer smoke fixture require
explicit clock grants, funded mailbox writer/reader pages, and notifications. The
fixture's supervisor, drawing client, and independent observer also use shared
coordination streams; see its [proof guide](../../../distribution/lab/display/README.md).

Distribution clients choose colors, layout, and restart policy. Whole-screen drawing in
direct mode is a lab capability, not a trusted prompt path, capture API, or stable
display contract. `lab` adds boot-controlled smoke faults and mapping probes;
`recovery-lab` adds boot-selected startup failures and private control-channel fault
injection. Ordinary builds exclude both, and regular client messages cannot trigger them.

## Entrances and ownership

[main.rs](main.rs) chooses the protocol: [direct entrance](direct/direct.rs) serves
immediate [drawing requests](../../contracts/display/display.rs), and
[compositor entrance](compositor/compositor.rs) serves the retained
[composition protocol](../../contracts/display/composition.rs). Both write to the
boot-granted framebuffer through [surface entrance](surface/surface.rs). Direct-mode
smoke probes and recovery hooks live in `direct/`.

The compositor loop handles requests, disconnects, and deferred delivery. Its
[composition state](composition/composition.rs) sets draw order: background, labels, app
scenes, then cursors. See [scene entrance](composition/scene/scene.rs) for snapshots,
hosting, clips, and rasterization, and [input entrance](composition/input/input.rs) for
pointer lifetime, routing, cursor damage, and keyboard focus. Those modules are
host-testable without device access or IPC. Handlers in `compositor/` bind that state to
verified connections.

Distribution clients supply content and request presentation; the provider enforces
permissions, placement, and clipping. Retained mode is still an experimental protocol,
not the final compositor design.

## Root matrix connection

Normal boot provides separate presentation-owner and bootstrap connections. The bootstrap
stream sets dimensions, labels, and the restart screen without scene-publication or
input-injection rights. The
[root adapter](../../../distribution/matrix/service/parent/display.rs) opens one
[shared service connection](../../libraries/user-runtime/connection/README.md); steady-state
commands use shared frames and notifications, and images use correlated immutable grants.
The installed connection determines control rights, never a caller-supplied field. The
display provider owns pixel checks, clipping, retained-image lifetime, and presentation
commits. If the owner disconnects, the provider retires the connection and exits cleanly.

Presentation and selection updates yield through the matrix event loop. Each shared
stream uses an explicit private page, reader page, and notification allowance; root
profiles reserve matching client capacity. Direct-mode smoke and nested matrix hops also
use shared transport. Positional compositor, pointer, and session fixtures use shared
control and pipelined client slots, while keeping sealed scene offers as separate
verified attachments. This does not mean faster software rasterization or GPU support.
