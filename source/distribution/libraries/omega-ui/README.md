# Omega UI

This is Cathedral's canonical, checked-in component library. The Rust app API is
in `source-rs/distribution/libraries/omega-ui`; see the
[Cathedral build and usage guide](../../../../tools/omega-ui/README.md).
Run the commands below from the Cathedral repository root.

A native, immediate-mode UI library written in Omega. The package provides a
bounded box tree, two-pass layout, input handling, controls, text storage, themes,
docking, and software drawing. The Windows adapter supplies font measurement,
text editing, and cached bitmap painting; applications retain their windows.

The Windows gallery demonstrates controls, tasks, a virtual list, waveform
animation, typography, themes, docking, and a command palette. The headless
application checks the reusable library without opening a window.

The canonical library is `src/`, and the gallery source is `examples/gallery/`.
Run the built Windows UI from `build/omega-ui/gallery/omega-program.exe`. Older UI source
copies and gallery builds are not retained.

## Build and test

Use the supported compiler setup in the [Cathedral UI guide](../../../../tools/omega-ui/README.md#build).
The component builder and development tools share compiler selection: explicit
`--compiler`, `OMEGA_BIN`, the prepared checkout-local compiler, then PATH.
The helpers verify the optimization profile and record the selected binary's
hash in `build/omega-ui/compiler.json`; they do not build a second compiler.

```text
python tools/omega-ui/dev.py review --project headless_test
python tools/omega-ui/dev.py test
python tools/omega-ui/dev.py review --project gallery
python tools/omega-ui/dev.py gallery
python tools/omega-ui/dev.py snapshots
```

The headless suite works on supported Windows/macOS/Linux hosts. The gallery and
its bitmap replay require Windows. All gallery artifacts and captures live in
`build/omega-ui/gallery/`, outside the distribution source.

The `review` action refreshes package inputs. If it reports pending decisions,
inspect its generated review and source diff, edit only the pending decisions,
then run `python tools/omega-ui/dev.py resume --project <headless_test|gallery>`.
Generated `omega.lock` files bind local source paths and stay out of Git.

`test` runs the headless program in Terminal Psi, builds the native executable,
and checks that both runs succeed. `gallery` produces `build/omega-ui/gallery/omega-program.exe` and
deploys its font assets. `snapshots` runs that image's `OMEGA_HEADLESS` route,
checking input, keyboard focus, redraw invalidation, task layouts, and filtering
before writing captures to `build/omega-ui/gallery/`. The native route also alternates
1440-by-945 and 3840-by-2160 slider frames between partial bitmap updates and full
row uploads, reporting `FRAME_US` records. The helper checks 48 RGB capture pairs and launcher background occlusion,
including partial/full repainting, checkbox animation, prepared/uncached dot
rendering, and command-menu filtering and selection. It rejects mismatched pixels. Dot timing records distinguish full
repaints (`DOT_FRAME_US`) from partial hover and animation updates (`DOT_HOVER_US`).
Command-menu edit frames report `SEARCH_FRAME_US`. Panel drag records
(`PANEL_FRAME_US`) cover both splitter directions, preview movement, and release.
Continuous records (`STREAM_FRAME_US`, `PANEL_STREAM_FRAME_US`) time consecutive
input updates without captures or forced reference repaints between them.
`PANEL_CACHE` and `PANEL_STREAM_CACHE` record corner-cache reads, misses, and row reuse.
The refresh-rate target and experiment records are in [docs/performance.md](docs/performance.md).
These offscreen timings exclude compositor pacing and do not measure display FPS
or input-to-photon latency.

The gallery tabs retain a moving selection and support Left/Right, Home, and End
when focused. Its launcher has an independent 255-unit UTF-16 query with selection,
word navigation, clipboard shortcuts, undo/redo, and case-insensitive filtering.
The Windows editing engine owns query semantics; Omega paints the visible control.

The Windows host adapter has a native edit, bitmap-span and clipping regression: from
`tests/native_host`, run `omega update --offline`, review its proposal if needed,
then `omega run main.omg`. The library suite stays portable and uses `--both`.

## Using the package

Add a `Build::depend` path to `src/` in your application's `build.omg`.
Import the modules you use, then retain one `UiContext` across frames:

1. Advance `context.motion` once with `motion::advance` and elapsed milliseconds.
   Supply input and call `frame::begin`.
2. Add containers and controls with stable, nonzero IDs. Close containers with
   `widgets::end`; update your application model from the returned interactions.
3. Supply actual font measurements with `context::set_text_metrics` before
   layout. `fonts::measure` does this with the same fonts used to paint.
   Call `frame::next_pass`; when it returns true, build and measure again.
   Input edges are consumed once, the frame counter advances once, and four
   passes bound a view that keeps changing. Inspect `context.frame_error`.
4. Keep scheduling while `context.motion.animating` is true; set `motion.reduced`
   to respect a reduced-motion preference. Prepare `UiScene` once after layout;
   its band cursor paints surfaces and identifies foreground nodes in order.
   `raster::render` provides a 64-by-64 convenience path. Physical scanline hosts
   supply an explicit `UiViewport` through `raster::configure`.
5. Rebuild after input or animation changes. The next frame retires old text spans.

The parsed lifecycle example in `src/main.omg` and executable examples show
the actual API. Input uses the preceding frame's hit rectangles; a new view must
be laid out before a pointer can hit its controls.

This revision changes the development API. Replace integer layout options with
`UiAxis`, `UiSizing`, `UiAlignment`, and `UiJustify`; pass `UiContentKind` to
`add_node`. The former glyph-only `widgets::button` is `widgets::icon_button`; `widgets::button`
now takes a label and `ButtonOptions`. `widgets::text` returns its node index for
measurement. Physical coordinate helpers take the logical extent explicitly.
Application-specific content uses a named `UiContentKind::Extension` tag rather
than sharing the built-in control tags. `ThemePalette` is the single theme source.

`WindowsUiFonts` borrows the host's fonts and clipped device context in transparent
text mode. The host retains and releases those resources. `WindowsTextField`
borrows its hidden edit handle; query filtering remains application code.

## Source layout

```text
src/                       omega_ui package and public modules
    frame.omg              input consumption and bounded rebuild lifecycle
    scene.omg              prepared surfaces and shared paint cursor
    paint_boxes.omg        ordered box commands for a physical viewport
    viewport.omg           logical-to-physical coordinate contract
    list.omg               viewport-derived uniform-list ranges
    text_field.omg         selection and caret geometry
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

`src/main.omg` explains the frame lifecycle; `context.omg` owns layout and input,
`widgets.omg` the controls, `types.omg` and `palette.omg` their geometry and color
roles, `motion.omg` elapsed transitions, `text.omg` and `utf16.omg` text storage,
`dock.omg` docking geometry, and `raster.omg` and `tester.omg` drawing and input
simulation. The package name and `use omega_ui::...` imports remain unchanged.

The gallery, Windows adapter and headless suite declare the same immutable
upstream Git standard-library package through ordinary Build dependencies.
Omega acquires and reviews that package independently of the compiler checkout.
There is no private standard-library copy to maintain.
`--project headless_test` selects `tests/headless/`.

The [freestanding backend](platform/native/README.md) uses the same core inside
Cathedral. Apps describe their own controls; the host adapter receives scoped
input and publishes software images. The Windows
gallery remains the canonical full component showcase.

Run the Python tool checks with:

```sh
python -m unittest discover -s tools/omega-ui -p "test_*.py"
```

## Current limits

The context has 128 nodes, an eight-level container stack, and 8192 UTF-8 label
bytes, plus 64 retained motion channels. Channels unseen for 120 frames can be
reused. Docking has twelve slots. Drawing uses a 4096-pixel buffer. Allocation
failure returns -1 and a frame error; it cannot alias the root or unbalance
containers. These bounds are explicit; this is not an unbounded document UI.

The number field supports bounded stepping, keyboard navigation, and focus. Direct
numeric text editing and native accessibility exposure remain unfinished. The
gallery scales a fixed logical canvas; captures do not establish live interaction
or DPI correctness on every display. Linux and macOS window hosts are not included.

## Cathedral and other freestanding hosts

The [native component backend](platform/native/README.md) exposes caller-authored
frames with the same widgets, layout, editing, motion and scalar raster. It owns
no demo tree or app model. Cathedral's `cathedral-omega-ui` crate supplies typed
frame construction and scoped image publication; its demo is an ordinary client.
Apps compose views without adding providers or changing this library's exports.
