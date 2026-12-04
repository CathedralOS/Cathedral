# Omega UI for Cathedral applications

`cathedral-omega-ui` is the userspace UI crate in `source-rs/distribution/libraries/omega-ui`; its Omega implementation, native backend, fonts, examples, and tests live in `source/distribution/libraries/omega-ui`. Rust apps describe component trees while compiled Omega handles controls, editing, motion, layout, and rendering. The demo is a standalone Omega process whose model and view live in `source/distribution/applications/omega-ui/process/view.omg`.

## Build

Add `cathedral-omega-ui.workspace = true` to your Cargo dependencies; its build script prepares the native exports automatically with no special harness rules. The headless test uses the compiler's bundled `system` package for output and exit; the Windows gallery manifest pins its own Git dependency.

UI source uses nested machines, explicit machine arguments, and Build-owned native bindings, built with the desktop closure's qualified compiler (named in the [process runtime](../omega-user/README.md) guide; qualification in [the handoff](../../TASKS_RUST.md)). Compiler lookup order: `--compiler`, `OMEGA_BIN`, `build/omega-user/compiler/omega.exe` (`omega` off Windows), then PATH. (For current UI source development, lookup checks `--compiler`, `OMEGA_BIN`, `build/omega-ui/canonical-compiler/target/release/omega.exe` or `omega`, then PATH; a selected compiler's error is reported directly rather than falling back.) Never swap in an unqualified compiler. Python 3 is required; no font runtime or new Cargo dependency is needed. Set `OMEGA_UI_COMPONENT_DIR` to reuse already-prepared artifacts. Compilation runs through the [bounded compiler process](../omega-component/process.py) and never publishes a receipt on failure.

The Rust F5 profile includes the UI demo. If package review asks for acceptance, inspect the proposal, resume, and rebuild, keeping the component directory and receipt together (ABI 2 Rust callers stay unchanged). Windows release compiler `b51ac370b6cec` (SHA-256 `9c1085895855ceb2cd75aac5080e16490a55b57f0738f1cc086c7a2927cfde6b`) is qualified on F5 desktop, cold reopen, UI-app launch, and owner close ([the handoff](../../TASKS_RUST.md#canonical-omega-ui-source)), not the separate Windows gallery. If an older `omega.lock` fails schema checks, move it aside and run a fresh review instead of hand-editing it.

`build/omega-ui/component/receipt.json` hashes sources, compiler, and exports and registers them with Cargo so edits trigger rebuilds. Manual build: `python tools/omega-ui/build.py`. The image checker rejects imports, unresolved symbols, runtime relocations, TLS, and implicit mutable globals; components link statically into normal ELFs (not dynamic admission or an OS proof verdict). Generated locks and images stay in ignored build output while all UI source and fonts stay in Git.

## Source and development tools

Keep all Omega UI changes in `source/distribution/libraries/omega-ui` and its matching Rust crate—do not create a separate repo. Host scripts live in `tools/omega-ui` and artifacts in `build/omega-ui`.

```text
python tools/omega-ui/dev.py review --project headless_test
python tools/omega-ui/dev.py test
python tools/omega-ui/dev.py review --project gallery
python tools/omega-ui/dev.py gallery
python tools/omega-ui/dev.py snapshots
```

First gallery review fetches its pinned Git dependency (`--offline` restricts to cached sources); review and resume pending rows before running. Import the context with `use {omega_ui}/context.omg;` (`|context|::UiContext`), configure with `|context|::setup(@mutable context, width, height, dark)`, and pass arguments to nested machines. `gallery` and `snapshots` require Windows (output in `build/omega-ui/gallery`). Regenerate font atlases only when fonts change via `python tools/omega-ui/bake_native_font.py` (needs Pillow).

## App lifecycle

1. Acquire an interaction binding through normal startup services.
2. Call `native_api().layout()`, allocate exclusive state and 16 KiB packet buffers (may slice one private allocation), construct `Ui`, and call `resize` with your logical extent.
3. Keep your app model (with one `TextInput` per editable field) and call `Ui::build` to describe the view; update the model from `Response` values (a model change triggers another pass with input edges already consumed).
4. Stage each pointer/key edge and build before the next edge. Call `tick(elapsed_ms)` and rebuild while `stats().animating` is true; hosts own scheduling and widgets never poll devices.
5. Read paint bounds from `Node` values and rows from `widgets::row`, or use `Presenter` (borrowing `Services`) to publish regions sized to your image backing once per input batch.

`lib.rs` includes a typechecked example. Controls: buttons (4 variants), toggles, checkboxes, sliders, progress bars, text fields, labels/headings, rows, columns, cards, spacers, and dividers. `Frame::theme` picks shared theme tokens. Control IDs must be positive and unique per frame (no IDs reserved by the backend).

`Node` handles belong to one instance and build pass (stale or foreign nodes fail). Each `TextInput` holds its own text, caret, selection, and scroll, supporting selection, Ctrl+A, Shift navigation, Home/End, Delete, and Backspace. Malformed packets, bad phases, duplicate IDs, overflow, and unclosed nesting fail cleanly and invalidate the scene until the next valid build.

`Presenter` owns surface names for one view epoch (`present` and `retire` borrow the same mutable `Services` used for polling, with no second transport client). The demo uses shared transport (funding one notification, one private mailbox page, and one reader page) while keeping immutable image grants. It creates/retires region surfaces atomically, rejecting insufficient backing before starting a batch and aborting on staging errors. Call `Presenter::retire` on live bindings; retired views release surfaces via the parent. Apps still own startup, input translation, loss handling, persistence, and process exit. The crate has no distribution dependency.

## Demo and validation

```text
python tools/boot-harness-rs/run.py --release --window --fresh
```

F5 launches the same build: create/enter a user and click the fifth launcher icon (Omega UI). Theme switches appearance, Reset restores state, Clear empties the field, Volume toggles the slider to test dynamic composition, and X closes. Text is not saved; trace-input is opt-in so normal builds never log keystrokes.

```text
cd source-rs
cargo test --locked -p cathedral-omega-ui
cd ..
python -m unittest discover -s tools/omega-ui -p "test_*.py"
python -m unittest discover -s tools/omega-component -p "test_*.py"
python tools/omega-ui/test_guest.py
```

`cargo test --locked -p cathedral-omega-ui --lib` links exports into executable text on Linux x86-64 (or maps executable memory on Windows) and runs seven tests covering views, separate instances, multiple editors, input, motion, bad packets, and recovery. `test_guest.py` runs real QMP input on fresh/cold disposable disks (region toggle, editing, close/reopen).

## Bounds

Core limits: 128 nodes (including root), 8 nesting levels, 8 KiB frame text, 256 bytes/label, 128 bytes/text field, max viewport 3840x2160, CPU x86-64 System V rendering with grayscale Inter glyphs. Demo key transport does not yet send modifiers/composed text (generic hosts can pass modifier flags). Unicode/IME, clipboard, ARM64, and refresh-rate targets are not yet met.

Bounded objects now allow 256 pages (1 MiB) so reusable app code fits (per-task private/reader caps remain 1024/4096, normal app private grants 128 pages, root quota 2 MiB, all funded and permission-checked). Matrix default physical reservations cover load plus private images; storage splits funded private pages between cache and replies rather than starving cache. Larger apps need larger owner grants. Image-frame ledgers track all translation tables under caller limits and frame sources.

On macOS, the address-space ceiling keeps the launcher's existing VM reservation plus the declared allocation budget (large VM reservations are not resident RAM). The kernel enforces and inherits this ceiling (keeping any stricter inherited hard cap) as an address-space cap, not a resident-memory guarantee.
