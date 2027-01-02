# Running Cathedral tools

[Documentation](../README.md) · [Source map](../../tools/README.md) · [Architecture](../architecture/repository_layout.md)

## Start a run

Host builds use `build/host/` so an earlier checkout’s compiler records
can stay in `build/tools/`. Keep saved disks and workspaces in place.

For an interactive desktop, choose **QEMU** or **CINE** in
[Run and Debug](../../.vscode/launch.json), press **F5** and choose a
[fresh or saved install](boot/harness.md#vs-code-launches).

For the command line, build the harness from the repository root.
These examples use Linux x86-64. Use one compiler and its matching library.
If you use a release bundle, set `OMEGA_LIB` to its `lib/omega/library`
directory. With a matching sibling Omega checkout, the harness can use
the default library.

```sh
OMEGA_BIN="$(command -v omega)"
"$OMEGA_BIN" build --target linux_x86_64 --build-dir build/host/harness tools/boot/harness/build.omg
h=build/host/harness/cathedral_harness
"$h" --self-test
"$h" --source-layout "$PWD" "$OMEGA_BIN" linux_x86_64 "${OMEGA_LIB:--}"
"$h" --self-test-all "$PWD" "$OMEGA_BIN" linux_x86_64 "${OMEGA_LIB:--}"
```

The first check exercises the dispatcher. The last builds and runs the
registered host tools with self-tests. Choose a separate workload for
hardware, firmware or a complete guest.

## Choose a workload

| Goal | Guide |
| --- | --- |
| Boot an image and watch the guest | [Choose a test](boot/harness.md#choosing-a-test) · [Firmware entry fixtures](hosted/boot.md) · [Linux measurements](hosted/measurements.md) |
| Follow a native desktop action | [Workspace](desktop/overview.md) · [App admission](desktop/admission.md) · [Stock programs](desktop/stock.md) · [Files and windows](desktop/cabinet.md) · [Ask and Terminal](desktop/operations.md) · [Utilities](desktop/utilities.md) |
| Replay an app without a desktop | [Session](hosted/session.md) · [Policy](hosted/policy.md) · [Chooser](hosted/chooser.md) · [Colors](hosted/colors.md) · [Notes](hosted/notes.md) · [Folio, Files and Jot](hosted/folio.md) |
| Inspect rendering or execution | [App diagnostics](hosted/diagnostics.md) · [x64 interpreter](hosted/x64.md) · [Omega UI](hosted/ui.md) · [Portable Colors](hosted/portable-colors.md) · [Rendering benchmark](hosted/rendering.md) |
| Check a package or hardware contract | [Source layout](checks/source-layout.md) · [Compiler and hosted checks](checks/canaries.md) · [QEMU EDU](checks/devices/edu-register.md) · [USB keyboard](checks/devices/usb-keyboard.md) |
| Exercise ACPI | [Methods](checks/acpi/method.md) · [Upstream corpus](checks/acpi/method-upstream.md) · [Resource templates](checks/acpi/resource.md) |
| Ship an external app | [Starter and release files](packaging/programs.md#build-in-a-separate-workspace) · [Named QEMU install](boot/harness.md#install-signal-by-name-and-launch-it) · [Interrupted save](boot/harness.md#recover-signal-after-an-interrupted-save) · [Updates](boot/harness.md#upgrade-and-roll-back-signal) |
| Build an executable | [Process builder](packaging/programs.md) · [Components](packaging/components.md) · [ELF trimming](packaging/elf-trim.md) |
| Prepare or inspect a disk | [Volume CLI](storage/volume.md) · [Installation and upgrades](storage/volume.md#installation-and-upgrades) |
| Run a network scenario | [Network lab](network/lab.md) · [Chat across hosts](network/nodes.md) |

## Before committing

Use the same harness to format changed Omega files under `source/` and
`tools/`. Supply the comparison ref when your base differs from the default.

```sh
"$h" --format "$PWD" "$OMEGA_BIN" origin/main
"$h" --format-check "$PWD" "$OMEGA_BIN" origin/main
```
