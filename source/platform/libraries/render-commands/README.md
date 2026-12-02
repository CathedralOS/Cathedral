# MARKII Platform Render Commands & Thin Layout (`source/platform/libraries/render-commands`)

100% Pure Omega, ZII (Zero Is Initialization), zero-heap implementation of [Proposal 0003](../../../../wiki/proposals/0003_markii_platform_ui_and_compositor.md).

## Modules

- `commands.omg` — Flat 32-byte `CommandHeader`, 32-byte `RenderCommand` (`OP_FILL_RECT`, `OP_FILL_ROUNDED_RECT`, `OP_STROKE_RECT`, `OP_GLYPH_RUN`, `OP_IMAGE_BLIT`, `OP_PUSH_CLIP`, `OP_POP_CLIP`, `OP_CHILD_SURFACE`), 8-byte `GlyphInstance`, bounded `CommandBuffer`, and persistent 3-slot `SlotRing` (`Writable -> SealedRead -> Released`).
- `damage.omg` — Bounded 16-rect disjoint `DamageList` (coalesces overlapping rects; bounding-union fallback on overflow).
- `font_lut.omg` — Platform-owned packed 5×7 ASCII bitmap LUT (`u64` per glyph, zero runtime hex parsing, zero per-app font atlases).
- `image_table.omg` — Bounded 4-slot 64×64 sealed bitmap table (`ImageTable` / `ImageSlot`) for `OP_IMAGE_BLIT` raw bitmap blits into 64×64 L1D tiles.
- `atlas.omg` — Compositor-owned binary direct-indexed 8 KiB `GrayscaleAtlas` (`0..=255` linear coverage, O(1) ASCII slot lookup, zero base-90 decoding or `/ 15` divisions).
- `executor.omg` — L1D-resident 64×64 (`16 KiB`) tile-based command stream executor with zero-IDIV SWAR `blend_rgb`, 16× cache-line opaque span fills, pure-interior rounded-rect tile fast path, coarse glyph-run culling, `blit_image_into_tile`, `blit_atlas_glyph_into_tile`, and 16-level `ClipStack`.
- `layout.omg` — Optional, **widget-free** thin immediate-mode layout & command emitter (`LayoutCursor`, `take_column`, `take_row`, `split_left`/`split_right`, local `hit_test`, `emit_box`, `emit_rounded_box`, `emit_stroke`, `emit_ascii_label`).
- `verify-bench/` (`verify_and_bench.omg` + `build.omg`) — Native verification suite & 4K (3840×2160) PerfAware benchmark with Omega's full verified optimizer pipeline enabled (depends on `cathedral_render_commands`).
- `window-demo/` (`window_demo.omg` + `build.omg`) — Live 100% Pure-Omega native Win32 window demo (blits 36 animated frames of a 320×192 MARKII tiled scene at 2× into a 640×384 Win32 window, zero warnings, `exit 0`).

## Measured 4K (3840×2160) Performance (`windows_x86_64`, single scalar core, 5 reps)

Workload: 24 rounded bordered cards + 96 positioned glyphs across **10× 18%-dirty 4K drag frames + 1× full 4K frame (23.3M pixels total)**, DCE-verified (`2762843647026314824` / `3054307775946224792`):

| Move | Min / Avg / Max (ms) | Implied 18%-Dirty 4K Drag Frame | % of 4.167 ms (240 Hz) |
|---|---:|---:|---:|
| Baseline (8× span fill) | 65.44 / 68.10 / 77.27 | ~4.22 ms | 101.3% |
| Move 1 (16× cache-line span fill) | 64.62 / 66.79 / 71.01 | ~4.17 ms | 100.0% |
| Move 2 (unconditional AABB in dispatch — **reverted**) | 68.73 / 73.84 / 84.75 | ~4.43 ms | 106.4% |
| Move 3 (fast glyph-run coarse Y/X cull) | 52.71 / 54.23 / 58.04 | ~3.40 ms | 81.6% |
| **Move 4 (pure-interior rounded-rect tile fast path — RETAINED)** | **45.20** / 50.01 / 55.74 | **~2.92 ms (~343 FPS)** | **70.0%** |
