# 0003: MARKII Platform Compositor Protocol & PerfAware UI Stack

| Field | Value |
| --- | --- |
| Status | Proposed (PerfAware baseline audit & architecture plan) |
| Affected specification owners | [Rendering](../spec/human_surface/rendering.md), [Rendering resources](../spec/human_surface/rendering_resources.md), [Compositor and seat](../spec/human_surface/compositor_and_seat.md) |
| Related proposals | [0000: Rendering, composition and resource custody](0000_rendering_and_composition.md), [0001: Input sources and scoped pointer leases](0001_input_and_pointer_leases.md) |
| Hardware ceiling target | 3840 × 2160 (4K) @ 240 Hz = **4.167 ms/frame** total CPU budget (scales to GPU without changing the app contract) |

## Requirement

Define a minimal, hardware-aware rendering boundary in `platform/` so any app or UI library can hit 240 Hz without per-parent pixel copies, per-frame page-table churn, per-app font atlas copies, or a mandatory heavyweight widget toolkit.

## Architectural Boundary (Two-Tier Split)

1. **`platform/` (the 4 essentials, zero widget opinions):**
   - **Paint-like render commands:** flat SoA command stream in a persistent double/triple-buffered shared-memory slot ring (`FillRect`, `FillRoundedRect`, `StrokeRect`, `GlyphRun`, `ImageBlit`, `PushClip`/`PopClip`, `ChildSurface`).
   - **Font rendering:** compositor-owned shared glyph atlas + `GlyphRun` command (no per-app font atlases, no per-pixel ASCII/hex decoding).
   - **Input primitives:** raw pointer, keyboard, scroll, focus, and pointer-capture routing (hit-testing stays local to the caller with no display-frame barrier).
   - **Raw bitmap manipulation:** sealed shared-memory pixel buffers (`ImageBlit` with sub-rect damage) for custom software renderers (waveforms, hex views, custom canvases).
   - **GPU path:** flat typed command buffers, a compositor-owned glyph atlas, and explicit `Writable -> Sealed(Read) -> Released(Fence)` bitmap slots map cleanly to a multi-core CPU tile renderer today and Vulkan / VirtIO-GPU / KMS later without changing the app ABI.
2. **Optional thin library (`omega-ui` MARKII, widget-free):**
   - Basic immediate-mode layout (rows, columns, splits, scroll, hit-rect helpers) plus geometry and rounded-corner helpers.
   - No fixed widget hierarchy: apps needing custom buttons or controls build them directly on layout + input primitives + paint commands.

## Measured Baseline & Binding Limits (`e3ef0ce4`, 2026-11-30)

### Platform Compositor (`source-rs/platform/` & `source/platform/`)
- **Font hex-decode per pixel (`bitmap-font/lib.rs:9-21`, `scene/raster.rs:75-84`):** `glyph(ch)` parses two ASCII hex nibbles per row on every call, and `Scene::paint_row` calls it inside the per-pixel horizontal loop alongside `/ scale`, `/ 6`, and `% 6`.
- **Uncached GOP MMIO readbacks (`surface/surface.rs:96-100, 113-127`):** `Surface::fill` issues two `read_volatile()` calls per fill; `Surface::text` calls `fill` per set bit (~250–300 MMIO readbacks per 16-char string).
- **Per-pixel divisions & bounds checks (`surface/buffer.rs:38-45`, `scene/tiles.rs:74-94`):** `Surface::blit` runs `index % width` and `index / width` per pixel; `Tiles::paint_images` indexes `images[index].get(at..at+4)` per pixel instead of slicing once; `Compositor::redraw` uses a 256-pixel stack chunk (4× full scene/tile passes per 1024-wide scanline).
- **Page-table churn & single-AABB damage (`compositor/matrix.rs:94`, `requests.rs:62-80`, `scene/geometry.rs:29-44`):** fresh `map`/`unmap` every frame (22 leaf PTE edits measured in `rendering/README.md:91-102`) and single-`Rect::union` damage that turns opposite-corner edits into full-screen repaints.

### `omega-ui` (`source/distribution/libraries/omega-ui/`)
- **Zero compiler optimization passes enabled:** `src/build.omg`, `platform/native/build.omg`, `platform/windows/build.omg`, and `examples/gallery/build.omg` enable none of Omega's opt-in Psi/TargetOps/Inlining/Layout passes (explaining the 18,436 forwarding branches and 122,560 identity moves logged in `docs/performance.md:280`).
- **Integer divider saturation (`src/types.omg:151-170`, `src/raster.omg`):** `types::color_mix` runs 9 saturating divisions/modulos per translucent pixel; `general_box_band` runs 7+ signed divisions per box per scanline at any resolution other than 1024×672; `draw_checkmark` recomputes 11 loop-invariant divisions inside the pixel loop.
- **Pure waste:** dead `color_mix` calls in `widgets::toggle`, `widgets::checkbox`, and `widgets::icon_button`; cubic easing divisions on settled channels in `motion::advance`; O(I²) unused `previous_rect` scans in `context::interact`; per-row base-90 ASCII atlas decoding in `platform/native/font.omg`.
- **Benchmark hygiene (`examples/gallery/main.omg`):** single-run QPC timings mixed with multi-MB BMP disk writes, no repetition tester, and cache counters never reset between scenarios.

## Phased Plan & Acceptance Criteria

1. **Phase 1 — `platform/` Zero-Waste Compositor & Font Quick Wins:** compile-time `[u8; 7]` LUT in `bitmap-font`, hoisted glyph-cell loop in `scene/raster.rs`, division-free `Surface::blit` + single-check `Surface::text`, span-sliced `Tiles::paint_images`, larger scanline buffer in `Compositor::redraw`, and bounded **16-rect disjoint `DamageList`** in `scene/geometry.rs`.
2. **Phase 2 — MARKII `platform` Render-Command Contract:** define flat SoA `RenderCommand` ops (`FillRect`, `FillRoundedRect`, `StrokeRect`, `GlyphRun`, `ImageBlit`, `PushClip`/`PopClip`, `ChildSurface`) + persistent double/triple-buffered slot ring in `source/platform/contracts/` and `source-rs/platform/contracts/`.
3. **Phase 3 — `omega-ui` Compiler Passes & Pure-Waste Removal:** turn on verified Omega optimization passes, cut dead `color_mix`/motion/interact work, replace `color_mix` divisions with shifts + fixed-point math, and split repetition-tested timings from BMP oracle dumps.
4. **Phase 4 — Thin Layout Emitter & Hardware-Ceiling Closure:** shrink `omega-ui` MARKII to a widget-free, L1D-resident layout + MARKII command emitter; add AVX2 span/alpha kernels, 64×64 multi-core tiles, and vsync-paced backbuffer/GPU presentation.

## Evidence & Compatibility

- **100% Pure-Omega MARKII Prototype Verified (`source/platform/libraries/render-commands/`):** Compiled natively on `windows_x86_64` with zero warnings (`exit 0`) using Omega's verified optimizer pipeline (`AvxFma3`, all 6 Psi passes, `UnsignedPowerOfTwoRemainderMask`, `X86ScaledIndexedLoad`, `SelectedAcyclicCallInliningV1`, `X86SelectXorZeroI64MaterializationV1`, `X86RelaxConditionalBranchesToRel8V1`).
  - **4K (3840×2160) single-core scalar benchmark (5 reps, 23.3M pixels = 10× 18%-dirty drag frames + 1× full 4K frame, DCE `2762843647026314824 / 3054307775946224792`):** `min = 45.20 ms` (`avg = 50.01 ms`, `max = 55.74 ms`) → **~2.92 ms per 18%-dirty 4K drag frame (70.0% of the 4.167 ms 240 Hz budget, ~343 FPS on 1 scalar core)** and **~16.1 ms per full 8.29M-pixel 4K frame** (2.4× faster than the legacy gallery's 38.99 ms).
- Every optimization matches its reference oracle byte-for-byte and passes native verification (`SWAR blend_rgb`, persistent 3-slot `SlotRing`, disjoint 16-rect `DamageList`, 64×64 L1D tile executor, and widget-free thin layout composing 3 distinct custom button styles).
- Performance claims require repetition-tested **min / avg / max** with DCE guards compared against hardware ceilings (4.167 ms @ 4K 240 Hz).
