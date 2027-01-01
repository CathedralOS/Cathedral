# Omega UI for Cathedral applications

[Tools](../index.md) · [Source](../../../tools/hosted/ui/)

Omega UI's implementation, native backend, fonts, examples, and tests live in `source/distribution/libraries/omega-ui`. The demo is a standalone pure-Omega process whose model and view live in `source/distribution/applications/omega-ui/process/view.omg` (calling `source/distribution/libraries/omega-ui/platform/native/main.omg::apply_frame` directly without a Rust host wrapper).

## Build

The standalone Omega UI demo compiles directly via pure-Omega [omega-user/builder](../../../tools/packaging/user/builder/build.omg) (`build-user`), and its guest QMP verification runs via pure-Omega [desktop-runner](../../../tools/boot/desktop/runner/build.omg) (`omega-ui` workload). Snapshot and outline verification live in pure-Omega [verify-bmp](../../../tools/hosted/ui/verify-bmp/build.omg) and [check-outline-snapshots](../../../tools/hosted/ui/check-outline-snapshots/build.omg).

UI source uses nested machines, explicit machine arguments, and Build-owned native bindings. Components link statically into normal ELFs (the pure-Omega [elf](../../../tools/packaging/component/elf/build.omg) checker rejects imports, unresolved symbols, runtime relocations, TLS, and implicit mutable globals). Generated locks and images stay in ignored build output while all UI source and fonts stay in Git.

## Source and development tools

Keep all Omega UI changes in `source/distribution/libraries/omega-ui` and `source/distribution/applications/omega-ui`—do not create a separate repo. Host tools live in `tools/hosted/ui` (`verify-bmp/` and `check-outline-snapshots/`) and artifacts in `build/omega-ui`.

## Demo and validation

Start with the [demo view](../../../source/distribution/applications/omega-ui/process/view.omg)
and the [native backend](../../../source/distribution/libraries/omega-ui/platform/native/main.omg).
The hosted check runs an independently packaged application through
the [x64 interpreter](x64.md#independent-omega-ui). For a complete guest,
choose [the desktop-omega-ui workload](../boot/harness.md#choosing-a-test).
It drives the installed application through QMP across a cold boot.

Run the image comparison tools separately from the repository root.

```sh
omega run --psi-work-budget 100000000 tools/hosted/ui/verify-bmp/build.omg -- --self-test
omega run --psi-work-budget 100000000 tools/hosted/ui/check-outline-snapshots/build.omg -- --self-test
```

## Windows adapter and gallery

The [native host test](../../../source/distribution/libraries/omega-ui/tests/native_host/main.omg)
exercises RichEdit selection and undo, bitmap bounds and clipping. The
[gallery](../../../source/distribution/libraries/omega-ui/examples/gallery/main.omg)
exercises the complete Windows drawing path. Each application selects the
[adapter](../../../source/distribution/libraries/omega-ui/platform/windows/README.md)
and accepts its host service. The adapter owns all 66 Win32 import bindings.

```sh
omega build --target windows_x86_64 --build-dir build/omega-ui/native-host source/distribution/libraries/omega-ui/tests/native_host/build.omg
omega build --target windows_x86_64 --build-dir build/omega-ui/gallery source/distribution/libraries/omega-ui/examples/gallery/build.omg
```

Copy the three Inter fonts from [the library](../../../source/distribution/libraries/omega-ui/assets/fonts/inter/)
to `build/omega-ui/gallery/fonts/` beside `omega_ui_gallery.exe`.
Run `omega_ui_native_host_test.exe` first. Then run `omega_ui_gallery.exe`
with `OMEGA_HEADLESS=1` from an empty output directory with at least 2 GiB free.
Both programs should exit with status zero. Wine 10 with a virtual X display
also exercises this path on Linux. Measure live frame timing on Windows.

Build [verify-bmp](../../../tools/hosted/ui/verify-bmp/build.omg) and
[check-outline-snapshots](../../../tools/hosted/ui/check-outline-snapshots/build.omg)
for the host. Pass `snapshots <output-directory>` to `cathedral_omega_ui_verify_bmp`
and `<output-directory>` to `cathedral_check_outline_snapshots`. These checks
compare 48 partial and full redraws, background labels and rounded corners.

## Bounds

Core limits: 128 nodes (including root), 8 nesting levels, 8 KiB frame text, 256 bytes/label, 128 bytes/text field, max viewport 3840x2160, CPU x86-64 System V rendering with grayscale Inter glyphs. Demo key transport does not yet send modifiers/composed text (generic hosts can pass modifier flags). Unicode/IME, clipboard, ARM64, and refresh-rate targets are not yet met.

Bounded objects now allow 256 pages (1 MiB) so reusable app code fits (per-task private/reader caps remain 1024/4096, normal app private grants 128 pages, root quota 2 MiB, all funded and permission-checked). Matrix default physical reservations cover load plus private images; storage splits funded private pages between cache and replies rather than starving cache. Larger apps need larger owner grants. Image-frame ledgers track all translation tables under caller limits and frame sources.

On macOS, the address-space ceiling keeps the launcher's existing VM reservation plus the declared allocation budget (large VM reservations are not resident RAM). The kernel enforces and inherits this ceiling (keeping any stricter inherited hard cap) as an address-space cap, not a resident-memory guarantee.
