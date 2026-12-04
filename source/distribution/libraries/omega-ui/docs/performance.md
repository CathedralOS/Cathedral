# Refresh-rate rendering

Run current checks from the Cathedral root with `python tools/omega-ui/dev.py
snapshots`; captures live in `build/omega-ui/gallery/`. Dated records below keep their original paths.

Target: finish drag work within one monitor refresh period, then verify live presentation. On 2026-10-22 (America/Los_Angeles), the primary Windows display reported 3840 x 2160 at 240 Hz (4.167 ms/frame). Offscreen CPU timings do not prove displayed FPS or input-to-display latency.

## Current architecture validation: 2026-10-23

The library uses linked children, a bounded frame lifecycle, prepared paint commands, explicit viewports, font intrinsics, reusable text editing, and viewport-derived list ranges. Windows bitmap, font, and edit services live in `platform/windows`; the gallery consumes them, and themes share one resolver. This proves shared ownership and behavior, not a speedup.

Canonical binary `47e0ed0798d40a627157998df03c29e6f288a007e9b0ba4195ef7a54dba2718d` was built by optimized compiler `10d0fae11579` (SHA256 `2cc2705d3a83...`), recorded in `build/compiler.json` and `oct23-architecture-pipeline.json`. Three native replays passed all 144 RGB pairs, six forced-fallback pairs, and twelve corner probes (zero channel error), outputting all 27 tab captures with intact launcher labels (`oct23-architecture-replay.json`). Light/dark, launcher, and zoomed corner images were visually checked.

The portable suite passed native and Terminal Psi runs (capacity/nesting errors, font intrinsics, bounded rebuilds, motion retirement, list ranges, stale paint rejection), plus the Windows editor/bitmap test and four tool tests (`oct23-architecture-library-tests.json`, `oct23-architecture-tools-tests.log`). One trailing blank line was removed after compilation; the pipeline record verifies preceding source bytes.

The compiler cleanup fix passed three regressions and an affected-crate run (8/9: an existing source guard flagged 13 unchanged diagnostic-string violations in eleven untouched files, matching baseline and kept red in `oct23-affine-cleanup-validation.json`).

Continuous input plus rendering (ms, median / p95 over 63 frames/case across three runs, keeping the slow second run):

| Drag | 1440 x 945 | 3840 x 2160 |
| --- | ---: | ---: |
| Slider | 1.070 / 1.173 | 2.903 / 3.347 |
| Root divider | 2.153 / 2.390 | 6.132 / 21.595 |
| Horizontal divider | 0.902 / 1.175 | 1.819 / 4.356 |
| Pane preview | 0.352 / 0.773 | 0.502 / 2.125 |

Default-size cases fit 4.167 ms. At 4K, root dragging (run p95s: 6.876, 26.668, 6.665 ms) and horizontal-divider p95 miss it. The earlier image measured 4K root median/p95 of 5.577/6.336 ms (and 6.919/10.185 ms on a later identical-image replay). Keep both baselines; these combined changes include a compiler fix and cannot isolate single UI edits (`oct23-architecture-render-comparison.json`). Displayed FPS and input-to-photon latency remain unmeasured.

The native gallery build took 897.265 s (checking 208.494 s, Terminal production 590.191 s with 589.101 s in lowering), which remains a workflow bottleneck; a live sample did not yield a usable profile.

## Original baseline and experiment

Baseline commit `0a0d99d` (image SHA256 `c8f558e7b2386962e109840b7f06e73f63bf3ac21ce10e256691c94732ef92ae`) had 4K slider median 26.449 ms, p95 28.495 ms (90 partial frames, render only)—missing even 60 Hz—and repainted the full dock regardless of motion.

Hypothesis: track 2D damage, invalidate only moving slider and old/new dock surfaces, clip software writes and native text, and present only that rectangle while keeping full redraws as exact RGB oracles across root-divider, horizontal-divider, and pane-preview drags (including release and drop targets). Reject any RGB mismatch. Detailed records sit under `build/validation/` (`refresh-baseline.json`, `refresh-*`), built with the existing optimized compiler described in README.md.

## Research log

2026-10-22 queries on Windows software redraw/presentation:

- `site:learn.microsoft.com DwmFlush waits until next present flush synchronize frame`
- `site:learn.microsoft.com high frame rate GDI Direct2D performance dirty rectangles rendering`

Reviewed:

- [DwmFlush](https://learn.microsoft.com/en-us/windows/win32/api/dwmapi/nf-dwmapi-dwmflush): waits for surface presentation; dropping the wait will not fit 26 ms of drawing into 4.167 ms.
- [DXGI latency guidance](https://learn.microsoft.com/en-us/windows/uwp/gaming/reduce-latency-with-dxgi-1-3-swap-chains): waitable flip chains schedule frames when accepted (possible later change, not proven here).
- [Direct2D overview](https://learn.microsoft.com/en-us/windows/win32/direct2d/direct2d-overview): hardware rendering is a fallback if bounded software drawing stays over budget.

Next: compare exact partial/full frames and CPU drag costs on the same binary outside build/capture work.

## First candidate: rejected

Image `513b8427d0a1f3dd06a1bf939d927deb1b9e3cdd07239c4705db0c22f12b0829` (`refresh-final-smoke-1.log`) matched 42/46 RGB pairs (4 slider preset misses; 18/18 dock pairs passed). 4K medians stayed 37.379 ms (root), 32.423 ms (horizontal), and 5.164 ms (preview). Discarded.

Next hypothesis: stop uniting disjoint regions into one large box and stop re-running dock layout/painting on identical scanlines—prepare box commands once and reuse proven-flat rows against the full-repaint oracle. The initial 2160-element row-array version timed out checking after ~945 CPU seconds and was replaced by up to 32 rectangles plus 34 row-flag words (bounding union on overflow).

2026-10-23 direct lookup for drags leaving the client window:

- [SetCapture](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-setcapture)
- [ReleaseCapture](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-releasecapture)

Without capture, held drags leaving the window can drop to the 16 ms idle poll; adding capture is a separate input fix requiring a live-window check.

## Prepared rows: correct, budget still missed

2026-10-23 image `986e59e822a30bf3d42c45b50f75729db188cfdceadfda616c26fe6483ede9d4`: 46/46 RGB pairs passed across three runs. Median/p95 (ms) at 1440 x 945: slider 1.532/2.026, root 8.172/14.673, horizontal 3.999/5.015, preview 1.246/4.542. At 4K: slider 11.687/14.145, root 30.502/36.544, horizontal 14.128/17.285, preview 3.720/17.596 (`build/validation/refresh-prepared-render-comparison.json`). Build took 1070.517 s (checking 698.370 s, Terminal Psi lowering 271.235 s).

Next compound candidate: cache corner color/coverage per radius and style, reuse flat dock backgrounds when no node paints there, skip opaque slider interior distance math, switch prepared rectangles to scalar copy records, and add pointer capture.

Direct lookups: [CreateDIBSection](https://learn.microsoft.com/en-us/windows/win32/api/wingdi/nf-wingdi-createdibsection), [RtlMoveMemory](https://learn.microsoft.com/en-us/windows/win32/devnotes/rtlmovememory), and [GetDIBits](https://learn.microsoft.com/en-us/windows/win32/api/wingdi/nf-wingdi-getdibits). The cache DIB is never selected into GDI; the frame DIB flushes GDI before CPU writes. After fixing a top-down/bottom-up scanline mismatch in the test fixture (scan 7 reads row 0 of an 8-row bitmap), the native fixture exited 0 (`refresh-cache-host-run.log`). Also checked [GetCapture](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-getcapture) and [WM_CAPTURECHANGED](https://learn.microsoft.com/en-us/windows/win32/inputdev/wm-capturechanged): since the gallery polls messages instead of owning WindowProc, it checks capture ownership during held drags and cancels stale active controls without recapturing (`refresh-cache-library-both.log` passed both native and interpreter).

Primary continuous CPU gate: `STREAM_FRAME_US` (slider 4..63) and `PANEL_STREAM_FRAME_US` (4..24), including release, with 4/5 ms steps (~240 Hz) and no forced oracle repaints in between; keep paired-image checks separately. Because the prepared candidate regressed full cached dots (8.689->16.663 ms normal, 27.578->55.170 ms 4K) and search edits (5.962->10.892 ms normal, 17.860->28.587 ms 4K), this candidate also removes repeated clip-helper calls on full-width spans.

## Exact sample cache: correct, CPU gate failed

2026-10-23 image `ed2d1324d658f88f5377e7b0e15e947e7aa4d496fea70d87ea5b8a91b6287f3d`: 138/138 RGB pairs passed and counters confirmed corner cache, flat background, and row reuse ran. Normal slider and preview p95 fit 4.167 ms, but normal root p95 was 10.177 ms; 4K p95s were slider 5.863, root 25.508, horizontal 11.351, and preview 5.997 ms (`build/validation/refresh-cache-render-comparison.json`), with dots/search still slower than baseline.

Stage medians from `refresh-cache-smoke-{1,2,3}.log` (indices 4..24) showed layout is tiny (0.036-0.052 ms) compared with raster-plus-flush (root 8.229/21.737 ms, horizontal 2.915/9.612 ms, preview 0.976/1.959 ms), ruling out a layout rewrite.

Next probe: replace large opaque scalar spans with native copies from a CPU-only 3840x24 uniform-color DIB (368,640 bytes, falling back to scalar on error), inline hot canvas-dimension reads, and skip optional clipping on full-width spans. Startup self-checks cover metadata, clipped endpoints, neighboring pixels, style fallback, empty spans, and 64x64 mode.

## Uniform native spans: correct, CPU gate failed

2026-10-23 image `a361127c0362920b4b6528cce0f4880b4962982391acc95c53679c6f1152a319`: 138/138 RGB pairs and fill self-checks passed. Continuous median/p95 (ms) at 1440x945: slider 1.732/2.590, root 7.621/9.141, horizontal 3.760/5.098, preview 1.263/3.733; at 4K: 4.883/6.040, 19.247/25.983, 9.115/10.171, 1.701/4.613. Cached dots stayed 12.896/42.873 ms and search 8.677/22.715 ms (`build/validation/refresh-fill-render-comparison.json`). Compile took 1543.915 s (checking 949.489 s, lowering 490.411 s, >=12 GB RAM).

Next: sample an offscreen child process to separate app instructions from GDI/copy work without rewriting the renderer (keeping perturbed samples separate from untouched timings). Read [GetThreadContext](https://learn.microsoft.com/en-us/windows/win32/api/processthreadsapi/nf-processthreadsapi-getthreadcontext), [AMD64 CONTEXT](https://learn.microsoft.com/en-us/windows/win32/api/winnt/ns-winnt-context), and [SuspendThread](https://learn.microsoft.com/en-us/windows/win32/api/processthreadsapi/nf-processthreadsapi-suspendthread) to use aligned contexts and always resume in `finally`.

## Attribution and next source candidate

Three sampling runs exited 0 (`refresh-fill-profile.json`, after fixing a child-exit race): 217/281 samples during 4K root drag hit the app image, the rest Windows modules or unresolved late-loaded DLLs.

Disassembly showed heavy forwarding branches and 64-bit identity moves. A temporary diagnostic patch threaded 18,436 branches and removed 122,560 64-bit identity moves (keeping zero-extending 32-bit self-moves). All 138 RGB pairs passed; 4K median/p95 dropped to slider 3.400/4.141, root 15.186/21.715, horizontal 6.680/8.038, preview 1.223/3.547 ms—helpful, not enough. Restored `a361127c...` (`refresh-branch-diagnostic-patches.json`).

Single-run removal probes (restoring original image afterward) showed 4K root median/p95 dropping to 7.753/12.386 ms without prepared dock painting, 15.172/19.507 ms without text, and 4.516/5.635 ms without both; normal root dropped from 7.621 to 3.794 ms without text and 0.328 ms without both (`refresh-removal-diagnostics.json`, `refresh-stage-removal-diagnostics.json`).

Next compound source candidate: paint text once through the exact union of CPU-written strips (keeping per-strip fallback on region failure and restoring union clips around modals), use plain physical arithmetic inside checked bounds, and apply the y=170 empty-canvas cutoff per scanline instead of rejecting the whole prepared dock path when pane padding starts at y=136 (<138). Checked [CreateRectRgn](https://learn.microsoft.com/en-us/windows/win32/api/wingdi/nf-wingdi-createrectrgn), [CombineRgn](https://learn.microsoft.com/en-us/windows/win32/api/wingdi/nf-wingdi-combinergn), and [SelectClipRgn](https://learn.microsoft.com/en-us/windows/win32/api/wingdi/nf-wingdi-selectcliprgn); native fixture passed (`refresh-text-host-run.log`).

2026-10-23 compiler refresh: fetched remote `main` `0dce4dc599e2596206d3ae5ce209729ec3800b6b` into a clean checkout and built release `mbx build -p omega --release` in 5m48s (SHA256 `aeea407a8a224b719ff9d5de1d3c06104ff025e886cb427e893ff727667dea19`, `build/compiler.json`, `build/main-latest-clean/omega.exe`). The old compiler had rejected `check_flat` for missing `py > 0` (`refresh-text-gallery-update.log`), while geometry library checks exited 0 natively and in Terminal (`refresh-text-library-both.log`, with the helper fixed to catch silent interpreter declines).

Gallery review on clean main timed out at 1,897.481 s wall / 1,815.219 s CPU without a verdict (`refresh-main-review-baseline.json`, after cancelling an initial run in `refresh-main-review.log`). An 80-sample profile hit `Engine::substituted` (27) and `memmove` (34) (`refresh-main-review-profile.json`), revealing `next = next.add(&piece)` cloning the polynomial every term. Target: finish gallery review within 300 s via local compiler patches (not claims about unmodified main):

1. In-place polynomial accumulation (`e82a6eb16be0be8117e081599c80c699e7259a9f7799f56480d4b0bfe0a1740f`, `refresh-main-accumulation.patch`): passed proof controls (`refresh-main-proof-controls.json`) but missed 300 s (`refresh-main-accumulation-review.json`, `refresh-main-accumulation-profile.json`).
2. Skip rebuilding unchanged polynomials (`81d8b5ab2492726a6788fbe6ee4d69cfba283402ffe3364b47c7e4ff1f71b335`, `refresh-main-substitution.patch`): passed arithmetic and proof controls, missed 300 s (`refresh-main-substitution-review.json`) and stopped at 597.613 s (`refresh-main-quality-review-stop.json`). Copy sampling found small 8--21 byte copies rather than huge names (`refresh-copy-sampler-selftest.json`, `refresh-copy-sampler-base-selftest.json`).
3. Stack walking via [StackWalk64](https://learn.microsoft.com/en-us/windows/win32/api/dbghelp/nf-dbghelp-stackwalk64), [STACKFRAME64](https://learn.microsoft.com/en-us/windows/win32/api/dbghelp/ns-dbghelp-stackframe64), and [ADDRESS64](https://learn.microsoft.com/en-us/windows/win32/api/dbghelp/ns-dbghelp-address64) placed substitution under hypothesis installation (`refresh-main-review-stacks.json`). Passing owned values (`03c064...`) passed tests but stopped at 1,203.824 s (`refresh-main-owned-review-stop.json`).
4. Deduplicating identical intrinsic integer comparisons (`ab774c65...`) passed all 13 checking tests (`refresh-main-carrier-tests.log`, `refresh-main-carrier-focused-controls.json`) and reviewed the headless library in 70.417 s (334 decisions: 328 schema, 6 std fs services, `refresh-main-library-policy-diff.json`, `update --offline --resume`). Native build hit `legalization/scalar_graph_input/byte_views.rs:423` (machine 24, op 1080, `refresh-main-library-both-sites.log`); adding the descriptor repair produced `cc52e624d068ff83ebe6d8310f0d79dd8cd8eb9a9fe9d1f3ff6345d4f1d5fcef` (`refresh-main-descriptor.patch`, saved under `build/main-latest-library-verified/`), passing headless native+interpreter exit 0 (`refresh-main-descriptor-library-both.json`). Gallery review stopped at 377.172 s (`refresh-main-descriptor-review-stop.json`, `refresh-main-descriptor-review-stacks.json`; `refresh-main-stacks-record-correction.json` notes an overwritten earlier stack file).
5. Size tracing (`50e723fe...`) saw 326 comparisons with 1-term/power-1 polynomials and 796-byte names (`refresh-main-size-trace-review.log`). Replacing string-keyed difference closure with indexed dense scratch up to 1,024 atoms (inspired by [PolyBench Floyd-Warshall implementation](https://github.com/llvm/llvm-test-suite/blob/main/SingleSource/Benchmarks/Polybench/medley/floyd-warshall/floyd-warshall.c) `kernel_floyd_warshall`, keeping exact integer semantics) passed 14 tests and 1,152 differential matrix checks (`refresh-main-indexed-tests.log`). Candidate `8c01bb53...` checked current source in 255.354 s (gallery 209.151 s) but stopped at 802.598 s during historical snapshot recovery (`refresh-main-indexed-review-stop.json`, `refresh-main-indexed-policy-stacks.json`), which was re-verifying ancestry across 27,832 snapshot directories.
6. Reading bounded routing metadata relative to the retained collection parent (using pinned `cap-fs-ext`/`cap-std` 4.0.3 [DirExt implementation](https://github.com/bytecodealliance/cap-std/blob/v4.0.3/cap-fs-ext/src/dir_ext.rs), keeping no-follow, ownership/ACL, and full source rehash) passed 14 recovery/ownership tests on Windows (`refresh-main-retained-custody-tests.log`, `refresh-main-retained-recovery-tests-final.log`). Built `ca193b07bf58507e2d6d819141ea751fc6c3b4628810c49561193a76c1fc93b2` in 52.94 s; gallery review finished in 277.358 s (exit 3, 334 matching decisions, `refresh-main-retained-gallery-review-decisions.json`), resume published `build.omg` and `omega.lock` in 198.527 s (`refresh-main-retained-gallery-resume.log`), and native compile took 590.265 s (checking 179.412 s, Terminal 288.263 s / lowering 287.083 s, `refresh-main-retained-gallery-compile.log`, `refresh-main-retained-native-stacks.json`).

Image `4f55ed03c893f1a2fc9e7557adb2b324c29b1f79e2fcfd2f82baf148a93aba18` passed 138/138 RGB pairs and checks, but missed 4K 240 Hz (`refresh-main-retained-render-comparison.json`): 4K median/p95 slider 3.156/4.946, root 16.963/21.189, horizontal 7.084/8.440, preview 1.378/5.043 ms; dots 38.991 ms, search 17.576 ms.

Per-row command indexing (`a5d4a4bf1f423ace74fce96a4d8ae9ab244ed4291795e44a1a9f74555d6233c4`, review 390.129 s, build 625.169 s) passed 138 RGB pairs (`refresh-row-index-render-comparison.json`) but regressed slider and 1440x945 root drag (6.446->9.960 ms); rejected and reverted (`build/validation/refresh-row-index-{rejected.patch,decision.json}`). Producer `ca193b07...` also passed focused proof controls (`refresh-main-retained-focused-controls.json`) and library agreement (`refresh-main-retained-library-both.json`). Restored renderer reviewed in 211.594 s (`refresh-final-review.json`) and compiled in 596.599 s (`refresh-final-gallery-compile.json`), reproducing `4f55ed03...` in `build/gallery/omega-program.exe` and passing a fresh 46-pair replay (`refresh-final-replay.json`). Standalone Windows adapter tests passed (`refresh-final-native-host.json`) after keeping the editor buffer in one owning state to avoid `captured loan forwarding changes descriptor type` (`refresh-final-native-host-refusal.json`).

2026-10-23 rebase onto main `f7da4c386ebf` built compiler `434b70cf...` in 288.145 s. Fixed synthesizer header alignment, removed the hard-coded 60 Hz caption, painted rounded-pane fill and stroke together per row (dropping `python tools/omega-ui/check_outline_snapshots.py build/omega-ui/gallery` corner error from 10 to 1, limit 3), and batched identical consecutive scanlines via [RtlMoveMemory contract](https://learn.microsoft.com/en-us/windows/win32/devnotes/rtlmovememory) (query: `site.learn.microsoft.com RtlMoveMemory routine Length source destination memory blocks`). Retained image `40a263ea...` (`build/validation/oct23-corners-pipeline.json`, `oct23-corners-render-comparison.json`, `oct23-corners-outline-{1,2,3}.log`) passed 138 RGB pairs and improved root p95 from 8.179 to 5.443 ms (1440x945) and 21.189 to 10.692 ms (4K; horizontal 4.215 ms). Sampling found 125/168 samples in app code, 29 ntdll, 14 unknown (`oct23-pane-profile.json`).

Next, replaced the 1.25-px corner Hermite filter with a 1-px ramp to eliminate an axis-join halo (`oct23-box-alignment-red.log`, `oct23-alignment-outline-red.log`), bringing all 12 pane-corner probes to error 0 (`oct23-alignment-pipeline.json`). Also painted commands directly into the DIB below the empty-canvas cutoff (batched opaque fills, read-modify-write for AA edges, scanline fallback on copy failure; checked [CreateDIBSection remarks](https://learn.microsoft.com/en-us/windows/win32/api/wingdi/nf-wingdi-createdibsection) via `site.learn.microsoft.com DIB section direct access bitmap pixels GdiFlush synchronization`). Compiled in 540.611 s (review 175.457 s): root drag dropped to 2.089/3.762 ms (1440x945) and 6.166/9.588 ms (4K; horizontal 1.624/2.878, preview 0.482/1.790 ms; fill-cache reads 830293->220568, `oct23-alignment-render-comparison.json`).

Deferring `prepare_rows` unless scanline fallback runs (review 142.239 s, compile 537.508 s) passed 144 RGB pairs (including forced fallbacks) and 12 zero-error corner probes: root drag reached 1.997/2.175 ms (1440x945) and 5.577/6.336 ms (4K; slider 2.884, horizontal 1.848, preview 1.761 ms; `oct23-plan-pipeline.json`, `oct23-plan-render-comparison.json`). Default-size drag gates passed; 4K root stayed red.

A mirrored bulk-corner-copy experiment (checked [BITMAPINFOHEADER contract](https://learn.microsoft.com/en-us/previous-versions/dd183376(v=vs.85)) via `site.learn.microsoft.com BITMAPINFOHEADER 32 bpp BI_RGB high byte not used`, +375 KiB cache) passed 144 RGB pairs but regressed 4K root median (6.279 vs 5.652 ms; p95 8.444 vs 9.983 ms; normal 2.026 vs 2.038 ms). Rejected and reverted to `807aa1b` (`oct23-bulk-render-comparison.json`, `oct23-bulk-pipeline.json`, `oct23-bulk-rejected.patch`).

Final restored build (review 175.536 s, compile 609.101 s) matched `f8d3a6fea902...` byte-for-byte (`oct23-final-pipeline.json`), passing a fresh replay of 48 RGB pairs, both forced fallbacks, 4 zero-error corner probes, 27 tabs, and visual checks (`oct23-final-replay.json`, `oct23-final-smoke.log`, `oct23-final-synth-light.png`, `oct23-final-pane-corner.png`). Fresh root p95 was 2.174 ms (normal, median 2.002) and 10.185 ms (4K, median 6.919 ms vs 6.336 ms in the 3-run batch), showing 4K tail variance and keeping 4K 240 Hz and live FPS open.
