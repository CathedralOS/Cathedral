# Display Composition Service

Pure-Omega port of the complete pure composition engine in
`source-rs/platform/services/display/composition/`:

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
- `native/`: standalone x86-64 ELF export (`main.omg`, `build.omg`, `link.json`) linked via `tools/omega-user/build.py`.
