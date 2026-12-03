# Display Compositor Port Verification

End-to-end Omega verification harness for the pure-Omega display compositor
request dispatcher and atomic presentation staging in
`source/platform/services/display/{presentation.omg,compositor.omg}`.

Exercises:
- Control and bootstrap configuration (`INFO`, `BACKGROUND`, `ENABLE`, text labels,
  and bootstrap denial of non-config opcodes).
- Atomic presentation batches (`MATRIX_BEGIN`, idempotent restart, `BUSY` overlap,
  stale revision `DENIED`, duplicate-slot poisoning, sticky control error poisoning,
  `MATRIX_ABORT`, and atomic multi-tile + `MATRIX_IMAGE` `MATRIX_COMMIT`).
- Retained client placement, `SUBMIT`, `STATUS`, `PIXEL`, hosting (`HOST_GRANT`,
  `HOST_PLACE`, `HOST_REVOKE`), focus (`FOCUS_GRANT`, `FOCUS_DELEGATE`,
  `FOCUS_SELECT`, `FOCUS_REVOKE`, `KEY_SOURCE`, `FOCUS_STATE`), physical and
  synthetic pointer dispatch (`DEVICE`, `DEVICE_BATCH`, `LEASE`, `DRIVE`,
  `CAPTURE`, `NEXT`, `STATE`, `WAKE`, `STATS`), `SESSION_CONTROL` action handoff,
  and client/source disconnection cleanup.
- Direct framebuffer surface policy (`surface.omg`: `INFO`, `CLEAR`, `RECT`,
  `TEXT` scaled 5×7 glyph rasterization, atomic RGBX `BLIT` alpha rejection,
  and BGR/RGB pixel encoding and readback).
