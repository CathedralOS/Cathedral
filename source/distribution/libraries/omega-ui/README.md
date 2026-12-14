# Omega UI

Cathedral's canonical immediate-mode UI library written in Omega; see [Cathedral build and usage guide](../../../../tools/omega-ui/README.md) and the standalone demo in `source/distribution/applications/omega-ui/`. Run commands below from the Cathedral root.

The library (`src/`) provides a bounded box tree, two-pass layout, input handling, controls, text storage, themes, docking, and software drawing. The Windows adapter adds font measurement, text editing, and cached bitmap drawing while apps own their windows. The Windows gallery (`examples/gallery/`, built to `build/omega-ui/gallery/omega-program.exe`) showcases controls, tasks, virtual lists, waveforms, typography, themes, docking, and a command palette; the headless suite checks the core library without a window.

## Build and test

Follow the compiler setup in [Cathedral UI guide](../../../../tools/omega-ui/README.md#build). All tools share compiler lookup (`--compiler`, `OMEGA_BIN`, checkout-local compiler, then PATH) and record the chosen binary's hash in `build/omega-ui/compiler.json`.

```text
python tools/omega-ui/dev.py review --project headless_test
python tools/omega-ui/dev.py test
python tools/omega-ui/dev.py review --project gallery
python tools/omega-ui/dev.py gallery
python tools/omega-ui/dev.py snapshots
```

The headless suite runs on Windows, macOS, and Linux; `gallery` and `snapshots` require Windows (artifacts go to `build/omega-ui/gallery/`). If `review` reports pending decisions, inspect the diff, edit only pending choices, and run `python tools/omega-ui/dev.py resume --project <headless_test|gallery>` (local `omega.lock` files stay gitignored).

`test` verifies the headless program passes in both Terminal Psi and native code. `gallery` builds `build/omega-ui/gallery/omega-program.exe` and copies fonts. `snapshots` runs `OMEGA_HEADLESS` to test input, focus, damage, task layouts, filtering, 48 exact RGB pairs (1440x945 and 3840x2160 partial vs full redraws, checkbox animation, dot rendering, command-menu filtering, launcher background occlusion), and writes timing records: `FRAME_US`, `DOT_FRAME_US`, `DOT_HOVER_US`, `SEARCH_FRAME_US`, `PANEL_FRAME_US`, continuous `STREAM_FRAME_US` / `PANEL_STREAM_FRAME_US`, and cache stats `PANEL_CACHE` / `PANEL_STREAM_CACHE`. See [docs/performance.md](docs/performance.md) for refresh-rate results (offscreen timings do not measure display FPS or input-to-photon latency).

Gallery tabs support Left/Right, Home, and End; its launcher holds a 255-unit UTF-16 query with selection, word jumps, clipboard, undo/redo, and case-insensitive filtering (Windows edit control owns text semantics while Omega paints). For the Windows adapter test, run `omega update --offline` then `omega run main.omg` inside `tests/native_host`; the portable suite uses `--both`.

## Using the package

Add a `Build::depend` path to `src/` in `build.omg`, import modules, and keep one `UiContext` across frames:

1. Advance animations once with `motion::advance` on `context.motion`, supply input, and call `frame::begin`.
2. Add containers/controls with stable nonzero IDs, close containers with `widgets::end`, and update your model from returned interactions.
3. Supply text sizes with `context::set_text_metrics` (`fonts::measure` matches painting fonts) before layout. Loop while `frame::next_pass` returns true (input edges consume once, max four passes); check `context.frame_error`.
4. Keep ticking while `context.motion.animating` is true (`motion.reduced` respects reduced motion). Build `UiScene` once after layout and paint with its band cursor (`raster::render` for 64x64, or `raster::configure` with `UiViewport` for physical scanlines).
5. Rebuild on input or animation; the next frame drops old text spans.

Input hit-tests against the previous frame's layout (`src/main.omg` has a parsed example). Current API types: `UiAxis`, `UiSizing`, `UiAlignment`, `UiJustify`, `UiContentKind` for `add_node` (custom content uses `UiContentKind::Extension`), `widgets::icon_button` vs `widgets::button` (taking label + `ButtonOptions`), `widgets::text` returning node index, explicit logical extents for physical helpers, and `ThemePalette` as the sole theme source. `WindowsUiFonts` borrows host fonts and a transparent clipped DC; `WindowsTextField` borrows its hidden edit handle while apps filter queries.

## Source layout

```text
src/                       omega_ui package and public modules
    frame.omg              input consumption and bounded rebuild lifecycle
    scene.omg              prepared surfaces and shared paint cursor
    paint_boxes.omg        ordered box commands for a physical viewport
    viewport.omg           logical-to-physical coordinate contract
    list.omg               viewport-derived uniform-list ranges
    text_field.omg         selection and caret geometry
    text_history.omg       bounded byte selections and undo/redo
platform/windows/          omega_ui_windows adapter package
    windows_host.omg       portable host contract
    windows_native.omg     checked native provider and ABI adapters
    win32_imports.omg      private exact raw native requirements
    build.omg              native locator bindings and package composition
    fonts.omg              native intrinsic measurement and text painting
    text_field.omg         Unicode editing, selection and pointer navigation
    box_painter.omg        cached scanline and direct bitmap backend
    corner_cache.omg       exact rounded-corner samples
    fill_cache.omg         native opaque span copies
examples/gallery/          Windows gallery and host
    main.omg               application model, entrypoint, native host
    view.omg               demonstration views
    painting.omg           demonstration drawing
    damage.omg             cached repaint tracking
    dock_damage.omg        old/new dock surface invalidation
    dock_rows.omg          example-specific scanline reuse boundaries
    text_clip.omg          one native text pass through the dirty union
    dots.omg               prepared waveform columns
    search.omg             command titles and filtering over a library editor
tests/
    headless/              executable library checks
    native_component/      independent freestanding layout/frame consumers
    native_host/           Windows adapter checks
assets/fonts/inter/        gallery fonts
```

Core modules: `src/main.omg` (lifecycle), `context.omg` (layout/input), `widgets.omg` (controls), `types.omg` and `palette.omg` (geometry/colors), `motion.omg` (animations), `text.omg` and `utf16.omg` (text), `dock.omg` (docking), `raster.omg` and `tester.omg` (drawing/testing), imported via `use omega_ui::...`. All projects pin the same upstream Git stdlib via Build dependencies (`--project headless_test` selects `tests/headless/`). The [freestanding backend](platform/native/README.md) runs the same core inside Cathedral.

Run Python tool tests:

```sh
python -m unittest discover -s tools/omega-ui -p "test_*.py"
```

## Undo for bounded byte editors

[Text history](src/text_history.omg) stores eight edits for a caller-owned
single-byte buffer of up to 256 bytes. The caller owns keyboard translation,
line wrapping and drawing. Track the active length, anchor and caret as
byte offsets in a `Selection`. A selection runs from the smaller offset up
to the larger one, excluding the end. Equal offsets mean an ordinary caret.

Call `remember` before an accepted edit. For a replacement, `erase` removes
the selection and leaves the caret at its start. Insert the replacement
without taking a second snapshot. Call `restore` with `redo` false to undo
or true to redo. Both directions restore text and selection. An edit after
undo discards the redo branch. Start each document with a fresh `History`.
The [Folio editor](../../applications/folio/app/editing.omg) demonstrates
this with the same app code on CINE and QEMU.

## Current limits

Fixed bounds: 128 nodes, 8-level container stack, 8192 UTF-8 label bytes, 64 motion channels (reclaimed after 120 idle frames), 12 dock slots, and a 4096-pixel drawing buffer; allocation overflow returns -1 and sets a frame error without corrupting the tree. Number fields support stepping, keyboard navigation, and focus; direct numeric text entry, accessibility, arbitrary DPI verification, and Linux/macOS window hosts are not implemented.

## Cathedral and other freestanding hosts

The [native component backend](platform/native/README.md) exposes widgets, layout, editing, motion, and scalar rastering with no demo model embedded. Standalone Omega apps (such as `source/distribution/applications/omega-ui/`) call `platform/native/main.omg::apply_frame` directly and publish regions via the Omega user runtime.
