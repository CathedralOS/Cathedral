# Omega UI for Cathedral applications

Omega UI's implementation, native backend, fonts, examples, and tests live in `source/distribution/libraries/omega-ui`. The demo is a standalone pure-Omega process whose model and view live in `source/distribution/applications/omega-ui/process/view.omg` (calling `source/distribution/libraries/omega-ui/platform/native/main.omg::apply_frame` directly without a Rust host wrapper).

## Build

The standalone Omega UI demo compiles directly via pure-Omega [omega-user/builder](../omega-user/builder/build.omg) (`build-user`), and its guest QMP verification runs via pure-Omega [desktop-runner](../boot-harness-rs/desktop-runner/build.omg) (`omega-ui` workload). Snapshot and outline verification live in pure-Omega [verify-bmp](verify-bmp/build.omg) and [check-outline-snapshots](check-outline-snapshots/build.omg).

UI source uses nested machines, explicit machine arguments, and Build-owned native bindings. Components link statically into normal ELFs (the pure-Omega [elf](../omega-component/elf/build.omg) checker rejects imports, unresolved symbols, runtime relocations, TLS, and implicit mutable globals). Generated locks and images stay in ignored build output while all UI source and fonts stay in Git.

## Source and development tools

Keep all Omega UI changes in `source/distribution/libraries/omega-ui` and `source/distribution/applications/omega-ui`—do not create a separate repo. Host tools live in `tools/omega-ui` (`verify-bmp/` and `check-outline-snapshots/`) and artifacts in `build/omega-ui`.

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
python -m unittest discover -s tools/omega-ui -p "test_*.py"
python -m unittest discover -s tools/omega-component -p "test_*.py"
python tools/omega-ui/test_guest.py
```

`test_guest.py` runs real QMP input on fresh/cold disposable disks (region toggle, editing, close/reopen) against the standalone pure-Omega UI demo.

## Bounds

Core limits: 128 nodes (including root), 8 nesting levels, 8 KiB frame text, 256 bytes/label, 128 bytes/text field, max viewport 3840x2160, CPU x86-64 System V rendering with grayscale Inter glyphs. Demo key transport does not yet send modifiers/composed text (generic hosts can pass modifier flags). Unicode/IME, clipboard, ARM64, and refresh-rate targets are not yet met.

Bounded objects now allow 256 pages (1 MiB) so reusable app code fits (per-task private/reader caps remain 1024/4096, normal app private grants 128 pages, root quota 2 MiB, all funded and permission-checked). Matrix default physical reservations cover load plus private images; storage splits funded private pages between cache and replies rather than starving cache. Larger apps need larger owner grants. Image-frame ledgers track all translation tables under caller limits and frame sources.

On macOS, the address-space ceiling keeps the launcher's existing VM reservation plus the declared allocation budget (large VM reservations are not resident RAM). The kernel enforces and inherits this ceiling (keeping any stricter inherited hard cap) as an address-space cap, not a resident-memory guarantee.
