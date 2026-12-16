# Input and display

[Platform guide](index.md) · [Specification](../../spec/README.md)

## Input Contracts

[Source](../../../source/platform/contracts/input/)


Defines the physical-key wire `Event` codec (`input.omg`) and bounded 3-word
virtual-channel `Description` hints (`description.omg`, with strict RFC 3629
UTF-8, control-character, and canonical NUL-padding validation). Imports only
sibling platform contract metadata helpers.

## Text entry for a focused control

A Matrix supplies control events on local channels. Programs can keep
binding those events directly. Text editors use the
[layout](../../../source/platform/libraries/text-input/layout.omg) for
symbols and a [text context](../../../source/platform/libraries/text-input/main.omg)
per target for composition. The default Latin mapping and a variant that
swaps Y and Z cover the current physical alphabet. Changing the layout
clears pending input.

The stock composition shortcut is **F7** followed by two hexadecimal digits.
For example, **F7 7 8** commits **x**. A partial sequence reports preedit,
and a complete sequence produces one printable Latin-1 scalar. Apps decide
which characters their formats support. [Notes](../../../source/distribution/applications/notes/app/document/document.omg)
checks its alphabet before editing. [Folio](../../../source/distribution/applications/folio/app/editing.omg)
checks before changing a selection or adding undo history. [Files](../../../source/distribution/applications/files/app/input.omg)
keeps its filename rules. [Omega UI](../../../source/distribution/applications/omega-ui/process/keys.omg)
translates supported commits and editing controls to its widget API.

Each active channel has its own pending sequence and input group. On
`CANCEL_KEYS`, cancellation or retirement, discard the affected sequence.
Clear the entire context on a new view epoch or a change of text target.
The [regressions](../../../source/platform/libraries/text-input/composition_test.omg)
cover cancellation, interleaved streams, group changes, repeat and layout
selection.

## Input Service Decoders, Coordinators, and Standalone Process

[Source](../../../source/platform/services/input/)

Pure-Omega PS/2 keyboard, PS/2 mouse, VMware virtual absolute pointer decoders,
service coordinators, and standalone x86-64 process packages:

- `keyboard.omg`: translated Set-1 PS/2 scancode state machine (extended `0xe0` prefix, 5-byte `0xe1` Pause skip, held-key bitmask, press/repeat/release tracking, source-restart unmatched release mode).
- `mouse.omg`: 3-byte PS/2 mouse packet decoder with sync-bit alignment, overflow reset, 9-bit signed `dx`/`dy`, and button mask.
- `absolute.omg`: VMware virtual mouse packet validation and screen-coordinate scaling.
- `readiness.omg`: startup control readiness (`HEALTH` -> idle, memory/unknown -> `[0xff, 0]`) and legacy physical-key request classification + poll step.
- `pointer_source.omg`: compositor physical pointer/key source coordinator (`SourceBatch` motion batching, edge/exit flushing, F4/F5/F6/F7 session actions, `KEYBOARD_LOST` reset, and reconnect held-key seeding).
- `matrix_source.omg`: matrix physical input source coordinator (attenuation probes, VMware absolute sample routing + error fallback, clamped relative PS/2 motion, and 8-word `POINTER_SOURCE`/`KEY_SOURCE` packet emission).
- `process/` and `native/`: standalone input service executable.
- `probes/{bootstrap,display-wait}/`: fixture-only probe executables for bootstrap failure rollback (`BootstrapProbeProvider`) and display-stall input acknowledgement tracing (`DisplayWaitProbeProvider`).

## Display Contracts

[Source](../../../source/platform/contracts/display/)

Defines six-word display request codecs (`display.omg`), retained-scene
snapshot and image-geometry validation (`composition.omg`), packed 4-report
pointer `SourceBatch` and `Event` codecs (`pointer.omg`), focus/hosting
session constants (`interaction.omg`), and capture endpoint constants
(`capture.omg`). Imports no implementations.

## Display Composition Service

[Source](../../../source/platform/services/display/)

- `geometry.omg`: overflow-safe `Rect` operations and bounded disjoint `DamageList`.
- `labels.omg`: bounded 32-slot retained control labels rendered via `cathedral_bitmap_font`.
- `tiles.omg`: 64-slot retained matrix tiles (`Solid`, `Cursor`, `Image`) with exact damage and clipping.
- `scene.omg`: retained scene snapshot validator, clip-bounded pixel/hit queries, damage diffing, and span rasterizer.
- `hosting.omg`: 3-client fixed-stack-order parent/grant clip tree.
- `router.omg`: physical + revocable synthetic pointer authority, motion-coalescing queues, capture, occlusion, and cursor rendering.
- `focus.omg`: attenuated keyboard routing grants, delegation, subtree focus selection, held-key suppression, and cancellation barriers.
- `composition.omg`: top-level row scanout composition (`background -> labels -> tiles -> clients -> cursors`).
- `presentation.omg`: atomic staged matrix presentation batches (`MATRIX_BEGIN`/`MATRIX_COMMIT`/`MATRIX_ABORT`), duplicate-slot refusal, and sticky control-failure poisoning.
- `compositor.omg`: connection-authorized control, bootstrap, physical source, and 3-client request dispatcher (`INFO`, `BACKGROUND`, `ENABLE`, labels, presentation batches, matrix tiles/images/pointer, hosting, focus, pointer devices/batches/leases/capture, `PLACE`/`SUBMIT`/`STATUS`/`PIXEL`, and disconnect cleanup).
- `surface.omg`: direct framebuffer surface request handler (`INFO`, `CLEAR`, `RECT`, `TEXT`, `BLIT`), RGB/BGR pixel encoding and readback, atomic RGBX alpha validation before mutation, and scaled 5×7 bitmap-font text rendering over bounded pixel slices.
- `process/`: standalone userspace process wrapper (`main.omg` mode selector, `compositor.omg` retained compositor event loop + deferred `WAIT` delivery + sealed image custody, `direct.omg` direct framebuffer server, `transport.omg` multi-slot shared-v4 pipelined transport, `scanout.omg` 5-layer hardware scanout with sealed `MATRIX_IMAGE` tiles, and `framebuffer.omg` checked display gate adapter).
- `native/`: standalone x86-64 ELF export (`main.omg`, `build.omg`, `link.json`) packaged by the [process builder](../../tools/packaging/programs.md).

## Capture Contract

[Source](../../../source/platform/contracts/capture/)

The module defines the
opcodes and status codes for the explicitly granted capture endpoint.

This package describes wire boundaries only and imports no implementations.
