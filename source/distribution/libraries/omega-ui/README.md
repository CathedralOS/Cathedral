# Omega UI

Cathedral's canonical immediate-mode UI library written in Omega; see [Cathedral build and usage guide](../../../../wiki/tools/hosted/ui.md) and the standalone demo in `source/distribution/applications/omega-ui/`. Run commands below from the Cathedral root.

The library (`src/`) provides a bounded box tree, two-pass layout, input handling, controls, text storage, themes, docking, and software drawing. The Windows adapter adds font measurement, text editing, and cached bitmap drawing while apps own their windows. The Windows gallery (`examples/gallery/`, built to `build/omega-ui/gallery/omega_ui_gallery.exe`) showcases controls, tasks, virtual lists, waveforms, typography, themes, docking, and a command palette; the headless suite checks the core library without a window.

## Build and test

Run these commands from the Cathedral root with Omega and its matching
library. The [headless test](tests/headless/build.omg) exercises layout,
input, text, motion and the software rasterizer without a window.

```sh
omega build --target linux_x86_64 --build-dir build/host/omega-ui source/distribution/libraries/omega-ui/tests/headless/build.omg
build/host/omega-ui/omega_ui_headless_test
```

For [guest and image checks](../../../../wiki/tools/hosted/ui.md#demo-and-validation),
follow the native backend into Cathedral's desktop harness. See the [Windows adapter checks](../../../../wiki/tools/hosted/ui.md#windows-adapter-and-gallery) for the native editor, bitmap spans and gallery frame comparisons.

## Using the package

Follow the [headless build plan](tests/headless/build.omg) to add `src/`
as a path dependency with the alias `omega_ui`. Keep one `UiContext`
across frames.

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
