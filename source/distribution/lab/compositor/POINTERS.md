# Logical pointer experiment

The pointer profile adds the pure-Omega mouse provider and two root-rendered
cursors to the [retained compositor lab](README.md). The kernel transports
tagged controller bytes. The platform owns decoding, pointer state, targeting
and capture. The distribution chooses placement, grants the synthetic pointer
and restarts failed apps. This supplies experimental evidence without accepting
a seat contract. The newer [session profile](SESSION.md) builds on this with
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

## Follow the path

The [profile](../../../../tools/boot-harness-rs/profiles/pointer.json) gives the
input process exclusive controller access and its own connection to display.
Apps have separate connections and no device grant.

1. Kernel controller transport preserves the auxiliary-port tag over the PS/2
   controller.
2. Pure-Omega input [startup](../../../platform/services/input/process/main.omg)
   selects [mouse mode](../../../platform/services/input/process/pointer.omg).
3. Pure-Omega display
   [compositor](../../../platform/services/display/process/compositor.omg)
   authenticates source and app roles from accepted connections using the
   [pointer contract](../../../platform/contracts/display/pointer.omg).
4. Distribution supervision in [pointer_sup.omg](process/pointer_sup.omg) grants
   and recovers the lab; [interactive.omg](process/interactive.omg) consumes
   local events and updates retained content.

## Evidence and remaining scope

QEMU injects real emulated mouse reports and checks local delivery, cross-app
dragging, Escape, stale/wrong-owner lease denial, source replacement, app fault
and flood recovery. The root cursor progresses during the flood. The host
independently reconstructs all 786,432 final pixels, including cursor overlays,
retained app content and exposed backgrounds.

The [pointer proposal](../../../../wiki/proposals/0001_input_and_pointer_leases.md)
and [owner question](../../../../OWNER_QUESTIONS.md#recursive-cursor-presentation-and-attribution)
retain the remaining production choices.
