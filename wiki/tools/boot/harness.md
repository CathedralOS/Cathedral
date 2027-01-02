# Cathedral boot harness

[Tools](../index.md) · [Source](../../../tools/boot/harness/) · [OsEmu replay](osemu.md)

Start with the [tested compiler and library](#omega-toolchain).

The Cathedral host harness and every supporting tool under `tools/boot/`
are written in pure Omega (zero Python, zero Rust). Build and run
[harness/build.omg](../../../tools/boot/harness/build.omg):

```sh
omega build --target linux_x86_64 --build-dir build/host/harness tools/boot/harness/build.omg
build/host/harness/cathedral_harness --self-test
build/host/harness/cathedral_harness --format-check "$PWD" "$OMEGA_BIN" origin/main
build/host/harness/cathedral_harness --source-layout "$PWD" "$OMEGA_BIN" linux_x86_64
build/host/harness/cathedral_harness --check-boundary "$PWD" "$OMEGA_BIN" linux_x86_64
build/host/harness/cathedral_harness --self-test-all "$PWD" "$OMEGA_BIN" linux_x86_64
build/host/harness/cathedral_harness --hosted "$PWD" "$OMEGA_BIN" all both
build/host/harness/cathedral_harness --boot "$PWD" "$OMEGA_BIN" linux_x86_64 smoke 120000 256 /usr/bin/qemu-system-x86_64 -
build/host/harness/cathedral_harness --boot "$PWD" "$OMEGA_BIN" linux_x86_64 matrix-desktop-test 120000 256 /usr/bin/qemu-system-x86_64 -
build/host/harness/cathedral_harness --boot "$PWD" "$OMEGA_BIN" linux_x86_64 desktop 180000 256 /usr/bin/qemu-system-x86_64 -
```

A warm `--boot` checks the compiler, builder, local kernel packages, Omega
library and registry. The `psi.inputs` record also covers the saved Psi and
both QEMU environment records. The `image.inputs` record adds the digest of
the EFI image. The harness rebuilds when an input changes or cannot be
measured. If only the EFI changed, the build can resume at `--build-efi`.

The [kernel image tool](../../../tools/boot/image/kernel/main.omg) runs the
same compiler's `psi inspect --artifact` before writing either record.
It requires successful validation and a single installation. It checks
the ten returning entries against the QEMU device policy, then binds both
records to the decoded entry, registrar machine, operation, vocabulary
and program fingerprint. The records retain readable launch conditions.
For standalone use, run `cathedral_omega_kernel --synthesize "$OMEGA_BIN" terminal.psi bootstrap.rec delivery.rec`.

The kernel's [root Build](../../../source/kernel/boot/uefi/build.omg)
selects and accepts the registrar and completion provider. Omega derives
the image requirements from that selection. The harness keeps its own
deployment records for offline review. It passes no environment-assumption
options to the compiler.

These records state the QEMU q35 and OVMF assumptions for a single vCPU.
From entry through IDT publication, the guest assumes no asynchronous NMI,
machine check or physical failure. During installation the guest owns the
table, TSS and stacks exclusively. In manual EOI mode the master PIC
delivers IRQ0, IRQ1 and IRQ3 at vectors 32, 33 and 35. These correspond
to registrar operands 32, 33 and 34. Each arrival requires one byte
`0x20` written to port `0x20`. Exceptions 0, 6, 13 and 14 and software
entries 48, 128 and 129 consume their acknowledgements without an EOI.
The launch configuration must exclude other sources on those gates.
Vectors 2 and 18 follow architectural NMI and machine check delivery and
blocking. The run excludes debug injection, tracing and hardware breakpoints.

For a user-installed LLVM toolchain, append its binary directory after the Omega library root. Use `-` for the library root to keep its default. Bundled userspace profiles use the `clang` and `ld.lld` executables in that directory.

## Follow a boot in code

1. [main.omg](../../../tools/boot/harness/main.omg) parses the command.
   [modes.omg](../../../tools/boot/harness/modes.omg) selects the profile,
   expected marker, disk lifetime and window policy.
2. [cmd_boot](../../../tools/boot/harness/boot.omg) prepares the image
   and resolves firmware. In the same file, `dispatch_qemu` selects the
   first matching workload. Start there when adding a mode.
3. Each [workload](../../../tools/boot/harness/workloads/) owns its
   own sequence of boots, inputs and checks. For example, follow
   [matrix-desktop-test](../../../tools/boot/harness/workloads/matrix.omg)
   through the first launch and the cold restart.
4. [qemu.omg](../../../tools/boot/harness/qemu.omg) encodes the drive,
   firmware and audio arguments for the [QEMU runner](../../../tools/boot/qemu/).

## VS Code launches

Select **QEMU** or **CINE** in [Run and Debug](../../../.vscode/launch.json).
Press **F5** and choose **Fresh install** (the default) or **Saved install**.
Close the previous window before starting another run.

**CINE** opens the [native workspace](../desktop/overview.md) on x86-64 Windows or Linux with X11 or XWayland.
Fresh sessions live in memory. Saved sessions use `build/native-workspace.bin`.
When clang and ld.lld are available in `LLVM_BIN`, F5 also prepares all six stock apps.
Windows additionally checks `C:\Program Files\LLVM\bin` and Linux looks alongside clang on PATH. Without LLVM it launches
the built-in versions. See [stock application builds](#stock-application-builds).

**QEMU** runs the full distribution with AC'97 audio. On Windows, Linux and
macOS the harness launches QEMU and waits for it to exit. The runner
receives a [list of session variables](../../../tools/boot/window-session/environment.omg)
for the display and audio backends. Use an absolute QEMU executable path.

| QEMU choice | Mode | Disk under `build/boot-harness-rs/` |
| --- | --- | --- |
| Fresh install | `interactive-fresh` | Replaces only `interactive-fresh/guest.raw` on each run. |
| Saved install | `interactive` | Creates or updates `cathedral-storage.raw`. |

Use the [command line](#choosing-a-test) for automated tests and hosted
checks. The kernel smoke test has no data disk. Guest tests use their own
directories. Hosted checks run in the terminal with simulated services.

## Omega toolchain

The tested Linux x86-64 pair is Rust-built Omega main at
[`bfa4d2df61f2ac8094a5033ed0abb187163df869`](https://github.com/CathedralOS/Omega/commit/bfa4d2df61f2ac8094a5033ed0abb187163df869)
and its own `source/library`. It includes the static interrupt installer
from [#30190](https://github.com/CathedralOS/Omega/pull/30190). The stock
release predates this interface. A successful host tool build alone
does not verify interrupt support.

Point `OMEGA_ROOT` at an isolated checkout of that revision. From
Cathedral, verify the printed commit before building. The commands
assume Cargo's default target directory and use the release profile
settings from the QEMU run.

```sh
export OMEGA_ROOT="$(cd ../Omega && pwd)"
git -C "$OMEGA_ROOT" rev-parse HEAD
(cd "$OMEGA_ROOT" && cargo build --locked --release -p omega --bin omega --jobs 3)
export OMEGA_BIN="$OMEGA_ROOT/target/release/omega"
export OMEGA_LIBRARY_ROOT="$OMEGA_ROOT/source/library"
export PATH="$OMEGA_ROOT/target/release:$PATH"
```

When updating the pair, run both `smoke` and an installed workload such
as `desktop-files`. Smoke checks the kernel. The two Files boots also
exercise component compilation, installation, user interaction and
persistent document access.

### Compiler discovery

The Windows launches use PowerShell and prefer `build/omega-compiler/release/omega.exe`
over `omega` on PATH. For both F5 profiles, an explicit `OMEGA_LIBRARY_ROOT`
overrides the default. Otherwise the harness looks for `lib/omega/library`
under the selected compiler's installation root before falling back to
`../Omega/source/library`. Update the executable and bundled library together.
The same lookup applies to `--boot`, `--stock-apps` and `--build-cxe` when
given the absolute compiler path and no library override.
For guests, install QEMU x86-64, OVMF and LLVM. Windows also searches
`%ProgramFiles%\qemu`. Use `OVMF` and `LLVM_BIN` to override discovery.

### Stock application builds

Interactive QEMU builds link the shipped desktop apps directly as
[Cathedral executables](../packaging/programs.md#build-a-cathedral-executable).
The installer takes the decorated files in `<mode>/programs/`. Startup
components, Matrix, drivers, services and the automated probe modes
keep their existing ELF path. Both installers use the same title and
artwork packaging. Chooser has the stock title `LAUNCHER`.

To stage the six files for the native desktop, run

```sh
build/host/harness/cathedral_harness --stock-apps "$PWD" "$OMEGA_BIN" linux_x86_64
```

Use the host target and executable for your system. Optional final arguments
are the Omega library directory (or `-` for the default) and the LLVM binary
directory. The first run builds any missing host tools. Later runs check
the cached build inputs. No QEMU, firmware or disk is required.

A successful build writes six files in `build/apps/`. The last line of
output contains three space-separated options. Each contains two BLAKE3
digests of the packaged files, each encoded as 64 lowercase hex digits.

| Option | First digest | Second digest |
| --- | --- | --- |
| `--stock=` | `Notes.cxe` | `Colors.cxe` |
| `--shell=` | `Background.cxe` | `Chooser.cxe` |
| `--files=` | `Files.cxe` | `Folio.cxe` |

CINE F5 validates all three options together, then passes them as separate
arguments to the native desktop for this launch only. This pins the
bytes from a trusted local build. A filename or a title alone cannot
select that role. Missing LLVM skips staging and produces no launch arguments.
If staging fails after LLVM is found, F5 stops with the build error. The next launch cannot pick up old files by accident.

### Optional QEMU modes

For hardware acceleration or a custom app, use the harness from the
terminal. Substitute one of these modes in the [fresh Linux command](../../../README.md#run-cathedral)
as the `--boot` mode.
On Windows, use the example below. All three modes use disposable disks.

| Purpose | Windows | Linux | macOS |
| --- | --- | --- | --- |
| Accelerated desktop | `interactive-hardware` | `interactive-hardware` | Unavailable |
| Preview an app | `interactive-app` | `interactive-app` | `interactive-app` |
| Accelerated preview | `interactive-app-hardware` | `interactive-app-hardware` | Unavailable |

Acceleration requires Windows Hypervisor Platform on x86-64 Windows
(`qemu-system-x86_64 -accel help` should list `whpx`) or access to
`/dev/kvm` on x86-64 Linux. If unavailable, use the software modes.

### Concurrent host tool preparation

The [host tool registry](../../../tools/boot/harness/projects/tools.omg)
takes an exclusive lock on `build/host/<tool>/prepare.lock` before reading
the build stamp. Competing harness commands wait and recheck the completed
artifact. Keep that lock file in place. This coordinates preparation of
each host tool. Use separate output directories for concurrent guest
builds, and avoid changing the compiler, target or sources while using
the tools.

## Verify an external CXE across cold boots

[Build Signal in its own workspace](../packaging/programs.md#build-in-a-separate-workspace).
Keep the project path in `$project`. Run from Cathedral with the harness
and the QEMU, OVMF and toolchain paths set. Use a fresh `build/signal.cxe`.

```sh
cp "$project/build/omega-cxe/signal/program.cxe" build/signal.cxe
build/host/harness/cathedral_harness --boot "$PWD" "$OMEGA_BIN" linux_x86_64 \
  desktop-signal 600000 256 "$QEMU" "$OVMF" "$OMEGA_LIBRARY_ROOT" "$LLVM_BIN"
```

Except for `desktop-signal-named`, the Signal modes stage this file at the Preview path
on a disposable disk without touching `build/preview.cxe` or the saved
interactive volume. The [test](../../../tools/boot/desktop/runner/workloads_signal.omg)
waits for Signal's icon on the second catalogue page, launches it and
checks the initial position. Enter must change both the position and
color and produce a fresh commit record. After close and reclamation
the guest boots again on the same disk, verifies the changed state and
switches back. Both boots check disk guards. Inspect `signal-on.png`
and `signal-off.png` under `build/boot-harness-rs/desktop-signal/`.

### Install Signal by name and launch it

Use the same external `build/signal.cxe` as above. Run

```sh
build/host/harness/cathedral_harness --boot "$PWD" "$OMEGA_BIN" linux_x86_64 \
  desktop-signal-named 600000 256 "$QEMU" "$OVMF" "$OMEGA_LIBRARY_ROOT" "$LLVM_BIN"
```

The [desktop workload](../../../tools/boot/harness/workloads/desktop.omg)
first builds a stock disk without Preview. It then calls the same
[named installer](../../../tools/boot/harness/image/application.omg) as
`--install-app`, with the fresh name `Beacon` and no previous manifest.
Expect `STOCK_SELECTED Beacon`. The launcher still uses Signal's own icon
and title. The user created on the first boot must discover it, launch
it and save On. The same user must reopen On and save Off on the next boot.
Both boots check the disk guards.

### Recover Signal after an interrupted save

Build and stage the original Signal as above. From the Cathedral checkout run

```sh
build/host/harness/cathedral_harness --boot "$PWD" "$OMEGA_BIN" linux_x86_64 \
  desktop-signal-recovery 600000 256 "$QEMU" "$OVMF" "$OMEGA_LIBRARY_ROOT" "$LLVM_BIN"
```

1. Launch Signal, switch it on and let it close. Keep the complete
   `signal-on.raw` snapshot in the mode's output directory.
2. Cold boot, check On and save Off. With QEMU stopped, the
   [torn write fixture](../storage/volume.md#interrupt-one-publication)
   restores the previous final sector of the newest superblock. The
   complete logical contents must now match the On snapshot.
3. Cold boot the damaged disk. Signal must show On, accept the edit,
   commit Off and close.
4. Reopen Off to verify that the retry survived. Save On and close.
   All four boots check the guard regions.

This simulates a specific missing sector after the other writes reached
the disk. It leaves the saved interactive disk alone.

### Copy from Signal to Notes

Build a fresh Signal with clipboard support and stage `build/signal.cxe`
as above. Use the same harness and toolchain.

```sh
build/host/harness/cathedral_harness --boot "$PWD" "$OMEGA_BIN" linux_x86_64 \
  desktop-signal-clipboard 600000 256 "$QEMU" "$OVMF" "$OMEGA_LIBRARY_ROOT" "$LLVM_BIN"
```

On boot one the test turns Signal on, copies the status with F8 then C
and closes Signal. After its slot is reclaimed the test launches Notes,
checks its empty document and pastes with F8 then V. The rendered text
must say `on` with the dirty indicator. F8 then Z must restore the empty
saved state in one step. F8 then Y must restore the unsaved `on` text.
Only F1 saves the result. Boot two toggles Signal back off and requires Notes to reopen
its own saved copy of `on`. Both boots check the disk guards.
The [hosted policy tests](../../../tools/hosted/matrix/bridge/clipboard_checks.omg)
cover denial, expiry, replay, identity changes and malformed messages.

### Grow the volume between boots

Use the same external Signal build as the clipboard test.

```sh
build/host/harness/cathedral_harness --boot "$PWD" "$OMEGA_BIN" linux_x86_64 \
  desktop-signal-grow 600000 256 "$QEMU" "$OVMF" "$OMEGA_LIBRARY_ROOT" "$LLVM_BIN"
```

After the first boot saves both applications' state and checks the two
disk guards, the harness runs [offline growth](../storage/volume.md#grow-an-offline-copy)
on the populated disk and its independent guard reference. It changes the
extent from 32 MiB to 128,983,040 bytes. The second guest must read the
saved Signal state, commit a change, reopen Notes and pass the guard
comparison at the new size. The disk, reference and backups live under
`build/boot-harness-rs/desktop-signal-grow/`.

### Upgrade and roll back Signal

Keep the original `build/signal.cxe`. In the external workspace, change
`panel.color` in `source/signal/signal.omg` from `0x182637` to `0x362544`.
Rebuild with the same `--build-app` command. After a successful build, run

```sh
cp "$project/build/omega-cxe/signal/program.cxe" build/signal-update.cxe
build/host/harness/cathedral_harness --boot "$PWD" "$OMEGA_BIN" linux_x86_64 \
  desktop-signal-update 600000 256 "$QEMU" "$OVMF" "$OMEGA_LIBRARY_ROOT" "$LLVM_BIN"
```

The harness checks both executables before boot. On one disposable disk,
the first release saves On. After an offline install, the updated program
must show On against the purple panel and save Off. Reinstalling the
original program must then show Off against the original blue panel.
The installer uses the last verified `STOCK_SELECTED Preview` manifest
on each replacement. It keeps the user data on the current disk throughout.
Each of the three QEMU processes checks the guard regions on exit.
The updated screenshots are `signal-update-on.png` and `signal-update-off.png`
in `build/boot-harness-rs/desktop-signal-update/`.

### Check the storage permission boundary

Start with the original blue Signal project and save its authorized
`program.cxe` as `build/signal.cxe`. In a copy of that project, leave the
Omega source unchanged and replace `source/signal/process.json` with

```json
{
  "imports": [
    {"contract": 1, "minimum": 1, "maximum": 1, "required": true}
  ],
  "channels": 3,
  "descendants": 0
}
```

Build that project with `--build-app` and save the result as
`build/signal-denied.cxe`. To compare native code hashes directly, make
both builds at the same project path and save the first receipt separately.
Run the following from Cathedral.

```sh
build/host/harness/cathedral_harness --boot "$PWD" "$OMEGA_BIN" linux_x86_64 \
  desktop-signal-denied 600000 256 "$QEMU" "$OVMF" "$OMEGA_LIBRARY_ROOT" "$LLVM_BIN"
```

Signal still asks the broker for storage. Only a reply of `UNAVAILABLE`
to that request produces a centered amber marker. Enter turns it orange
without sending a write. The test checks for a fresh visual response, no
commit between the edit and reclamation, and the original On position
after restoring the authorized package. A successful storage grant, a
generic launch failure and a failed load all fail this test.

### Remove and restore the app

With just the original `build/signal.cxe`, run

```sh
build/host/harness/cathedral_harness --boot "$PWD" "$OMEGA_BIN" linux_x86_64 \
  desktop-signal-remove 600000 256 "$QEMU" "$OVMF" "$OMEGA_LIBRARY_ROOT" "$LLVM_BIN"
```

The first boot saves On. The offline installer retires Preview on that disk.
The second boot checks that Tone is still present and Signal is gone
(`signal-removed.png`). The installer then uses the selected retirement
manifest to restore the executable. The last boot checks that Signal
reopens On and still accepts and saves changes. Each boot checks guards.

## Install a named application

Use [an external build](../packaging/programs.md#build-in-a-separate-workspace)
or an existing trusted CXE. Start with an initialized, offline desktop
disk. Stop QEMU and keep the disk, package and directories under exclusive
control until the command exits. The example uses the saved desktop
created by `interactive-stage`. For a trial, work on a copy of the disk
and its adjacent `.stock` file.

```sh
h="$PWD/build/host/harness/cathedral_harness"
disk="$PWD/build/boot-harness-rs/cathedral-storage.raw"
release="$project/build/omega-cxe/signal/program.cxe"
"$h" --install-app "$PWD" "$OMEGA_BIN" linux_x86_64 "$disk" Lighthouse \
  "$release" - "$OMEGA_LIBRARY_ROOT"
```

Use an unused top-level name. The name identifies the object in storage.
The displayed title and icon come from the package. This command checks
the CXE layout, service declaration and size before invoking the offline
[volume installer](../storage/volume.md#installation-and-upgrades). It does
not establish publisher identity. Guest launch and service checks still apply.

The volume installer also [checks required service versions](../../architecture/distribution/installation.md#checking-a-named-desktop-app)
before selecting the new release. To test this on a disposable desktop
copy, install the original Signal as Lighthouse. Keep its selected
manifest. In the external project change **only** contract 2 to require
`minimum` and `maximum` of 2 and rebuild. Updating with that manifest
must fail and leave the disk byte-identical. Change the same import to
`required: false`, rebuild and retry using the original manifest. This
update should succeed. Roll back with the digest of the optional release
and verify the launcher selects the original package again.

**Keep the digest from `STOCK_SELECTED Lighthouse` only after a successful
exit and verified publication.** Save it with the release files separately
from `$disk.stock`, which belongs to desktop upgrades. Large backups can
accumulate next to the disk. Launch the saved desktop to see the app.

To update, set `previous` to the selected 64-digit manifest digest and
`release` to the absolute path of the new CXE. For a rollback, supply the
older CXE with the *current* digest. Rolling back code retains current data.
The older version must understand that data.

```sh
"$h" --install-app "$PWD" "$OMEGA_BIN" linux_x86_64 "$disk" Lighthouse \
  "$release" "$previous" "$OMEGA_LIBRARY_ROOT"
```

Refresh `previous` from each successful result. If the saved record is
missing or stale, [inspect the offline template](../storage/volume.md#check-the-current-application-manifest)
and confirm which release is installed before replacing it. To remove the shared app, run

```sh
"$h" --install-app "$PWD" "$OMEGA_BIN" linux_x86_64 "$disk" Lighthouse \
  @retire "$previous" "$OMEGA_LIBRARY_ROOT"
```

Use the returned marker digest for reinstallation. See
[retirement](../../architecture/distribution/installation.md#retiring-an-application)
for private copies and retained data. Digests identify content. A rollback
to identical content gives the same manifest again.

## Try an independently built app

[Build one app with `--build-cxe`](../packaging/programs.md#build-a-cathedral-executable)
and copy its `program.cxe` to `build/preview.cxe`. An app such as
[Folio](../../architecture/distribution/apps/folio.md#build-and-run)
already includes its title and icon. For an unlabelled app you can also
[decorate the copy](../packaging/elf-trim.md#build-a-cathedral-image).
The harness checks the app and stages the entire file, including both
display records. A missing or invalid `build/preview.cxe` stops staging.
For a local example copy `build/apps/Colors.cxe` from a
[stock application build](#stock-application-builds) to `build/preview.cxe`. Use one of the [preview modes](#optional-qemu-modes).
For example, on Windows with Omega and QEMU on PATH, run

```powershell
omega build --target windows_x86_64 --build-dir build/host/harness tools/boot/harness/build.omg
build/host/harness/cathedral_harness.exe --boot "$PWD" (Get-Command omega.exe).Source windows_x86_64 interactive-app 120000 256 (Get-Command qemu-system-x86_64.exe).Source -
```

Create a user and enter that workspace. Use the arrow at
the right edge of the last app tile to page through the catalogue. Open
the app's title on the second page, next to Tone. For Colors, click inside
the app before pressing Enter to toggle its background. Pressing Enter
with the launcher focused can open a second instance.
Replace the file between runs to try a different program.

### Replace just the app

After a full preview run, close QEMU. Replace `build/preview.cxe`
and run the same mode with `reuse-preview` in the compiler position as
shown below. This skips Omega and LLVM. For example, try
`build/apps/Notes.cxe` after Colors. Open the second-page Notes tile,
focus the editor, type a note, press F1, close just the app
and reopen it. The note lasts until the end of that guest session.

Each full preview build records its installation plan in
`build/boot-harness-rs/<mode>/preview-plan.tsv` after building the disk.
The first line must be `CXE\t1` with a tab separator. Rebuild the preview
if the plan is out of date. The replacement launch reuses the plan, EFI
image, bundle, numbered programs and host tools. It validates the app on
every run. The first replacement installs a fresh guarded volume.
The [disk check](../../../tools/boot/harness/image/preview_disk.omg) records BLAKE3 digests of
the installation inputs and the finished disk. A later launch checks
the plan, staged app, numbered programs and whole disk before
reusing it. A changed input, damaged disk or missing record triggers a
fresh install. An invalid app stops the launch.

QEMU writes to a temporary overlay. The base disk stays clean after closing
the guest. Neither path updates `guest.raw`, the saved desktop disk or
the native workspace. Run the full launch after changing the OS, profile,
labels or tools. This check detects changes within a trusted build
directory. It skips source freshness checks and cannot authenticate a
download. Close a running guest before restarting it.

From the command line, pass `reuse-preview` in the compiler position of
`--boot` for one of the four preview modes. For example, on Windows with
QEMU on PATH and automatic firmware discovery, run

```powershell
build/host/harness/cathedral_harness.exe --boot "$PWD" reuse-preview windows_x86_64 interactive-app 120000 256 (Get-Command qemu-system-x86_64.exe).Source -
```

### Guest admission

Only the preview modes of the boot harness read that file. The installer
preserves a CXE byte for byte and assigns a display title to a trimmed ELF.
It installs the app under `Preview` in the user template. The
guest's ordinary Matrix and kernel admission paths handle the executable
and its declared imports. An app must support the services of the stock
desktop. A missing or untrimmable file stops staging. A guest can still
refuse a structurally valid executable or an unsatisfied service request.

This tests an installed app in the full QEMU guest. In the
[native Windows inspector](../desktop/overview.md#inspect-a-running-workspace-or-a-local-program)
F6 then F7 loads the same file as data and reports its memory layout.
F5 in the inspector explicitly starts the [interpreted preview](../desktop/overview.md#run-an-independent-program).
Use F5 for Interaction without storage or F9 to offer a private in-memory
store as well. Try Notes for typing or Background for paint. Colors
requires storage, so use F9 or the full guest for it.

## Choosing a test

Use `--hosted` to run the shipping app or kernel code
with controlled inputs. Use `--boot` to test installed programs. A parent
can supply services and run [several cases in one boot](../../architecture/distribution/labs/tasks.md#one-boot-for-several-scenarios).
Each child still gets its own [kernel-issued gate](../../spec/execution/components_and_matrices.md#native-gate-issuance-and-hosted-execution).

| What changed | Start with | What the next check adds |
| --- | --- | --- |
| App decisions or rendering commands | Hosted `policy` | `omega-apps-test` runs ten cases across Colors, Notes and Background with native startup, IPC and cleanup. |
| Queue, wake, deadline or endpoint transfer | Hosted `session` | `ipc-test` exercises installed tasks, channels, endpoint transfer and admission. |
| Colors or Notes save, lost reply or owner query | Hosted `colors` or `notes` | `omega-apps-test` checks installed retries. [`desktop-colors`](#comparing-colors-with-the-desktop) and `notes-recovery-test` check pixels and persistence across reboots. |
| Picker rows, continuation or launch requests | Hosted `chooser` | `omega-chooser-test` runs six installed cases with the same catalogue inputs. |
| Parent grants, replacement or cancellation | Boot `omega-matrix-upstream-test` | Compare `omega-matrix-test` with the independent Matrix as the top-level program. |
| Firmware, initial grants or kernel startup | Boot `smoke` | Boot the affected profile from scratch for its actual handoff and grants. Use hardware for claims about a particular board or device. |

For a Notes edit, start with the first command below. Run the second for
changes to process behavior or the shared runtime. Run the third for
display, provider replacement or recovery from disk. Keep the log and
exit status of each run. Changes to the ABI or boot profile also need
the affected guest tests.

Set `OMEGA_BIN` and `QEMU` to absolute executable paths. Supply `OVMF`,
`OMEGA_LIBRARY_ROOT` and `LLVM_BIN` if the defaults do not find your tools.

```sh
build/host/harness/cathedral_harness --hosted "$PWD" "$OMEGA_BIN" notes cached "${OMEGA_LIBRARY_ROOT:--}"
build/host/harness/cathedral_harness --boot "$PWD" "$OMEGA_BIN" linux_x86_64 omega-apps-test 240000 256 "$QEMU" "${OVMF:--}" "${OMEGA_LIBRARY_ROOT:--}" "${LLVM_BIN:-}"
build/host/harness/cathedral_harness --boot "$PWD" "$OMEGA_BIN" linux_x86_64 notes-recovery-test 240000 256 "$QEMU" "${OVMF:--}" "${OMEGA_LIBRARY_ROOT:--}" "${LLVM_BIN:-}"
```

Use [`both`](#choosing-a-hosted-check) to run the same assertions in Psi
and native Omega. For repeated checks, [`all cached`](#reusing-a-hosted-build)
verifies the builds and reruns all five suites. See the [measurements](../hosted/measurements.md)
for the costs of compilation, staging and guest execution.

### Choosing a hosted check

Give `--hosted` the absolute repository and compiler paths, a suite, and
`psi`, `native`, `cached` or `both`. The optional last two arguments are
the library root (`-` for the sibling checkout) and host target. The target
defaults to `linux_x86_64`. Use `- windows_x86_64` or `- macos_arm64` on
those hosts.

For both Psi and native builds, the harness gives the compiler the library
root, executable search path and package cache base. The
[resolver](../../../tools/boot/harness/projects/resolver.omg) honors
`OMEGA_CACHE_DIR` first. Use an absolute path. For a default location
on Linux it uses `XDG_CACHE_HOME` or `$HOME/.cache`. The hosted native
program runs with an empty environment.

| Suite | Coverage |
| --- | --- |
| [policy](../hosted/policy.md) | App decisions including rejected and uncertain Colors writes |
| [session](../hosted/session.md) | Kernel waits, deadlines, channel closure and endpoint transfer |
| [colors](../hosted/colors.md) | Process driver, storage, owner queries and display submissions |
| [notes](../hosted/notes.md) | Short note recovery and nested Matrix close decisions |
| [chooser](../hosted/chooser.md) | Picker acquisition, catalogue validation, continuation, selection and launch receipt |
| `all` | The five suites above in order, stopping on the first failure |

```sh
build/host/harness/cathedral_harness --hosted "$PWD" "$OMEGA_BIN" colors both
build/host/replay/colors/cathedral_hosted_colors
```

The first command runs the assertions in Psi, then builds and runs them
natively. The second runs the last native build again without checking the
sources. The harness prints the suite directory and leaves child output
visible. Save stdout and stderr together to associate the times with each
suite. `psi_ms` includes compilation and interpretation. `native_build_ms`
measures compilation. `native_run_us` includes starting the child and waiting
for it to exit. Only count a successful command. The same assertions run
on each backend. The harness does not compare console output or boot a guest.

### Reusing a hosted build

Use `cached` for repeated native checks in a trusted local checkout.
Every invocation runs the assertions. Only compilation can be skipped.

```sh
build/host/harness/cathedral_harness --hosted "$PWD" "$OMEGA_BIN" colors cached
build/host/harness/cathedral_harness --hosted "$PWD" "$OMEGA_BIN" all cached
```

The first run builds the measurement tools if needed, compiles the test and
writes a record beside the executable. On a hit, look for
`hosted: verified native build`. Each suite has its own record.
`native_check_ms` covers tool preparation, input checks and verification
of any saved executable. A miss also reports `native_build_ms` and
`native_record_ms`. The latter includes checking inputs again. A failed
initial measurement forces a build. A failed build stops the run.

For `all cached`, the harness hashes the compiler when checking the first
suite and checks it again before reporting success. Every suite still
checks its packages, helpers, bundled library and executable. A miss checks
the compiler again before rebuilding and measures the inputs after the
build before publishing a record. If the compiler changes or disappears
at a recheck, the command fails even if individual suites printed PASS.
Use the command exit status and keep `compiler_recheck_ms` in timing
comparisons. A single-suite hit reads the compiler once.

The first cached run after the change rebuilds each requested suite.
The new `linux_x86_64.v2.inputs` records keep the compiler path and content
digests separate from the local package list. See the
[five-suite measurements](../hosted/measurements.md#checking-the-compiler-across-five-suites).

The [cache](../../../tools/boot/harness/projects/hosted_cache.omg) uses the same
[content records](../../../tools/boot/harness/projects/build_record.omg) as the kernel image.
It covers the current suites' local Omega packages under `source/` and
`tools/`, the compiler and measuring executables, the bundled Omega
sources, `packages.tsv` and the test binary. The packager follows literal
`location:` paths in `build.omg` and the
[second manifest](../packaging/programs.md#build-identity-and-release-files)
of a two-stage build. Use a fresh `native` or `both` run for
new dependency mechanisms or changes to the external toolchain or host
environment. Keep one writer per output directory. Keep the compiler
fixed during a run. A change reversed between measurements can go
undetected. Local build records provide no assurance against malicious
changes to the checkout.

### Comparing Colors with the desktop

Capture one [hosted Colors](../hosted/colors.md) run and one
`desktop-colors` run from the same revision. On Linux x86-64, for example,
use these commands from the repository root with the usual compiler,
QEMU and firmware paths.

```sh
build/host/harness/cathedral_harness --hosted "$PWD" "$OMEGA_BIN" colors cached "${OMEGA_LIBRARY_ROOT:--}" >build/colors-host.log 2>&1
build/host/harness/cathedral_harness --boot "$PWD" "$OMEGA_BIN" linux_x86_64 desktop-colors 240000 256 "$QEMU" "${OVMF:--}" "${OMEGA_LIBRARY_ROOT:--}" "${LLVM_BIN:-}" >build/colors-guest.log 2>&1
build/host/harness/cathedral_harness --compare-colors build/colors-host.log build/colors-guest.log
```

Check each command's exit status. The [comparison](../../../tools/boot/harness/workloads/colors.omg)
works on failed runs too. It only compares the shared trace, so a match
cannot establish a clean exit, a successful reboot or intact disk guards.
Keep each log below 128 KiB. Choose `psi`, `native` or `cached` for the
host. A `both` log contains two runs and is rejected as ambiguous.

The host records the submitted background at (13, 18). The guest checks
the same pixel on QEMU's virtual display. After the first
boot sets up the disk, the second must open amber (`d18b35`), turn blue
(`315ca8`) on Enter and reopen blue. The third boot independently checks
that blue survived. Only the second boot emits `COLORS_GUEST` lines.

If the guest opens blue, the runner stops before sending Enter. If a
transition times out, it reports the failing operation, row and observed
pixel and saves `display.png`. Compare the logs before rerunning. For
example, withholding Enter leaves the guest amber and reports

```text
Colors first difference at toggle  host=315ca8  guest=d18b35  expected=315ca8
```

`missing` means the run stopped before that observation. `invalid`
indicates malformed, repeated, out-of-order or wrong-side trace data.
Unrelated output can appear between observations.

### Reading boot times

See the [host and guest comparison](../hosted/measurements.md) for example
runs, input identities and the effect of speeding up receipt hashing.

Save stderr with the run log. Every `boot` timing line uses a monotonic
clock. The harness reports `host_tools_ms` for the kernel builder and QEMU
runner, `kernel_image_ms` for checking or building the EFI image and
`esp_and_profile_ms` for staging the ESP, programs and disk. Cold runs
include compilation in the phase that requests the artifact. A warm run
still checks the inputs.

If a profile fails during staging, stderr includes the planner's reason,
the failed step and the profile path. Use the same [planner](../../../tools/boot/image/budgets/main.omg)
to check a profile without booting. From the Cathedral root after the first
harness build of the staging tools, run both steps in order.

```sh
build/host/resource-budgets/cathedral_resource_budgets --plan-startup tools/boot/profiles/omega-chooser.json
build/host/resource-budgets/cathedral_resource_budgets --plan-entries tools/boot/profiles/omega-chooser.json
```

[Startup](../../../tools/boot/image/budgets/profile/startup.omg) checks the
budgets, including the combined seven-grant limit for catalogue executables
and [static launches](../../../tools/boot/image/budgets/profile/launch.omg).
[Entry planning](../../../tools/boot/image/budgets/profile/entries.omg) resolves
package directories. An executable entry must end with `/main.omg`.

For installation issues, trace [stored programs](../../../tools/boot/image/budgets/profile/programs.omg)
and [realm paths](../../../tools/boot/image/budgets/profile/realm.omg).
All four planners use the same [output writer](../../../tools/boot/image/budgets/profile/output.omg)
to produce the tab-separated records read by the image builder.

For `smoke`, `launch_to_marker_ms` measures spawning the guest through the
successful serial check. For QMP tests each boot emits three measurements.
`launch_to_qmp_ms` covers process launch and QMP connection,
`qmp_to_marker_ms` ends when the runner observes the serial ready marker,
and `scenario_and_shutdown_ms` includes exercising and closing the guest.
Keep all three sets for `desktop-colors` in order. They describe fixture
setup, toggle and reopen, then cold verification. The last boot overwrites
`boot-timing.json`. The log retains each observation.

Time the outer command too. Mode-specific tool checks, reporting and final
disk verification can fall outside these intervals. Reject failed runs
from a timing sample and retain their diagnostics. The serial, pixel and
disk assertions still determine success.

Supported `--boot` modes: `build-only`, `smoke`, `minimal`, `interactive`, `interactive-stage`, `interactive-fresh`, `interactive-fresh-stage`, `interactive-app`, `interactive-app-stage`, `interactive-hardware`, `interactive-hardware-stage`, `volume-test`, `virtio-volume-test`, `database-test`, `objects-test`, `objects-retention-test`, `batch-test`, `deletion-test`, `watch-test`, `cursor-test`, `drawing-test`, `audio-test`, `budget-test`, `shared-ipc-test`, `edu-window-test`, `suspension-test`, `bootstrap-test`, `omega-apps-test`, `omega-chooser-test`, `omega-matrix-test`, `omega-matrix-upstream-test`, `database-recovery-test`, `notes-test`, `notes-recovery-test`, `update-test`, `ipc-test`, `uart-test`, `admission-test`, `matrix-test`, `matrix-storage-test`, `compositor-test`, `pointer-test`, `session-test`, `matrix-desktop-test`, `matrix-database-test`, `omega-desktop`, `desktop`, `desktop-audio`, `desktop-lock`, `desktop-live-recovery`, `desktop-colors`, `desktop-settings`, `desktop-hierarchy`, `desktop-startup`, `desktop-lifecycle`, `desktop-launcher-recovery`, `desktop-management`, `desktop-provider-startup`, `desktop-provider-live`, `desktop-provider-live-offline`, `desktop-provider-live-nested`, `desktop-bootstrap`, `desktop-bootstrap-display`, `desktop-bootstrap-input`, `desktop-bootstrap-root`, `desktop-omega-ui`, `desktop-signal`, `desktop-signal-named`, `desktop-signal-recovery`, `desktop-signal-clipboard`, `desktop-signal-grow`, `desktop-signal-update`, `desktop-signal-denied`, `desktop-signal-remove`, `desktop-files`, `desktop-split`, `desktop-split-deep`, `desktop-nested`, `desktop-latency`, `desktop-storage-latency`, `desktop-soak`, `desktop-storage-capacity`, `desktop-service-imports`, and `desktop-service-imports-incompatible`.

The `matrix-desktop-test` profile installs the nested Matrix and Colors probe in storage and runs a fresh boot followed by a cold boot on the same disk. `matrix-desktop-pressure-test` installs the spinner under the same nested Matrix and checks focus and scanout under its CPU ceiling. During provider loss, the [recovery probe](../../../source/distribution/desktop/lab/desktop/probes/providers.omg) submits each toggle once and [checks the durable result](../../../source/distribution/desktop/lab/desktop/probes/saves.omg) before checking the pixels. A timed-out health read can be repeated safely. Repeating the toggle would undo the change. `matrix-database-test` checks both private data roots against the seeded image. `database-recovery-test` injects provider stalls and lost replies in the guest.

Individual native pure-Omega engines live beside `harness/`:
[omega-kernel](../../../tools/boot/image/kernel/build.omg), [qemu-runner](../../../tools/boot/qemu/build.omg),
[desktop-runner](../../../tools/boot/desktop/runner/build.omg), [desktop-composition](../../../tools/boot/desktop/composition/build.omg),
[desktop-timing](../../../tools/boot/timing/desktop/build.omg), [desktop-soak](../../../tools/boot/desktop/soak/build.omg),
[bundle-v2](../../../tools/boot/image/bundle/build.omg), [disk-image](../../../tools/boot/image/disk/build.omg),
[artifact-capture](../../../tools/boot/image/artifacts/build.omg), [elf-limits](../../../tools/boot/image/elf-limits/build.omg),
[probe-programs](../../../tools/boot/image/probes/build.omg), [resource-budgets](../../../tools/boot/image/budgets/build.omg),
and [timing-report](../../../tools/boot/timing/serial/build.omg).

Click **NEW USER** to create a user, click its avatar to enter, then click **Notes**, **Colors**, or **Split** and click the app to focus it. Notes: type, F1 save/check, F2 reload. Colors: Enter changes color. Both apps have an **X** button (Notes asks Save / Discard / Cancel for unsaved drafts, or Discard / Cancel without storage). Entering a user replaces the boot picker with the full display and bottom taskbar; restart QEMU to switch users. The picker lists users horizontally; the user's launcher shows app tiles. Default QEMU input uses an absolute virtual mouse with PS/2 fallback. The taskbar's SETTINGS saves bar height and outer spacing and applies them immediately without closing apps; Cancel discards local edits, and SAVED; RESTART means live apply failed after commit (retry Save or restart). Build logs and serial output appear in the integrated terminal; close QEMU or press Ctrl+C to stop.

Close any running QEMU before starting F5. The harness holds
`cathedral-storage.raw.lock` beside the saved disk during `interactive` and
`interactive-stage`. `--install-app` takes the same lock. A guest launched
by `interactive` keeps it for the entire run and also holds the volume
tool's [writer lock](../storage/volume.md#volume-maintenance).
`interactive-stage` releases both locks before returning. QEMU started
manually from `qemu.args` runs outside this protection. Keep the lock files
in place and use the same disk path for every operation. Alternate paths
and other tools may bypass this coordination.

The saved desktop stores state in `build/boot-harness-rs/cathedral-storage.raw`, creating it on first launch and never reformatting automatically. The logical root quota is 8 MiB, including installed code and nested snapshots. Keep the [stock receipt](../../architecture/distribution/installation.md#named-realm-programs) `cathedral-storage.raw.stock` with the disk. A missing or incomplete receipt stops the update. Changed installs write a `.before-compact-<digest>.raw` backup first. Profile `realm_programs` entries install under each stock user as a program, `folder`, `matrix_config`, or `copy` of an earlier subtree (enumerated before writing so prebuilt nested desktops can copy inside themselves five levels deep). Builds print each packaged program's share of the 2 MiB object cap and reject oversized binaries before install. Updates run on a larger private scratch disk, compact, verify extent bounds and cold-compare before updating the saved disk. Errors leave the original disk intact before replacement. A repeat install can still compact the volume and create a backup when it reports zero updated root programs. Quota checks run after all replacements so mixed generations never pass, and pressure collection keeps live data and pins.

Full-image replacement is offline maintenance, not a power-loss-atomic commit. Errors attempt rollback; an interruption mid-copy requires restoring the content-named backup. Extent and root caps remain lab limits, and maintenance errors abort without formatting.

If installation rejects an older saved disk, choose **Fresh install**
to boot independently while keeping the saved image for recovery.

## Desktop and recovery suites

- `cathedral-harness --boot ... desktop` tests the default image with physical input, repeated launches, draft checks, cold-boot persistence, and host `volume-cli verify-desktop` on a disposable disk. See [Distribution navigation](../../architecture/distribution/index.md#desktop-composition).
- `cathedral-harness --boot ... omega-desktop` composes and runs the desktop with the [standalone Omega stock matrix](../../architecture/distribution/workspace.md#matrix-process) as root and user template under `shell`, checking startup, user creation/login, self-configuration, Colors launch/paint/checker image through both matrices, QMP cursor tracking, focus click, and Enter color save.
- `cathedral-harness --boot ... interactive-stage` emits NUL-delimited `qemu.args` in the mode directory. This prepares files for a manual launch and exits without running the guest. Use `interactive` to keep the disk locked during the run.
- `cathedral-harness --boot ... desktop-audio` boots the ordinary F5 profile, creates a user and launches Tone through the chooser. The runner requests exclusive playback, checks the status color through mute and unmute, releases the request, clicks Tone’s stop button and checks that its process returns successfully. It records five AC97 WAV files for open, mute, unmute, close and reopen, and checks for the 375 Hz stereo pattern in the three playing phases. In each playing capture at least a quarter of the frames must sustain that cadence. Each quiet phase must contain at least 4,096 frames, lack the tone and have no more than 1% of frames at or above 32 PCM counts on either channel.
- `cathedral-harness --boot ... desktop-lock` runs two cold boots on the ordinary F5 profile exercising [session locking](../../spec/human_surface/compositor_and_seat.md#session-locking) across both execution policies: signs in via the ordinary picker, opens Notes, types an unsaved draft (`keep`), checks a short OS press, opens protected recovery with a left OS hold and cancels sign out, locks with `F9` (interactive seat gating without suspension) and `F10` (interactive seat gating + kernel `TASK_SUSPEND`/`TASK_RESUME` subtree suspension), verifies the protected outer `SESSION LOCKED`/`UNLOCK` screen in slot 0 hides Notes pixels, absorbs credential/probe input (`bad`/`xyz`/`F1` and clicks over Notes) without leaking to slot 1 or allowing child `SLOT_SUSPEND`/`SEAT_LOCK` access, unlocks via both `Enter` and pointer click on `UNLOCK`, confirms exact unsaved draft retention, edits and saves (`keep ok`) through existing storage grants without redistribution, confirms sign out from right OS recovery, verifies persistence across cold reboot, and checks `volume-cli verify-guards`.
- `cathedral-harness --boot ... desktop-live-recovery` runs five QEMU boots. It replaces physical input and the display compositor independently while Notes holds a draft, saves, and checks persistence after each cold boot. The final case checks [live update notices](../../architecture/distribution/session.md#live-update-notices) by observing a failed submission to an empty slot and a separate deferral from the editor. It suspends the entire user subtree before the OS hold, exercises recovery and dismisses the confirmation by pointer while the user cannot respond. It then kills the user session with Tone and Notes open. It checks the display and input reconnection markers, the account and warning at sign-in, and a fresh Notes draft. AC97 recordings check for Tone before the crash, silence at sign-in and playback after re-entry. A second failure must show the protected restart screen. Each case verifies the disk guards.
- `cathedral-harness --boot ... desktop-colors` establishes a 1-user desktop disk on the ordinary F5 profile (saving amber `d18b35`) and runs two cold boots via `qemu-runner --run-colors-test`: toggles Colors back from amber (`d18b35`) to blue (`315ca8`), verifies clean close/reopen persistence, confirms saved blue survives cold reboot, and checks `volume-cli verify-guards`.
- `cathedral-harness --boot ... desktop-settings` runs three cold boots on the ordinary F5 profile via `qemu-runner --run-settings-test`: creates User 1, verifies SETTINGS Cancel and live Save (`bar=96`, `margin=24`) without closing Colors, verifies dirty Notes drafts survive two live layout resizes and UNSAVED NOTE close protection, verifies cold-boot persistence for User 1, creates User 2 verifying per-user default isolation (`bar=80`, `margin=8`), and checks `volume-cli verify-guards`.
- `cathedral-harness --boot ... desktop-hierarchy` establishes a 1-user desktop disk and verifies two realm-hierarchy mutations via `volume-cli configure-fixture` and `qemu-runner --run-hierarchy-test` (`renamed`: renames `Desktop` → `Workspace`, updates `Matrix` config to `./Workspace`, adds a `Fake.exe` `text/plain` object and verifies Colors works while `Fake.exe` does not occupy a launcher tile; `missing`: configures `./Missing` and verifies `user-start-refused` restores the user picker without panicking), checking `volume-cli verify-guards` after both boots.
- `cathedral-harness --boot ... uart-test` runs the leased COM2 loopback driver in ring 3. Its supervisor verifies normal release, a driver fault, cancellation during an IRQ wait and fresh authority across five launches.
- `cathedral-harness --boot ... desktop-startup` runs three cold boots on the ordinary F5 profile via `volume-cli startup-path-fixture` / `failure-fixture` and `qemu-runner --run-startup-test` (`missing-login`, `missing-users`, and `bad-login`), verifying the visible `SIGN-IN UNAVAILABLE` / `TRY AGAIN` recovery screen, three explicit pointer/keyboard retries without unsolicited retry loops or panics, `volume-cli verify-unchanged` on every boot, and `volume-cli verify-guards`.
- `cathedral-harness --boot ... desktop-lifecycle` establishes a 1-user desktop disk, builds pure-Omega fault probes (`notes/probes/startup-fault`, `notes/probes/admitted-fault`, `matrix/probes/startup-fault`), and verifies all four fault-containment scenarios via `volume-cli failure-fixture`, `qemu-runner --run-lifecycle-test`, and `volume-cli verify-guards` (`bad-program`, `early-fault`, `app-fault`, and `user-fault`: repeated admission refusals, startup/post-admission app panics leaving the launcher usable for Colors saves, and user-startup death restoring the picker).
- `cathedral-harness --boot ... desktop-launcher-recovery` establishes a 1-user desktop disk, builds pure-Omega chooser probes (`chooser/probes/recovery`, `chooser/probes/launcher-startup-fault`), and verifies configured launcher recovery across `recover` (2 cold boots: launcher crash while Notes holds an unsaved draft, automatic recovery, draft save, and cold persistence), `clean` (clean launcher exit), and `startup` (launcher startup crash with fallback recovery), checking `volume-cli verify-guards` after every scenario.
- `cathedral-harness --boot ... desktop-management` establishes a 1-user desktop disk, builds pure-Omega `notes/probes/management` and `chooser/probes/recovery`, and verifies hung-app termination through the F5 taskbar launcher across both `original` (2 cold boots) and `recovered` (2 cold boots: post-launcher-recovery management authority, both Cancel actions, stale/ungranted refusal, replacement apps, cold persistence, and `volume-cli verify-guards`).
- `cathedral-harness --boot ... desktop-provider-startup` establishes a 1-user desktop disk on the ordinary F5 profile and verifies all six storage-provider startup failure/recovery modes via `qemu-runner --run-provider-startup-test` (`bad-volume`, `crash-once`, `bad-ready-once`, `bad-setup-once`, `stall-once`, and `repeat-crash`), repacking `BUNDLE.BIN` with pure-Omega `shell/probes/storage-startup-*` and `storage/native-probes`, confirming `volume-cli compare-exact` on pre-open failures (`bad-volume`, `repeat-crash`) and `volume-cli verify-guards` on recovered boots.
- `cathedral-harness --boot ... desktop-provider-live`, `desktop-provider-live-offline`, and `desktop-provider-live-nested` establish a 1-user desktop disk on the ordinary F5 profile and verify all six live storage-provider failure/reconciliation modes across 2 cold boots per mode via `qemu-runner --run-provider-live-test` (`desktop-provider-live`: `precommit`, `postcommit`; `desktop-provider-live-offline`: `exhausted`, `readiness-stall`; `desktop-provider-live-nested`: `nested`, `deep`), repacking `BUNDLE.BIN` with pure-Omega `shell/probes/storage-live-*` and `storage/native-probes`, confirming draft retention, close protection, cold persistence, and `volume-cli verify-guards`.
- `cathedral-harness --boot ... desktop-bootstrap` (plus per-stage `desktop-bootstrap-display`, `desktop-bootstrap-input`, and `desktop-bootstrap-root`) establishes a 1-user desktop disk on the ordinary F5 profile and verifies bootstrap rollback, bounded retry, resource reclamation, and terminal diagnostics via `qemu-runner --run-bootstrap-test` (`desktop-bootstrap`: 6 cross-stage cases covering `display`, `input`, and `root` across all 5 failure modes and both `once` recovery and `repeat` exhaustion; per-stage modes cover all 10 cases for each stage = 30 total), checking `volume-cli compare-exact` on persistent failures and `volume-cli verify-guards` on recovered boots.
- `cathedral-harness --boot ... desktop-omega-ui` exercises the installed Omega UI application (`native-trace`), then runs a [stock upgrade](../../architecture/distribution/installation.md#activation). On reboot the old Omega UI tile opens Notes. A privately changed Tone tile still opens the traced UI, including text entry and relaunch, despite a Colors update for its stock copy.

The [desktop runner](../../../tools/boot/harness/workloads/desktop.omg) checks both disk guards after each successful boot with a disk. The baseline is the freshly formatted image, before installation. Each check precedes the next fixture change, upgrade or reboot.

- [`cathedral-harness --boot ... desktop-files`](../../../tools/boot/desktop/runner/workloads_files.omg) uses the interactive CXEs. It opens Files through Apps, creates a folder and a document at `memo/memo`, checks the path in the owner bar, opens it in Folio and verifies that declining a save preserves the draft. It approves a second save and checks the text after a cold boot.
  The [test image](../../../tools/boot/harness/image/bundle.omg) also places a copy of Notes under `Applications/Scratch` in the outer template. Its executable still has the title `NOTES`. Files must find it by object name and start it as a sibling. In a nested Matrix, **F** in Apps opens the local Files role. The same search must return no matches there. The test launches the child's own Notes and checks that the two drafts survive separately. The [Matrix](../../architecture/distribution/workspace.md#files-and-named-documents-in-the-installed-matrix) resolves each object in its own scope.
- `cathedral-harness --boot ... desktop-split` and `desktop-split-deep` exercise the independent **Split** matrix (two persistent Notes instances with separate realms, dirty-close, live resize, repeated subtree reclamation, and cold reboot).
- `cathedral-harness --boot ... desktop-nested` exercises recursive nested desktops (depth 3, protected close, saved Notes/Colors, repeated subtree reclamation, and isolation across cold reboot).
- `cathedral-harness --boot ... desktop-service-imports` and `desktop-service-imports-incompatible` patch `CTHIMP03` on Notes to verify scoped service acquisition (`undeclared` / `incompatible` storage refusal while Colors retains its own binding).
- `cathedral-harness --boot ... desktop-storage-capacity` creates a user and saves a note, then fills the disk with live records using `volume-cli capacity-fixture`. On each of two further cold boots it checks that failed saves preserve the draft, opens a second Notes instance through Apps to read the committed value, and reloads the original. The pinned tile would only focus the current instance. `volume-cli verify-unchanged` compares the result with the full fixture.
- `cathedral-harness --boot ... desktop-storage-latency` runs the recursive latency workload with storage tracing enabled in the provider and stock matrices. The fresh trace is saved as `first-boot-serial.log` and the cold trace as `serial.log`, alongside both per-step timing JSON reports in `build/boot-harness-rs/desktop-storage-latency/`.
- `cathedral-harness --boot ... desktop-latency` and `desktop-soak` run recursive latency and multi-cycle soak workloads with `desktop-timing` / `desktop-soak` summary reports. Only the soak profile selects the [boot Matrix accounting probe](../../../source/distribution/matrix/boot/probes/soak/build.omg). It samples private pages, reader pages, physical frames and available slots for the supervisor's `shell-account` records.
- The [QEMU runner](../../../tools/boot/qemu/main.omg) separates command selection, suite selection and offline verification. Start with `dispatch_suite` for a QMP workload. Each argument parser selects a `CaptureMode`. At the ready marker, `dispatch_ready` starts either the relay or the verifier chosen in `run_suite_mode`. When adding a suite, add an explicit case there and use the same mode in its parser.
- All twelve specialized QMP suites inside [qemu-runner](../../../tools/boot/qemu/build.omg) (`--run-colors-test`, `--run-hierarchy-test`, `--run-startup-test`, `--run-bootstrap-test`, `--run-matrix-db-test`, `--run-notes-db-test`, `--run-lifecycle-test`, `--run-provider-startup-test`, `--run-settings-test`, `--run-provider-live-test`, `--run-launcher-recovery-test`, and `--run-management-test`) are wired directly into `cathedral-harness --boot` (`desktop-colors`, `desktop-hierarchy`, `desktop-startup`, `desktop-bootstrap*`, `matrix-database-test`, `notes-test`/`notes-recovery-test`, `desktop-lifecycle`, `desktop-provider-startup`, `desktop-settings`, `desktop-provider-live*`, `desktop-launcher-recovery`, and `desktop-management`).

## Storage, matrix, compositor, and kernel lab suites

- `omega-apps-test` runs the [installed app scenarios](../../architecture/distribution/labs/apps.md#installed-app-scenarios)
  in one guest with controlled providers. The runner requires the Colors,
  Notes and Background pass lines in order and a clean supervisor exit.
  Diagnostic lines may appear between app results.
- `omega-chooser-test` runs six [installed picker scenarios](../../architecture/distribution/labs/apps.md#chooser-catalogue)
  in a separate guest. It checks one launch from a paginated catalogue,
  refusal of five malformed pages, owner replies and image transfers.

- `cathedral-harness --boot ... smoke`: verifies the UEFI boot path, persistent W^X enforcement, hardware timer wakes, and Ring-3 syscall/fault containment ([kernel architecture guide](../../architecture/kernel/machines.md#machine-mechanisms)).
- `cathedral-harness --boot ... minimal`: boots [profiles/minimal.json](../../../tools/boot/profiles/minimal.json) running a bare separately compiled Omega `hello` user ELF.
- `cathedral-harness --boot ... virtio-volume-test` repeats the three volume boots on a modern-only VirtIO block disk. [The profile](../../../tools/boot/profiles/virtio-volume.json) gives the child the [block lease](../../architecture/platform/drivers.md#modern-virtio-block) and no ATA grant. The guest checks denial for the supervisor and for stale handles after release.
- `cathedral-harness --boot ... volume-test`: runs [profiles/volume.json](../../../tools/boot/profiles/volume.json) across three cold boots on a 4 MiB guarded lab volume (`flushed` → `reopened` with corrupted header copy 0 → `refused` with both header copies corrupted), verifying bit-for-bit `volume-cli compare-exact` after every boot, `verify-guards`, and `volume-cli open`.
- `cathedral-harness --boot ... database-test`: runs [profiles/database.json](../../../tools/boot/profiles/database.json) on a 4 MiB guarded CoW volume across two abrupt cold boots (explicit heap funding, exhaustion/fault reclamation, live commit, QEMU kill, cold recovery, and `volume-cli verify-guest`).
- `cathedral-harness --boot ... objects-test` and `objects-retention-test`: run [profiles/objects.json](../../../tools/boot/profiles/objects.json) / [profiles/objects-retention.json](../../../tools/boot/profiles/objects-retention.json) on a 32 MiB guarded CoW volume across abrupt cold boots with `volume-cli verify-objects` / `verify-retention`.
- `cathedral-harness --boot ... batch-test`: runs [profiles/batch.json](../../../tools/boot/profiles/batch.json) across three cold boots on a 32 MiB guarded CoW volume exercising explicit atomic storage batches (`BATCH` / `BATCH_STATUS`), N-prerequisite / M-mutation atomicity, scope isolation, FaultGate crash-before-commit and lost-reply recovery, BLAKE3 digest reconciliation, and `volume-cli verify-guards`.
- `cathedral-harness --boot ... deletion-test`: runs [profiles/deletion.json](../../../tools/boot/profiles/deletion.json) across three cold boots on a 32 MiB guarded CoW volume exercising policy-aware reference deletion (`DELETE` / `DELETE_STATUS`), pre-mutation `UNSUPPORTED_POLICY` refusal on unencrypted objects, retained-pin `BUSY` protection, ordinary vs no-history vs per-reference cryptographic erasure (`CREATE_FLAG_CRYPTO_ERASABLE`, BLAKE3-CTR encryption at rest, independent re-keyed `COPY`, atomic `KIND_REF_KEY` destruction, post-commit dual-superblock mirroring & unallocated-page zeroization), mandatory deletion audit, scope isolation, FaultGate crash-before-commit and lost-reply recovery, `volume-cli verify-guards`, and offline 32 MiB forensic `volume-cli verify-erasure`.
- `cathedral-harness --boot ... watch-test`: runs [profiles/watch.json](../../../tools/boot/profiles/watch.json) across three cold boots on a 32 MiB guarded CoW volume exercising object-rooted live watches (`WATCH_OPEN` / `WATCH_POLL` / `WATCH_ACK`), before/after `REPARENT` matching and parent scrubbing, live overflow + `RESYNC`, atomic `BATCH` commit grouping, durable subscriptions, cold-recovered mandatory always-on audit (`WATCH_POLICY`) with fail-closed capacity refusal and retention beyond acknowledgement, FaultGate crash-before-commit and crash-after-commit recovery, and `volume-cli verify-guards`.
- `cathedral-harness --boot ... cursor-test`: runs [profiles/cursor.json](../../../tools/boot/profiles/cursor.json) across live Display Compositor ← Root Matrix ← Nested Matrix ← Leaf App exercising zero-copy 1-page sealed cursor asset forwarding (`CURSOR_ASSET` / `MATRIX_POINTER_ASSET`) with hotspot alignment, 20 zero-leaf-redraw pointer moves with measured motion-to-scanout latency, drag-capture persistence and release restoration, hide and hover-leave restoration, generation replacement, physical vs synthetic channel zero-provenance equivalence, hostile/malformed control refusal, and child-exit custody reclamation.
- `cathedral-harness --boot ... drawing-test`: runs [profiles/drawing.json](../../../tools/boot/profiles/drawing.json) across live Display Compositor ← Root Matrix ← Nested Matrix ← Leaf Apps + Destination-Side Remote Host Proxy exercising caller-funded sealed `CHDRAW1` drawing command batches (`FILL_RECT`, `STROKE_RECT`, `GLYPH_RUN`, `IMAGE`, `PUSH_CLIP`, `POP_CLIP`) and bounded 16-slot registered image resources with zero per-ancestor pixel materialization, missing-image omission with prior-frame erasure and per-submission reporting, stale-generation refusal and reacquire, cross-client namespace isolation and `STOP` incarnation retirement, hostile/malformed/mutation-race/non-control refusals, one-shot vs retained backing custody, and destination-side remote upload/reuse/replacement.
- `cathedral-harness --boot ... edu-window-test` checks the [EDU register mapping](../checks/devices/edu-register.md), the ACPI driver's denied and granted launches, GSI 16 and the shared IPC suite. [The profile](../../../tools/boot/profiles/edu-window.json) funds each driver with 416 admission frames plus 208 private pages. The Rust-built image used 265 load pages, 256 stack pages and 78 page-table frames including the region window. Check these against the launch budget after compiler or interpreter changes.
- `cathedral-harness --boot ... audio-test`: runs [profiles/audio.json](../../../tools/boot/profiles/audio.json) across 7 live processes (leased Intel 82801AA AC'97 userspace driver, platform audio service, policy-only Root Matrix and Nested Matrix, dual independently funded `CTHAUD1` clients, and reserved OS system stream) over QEMU `-audiodev wav -device ac97,audiodev=snd0,addr=0x6.3`, verifying zero per-ancestor sample copies, independent exclusive preferences and scoped withdrawal, hierarchical ancestor attenuation/mute and system-stream immunity, 6/6 unauthorized cross-stream/control/hardware refusals, hostile rollback/overrun/concurrent-mutation/stalled-producer isolation, abrupt producer death custody, scoped subtree revocation, policy-only vs genuine non-linear combined-bus DSP timing comparison, halt-before-unpin stale-DMA custody, and host RIFF/WAVE PCM verification (`harness/workloads/audio_wav.omg`). The tablet advertises multifunction at `00:06.0`. Discovery must skip absent functions 1 and 2 and bind the audio function at `00:06.3`. `desktop-audio` covers ordinary single-function placement.
- `cathedral-harness --boot ... budget-test`: runs [profiles/memory-budgets.json](../../../tools/boot/profiles/memory-budgets.json) across 5 live multi-process phases exercising `source/platform/libraries/ordinary-backing/` linear `BackingClaim` allocation/zeroing/rounding/recycling/local carving and hardware Ring-3 NX `#PF(21)` enforcement, conserved hierarchical delegation with sibling survival and live `task::grow`, substituted allocator provider with `private_pages=0` anti-bypass and exclusive writable kernel transfer/revocation, retained external readers + unread queued grants + slot re-launch + subtree death without premature refund or account-reuse escape, and separate induced-metadata ceilings establishing a total-memory bound.
- `cathedral-harness --boot ... shared-ipc-test`: runs [profiles/shared-ipc.json](../../../tools/boot/profiles/shared-ipc.json) across 5 live multi-process phases exercising cross-process shared-memory + `signal_and_wait` ping-pong, mapping isolation, early request/reply pending memory, pre-signal vs post-signal failure distinction, notification coalescing, `signal_all` waking 2 parked waiters without leftover entitlement, local drop vs `close_object`/`revoke_waits`/`cancel_waits`, denied foreign/wrong-right/retired handles, hostile-writer mailbox validation on `user-runtime/connection/` plus retained sealed-object/notification custody across producer death, real multi-process scoped self-coordination via `source/platform/libraries/coordination/` with direct P2P surviving discovery revocation and stale-incarnation rejection, and exact budget/notification/slot reconciliation.
- `cathedral-harness --boot ... suspension-test`: runs [profiles/suspension.json](../../../tools/boot/profiles/suspension.json) across 6 live multi-process phases on an ordinary non-Matrix hierarchy (`P -> C -> G` plus independent sibling service `S`) exercising kernel `TASK_SUSPEND` (95) and `TASK_RESUME` (96) for non-cooperative subtree blocking, idempotency, unauthorized/invalid ticket rejection, independent external service progress, blocked notification wakes during suspension with immediate wake on resume, independent descendant gates surviving parent resume, parked-parent child eligibility, preserved CPU accounting and held IPC/memory custody without reviving closed grants, cancelling a suspended subtree, reaped/consumed/stale ticket rejection, unsuspended slot reuse, and exact budget/notification/slot reconciliation.
- `cathedral-harness --boot ... bootstrap-test`: runs [profiles/matrix-bootstrap.json](../../../tools/boot/profiles/matrix-bootstrap.json) across 5 live multi-process phases exercising kernel `TASK_MATRIX_INSTALL` (93) and `TASK_MATRIX_CONNECTOR` (94), `source/platform/contracts/bootstrap/`, and `source/platform/libraries/bootstrap/` for zero-private-page first-allocator acquisition, unidirectional ring isolation, singleton connector lookup, manifest/owner ceiling enforcement and friendly-name hijack refusal, post-close subsystem survival, bounded 8-slot `OfferQueue` concurrency/races/settlement/partial-acceptance cleanup, one-shot immutable typed handoff, and pre-spawn idle launch release with exact budget/notification/pool reconciliation.
- `cathedral-harness --boot ... omega-matrix-test`: runs [profiles/omega-matrix.json](../../../tools/boot/profiles/omega-matrix.json) exercising the standalone Independent Omega Matrix (`source/distribution/lab/matrix-composition/`) with three admitted peers over launch-established Matrix connectors (`endpoint_count = 0`), scoped service acquisition, interrupted handoffs, exact `BUSY`/`NO_MEMORY` budget rollback probes across 16 rounds, and subtree reclamation.
- `cathedral-harness --boot ... omega-matrix-upstream-test` runs [the upstream profile](../../../tools/boot/profiles/omega-matrix-upstream.json). The [supervisor](../../architecture/distribution/labs/tasks.md#one-boot-for-several-scenarios) runs standard, compact, stalled and restored environments in one boot. [Restart checks](../../architecture/distribution/labs/matrix.md#testing-in-one-boot) retry retired handles while each replacement is live. Success requires all four reclamation messages in order and a clean supervisor exit.
- `cathedral-harness --boot ... database-recovery-test`: runs [profiles/matrix-database-recovery.json](../../../tools/boot/profiles/matrix-database-recovery.json) on a 32 MiB guarded CoW volume exercising live stall-watchdog grant restoration, uncertain `CREATE` reconciliation without duplication, precommit and lost-reply storage replacement with live interactive sibling survival, and exact revision verification.
- `notes-test` and `notes-recovery-test` each run two boots on a guarded
  32 MiB CoW volume. The [Notes profile](../../../tools/boot/profiles/notes.json) checks typing,
  F1 save, F2 reload, focus isolation and exact bitmap glyphs. The
  [recovery profile](../../../tools/boot/profiles/notes-recovery.json) also requires live
  storage replacement and lost-reply reconciliation. Both check disk guards,
  the two private notes, exact text, final revisions 4 and 2, history and quota.
  The [Notes driver](../../../tools/boot/qemu/desktop/qmp_matrix_lifecycle.omg) waits up to 15
  seconds per frame for both text and status. On timeout, inspect
  `display.png` and the reported row. Operation 0 checks glyphs and
  operation 1 checks the status color. An invalid query, unreadable font
  or scanout read failure stops the test immediately.
- `cathedral-harness --boot ... update-test`: runs [profiles/update.json](../../../tools/boot/profiles/update.json) across two cold boots on a 32 MiB guarded CoW volume with two separately compiled native app ELFs (`native-v1`, `native-v2`) exercising failed candidate admission refusal, immutable v2 installation and atomic `CHBATCH1` `LaunchRef`/`ReleaseMeta` publication while v1 runs, unauthorized child `UPDATE_NOTIFY`/`UPDATE_STATUS` refusal, owner-authorized non-blocking `UPDATE_NOTIFY`/`UPDATE_PREPARE`/`UPDATE_STATUS` with checkpoint-and-restart vs explicit deferral, non-blocking timeout + late-reply drain + forged reply rejection + exit-on-prepare preservation + empty-slot `PEER_CLOSED`, nested Matrix subtree teardown, cold-reboot persistence, and `volume-cli verify-guards`.
- `cathedral-harness --boot ... ipc-test`: runs [profiles/channels.json](../../../tools/boot/profiles/channels.json) (channels, endpoint transfers, atomic initial-bundle rejection, ancestor CPU cap, sponsored channels, and recursive supervisor budgets). The [child fault reports](../../architecture/distribution/labs/tasks.md#child-fault-reports) include the read-only and non-executable page checks.
- `cathedral-harness --boot ... admission-test`: runs [profiles/admission.json](../../../tools/boot/profiles/admission.json) (recursive executable pools, load rollback, account funding, sibling survival).
- `cathedral-harness --boot ... matrix-test`: runs [profiles/matrix.json](../../../tools/boot/profiles/matrix.json) with `qemu-runner --verify-matrix matrix` (two matrix instances and two leaf apps checking local views, clamped capture, attenuated keys, ancestor revoke, resize, and replacement).
- `cathedral-harness --boot ... matrix-storage-test`: runs [profiles/matrix-storage.json](../../../tools/boot/profiles/matrix-storage.json) with `qemu-runner --verify-matrix matrix-storage` (two-level catalog delegation, stale binding refusal, revocation, and tree/provider replacement).
- `cathedral-harness --boot ... compositor-test`: runs [profiles/compositor.json](../../../tools/boot/profiles/compositor.json) with exact 1024x768 scanout pixel checks ([lab guide](../../architecture/distribution/labs/compositor.md#retained-compositor-experiment)).
- `cathedral-harness --boot ... pointer-test`: runs [profiles/pointer.json](../../../tools/boot/profiles/pointer.json) driving PS/2 mouse input over QMP and verifying exact scanout pixels ([pointer lab](../../architecture/distribution/labs/compositor.md#logical-pointer-experiment)).
- `cathedral-harness --boot ... session-test`: runs [profiles/session.json](../../../tools/boot/profiles/session.json) verifying waits, input regions, key masks, compositor/host/input-source replacement, 120 drag reports, and exact scanout pixels ([session guide](../../architecture/distribution/labs/compositor.md#persistent-input-and-hosting-experiment)).
- `cathedral-harness --boot ... matrix-desktop-test`: runs [profiles/matrix-desktop.json](../../../tools/boot/profiles/matrix-desktop.json) across both cold boots checking clipping, focus isolation, subtree replacement, and nested key-to-scanout timing.
- `cathedral-harness --boot ... interactive`: opens QEMU interactively against `build/boot-harness-rs/cathedral-storage.raw` (Ctrl+C stops; serial output writes to `serial.log`).

## Composition, resource limits, and timing analysis

`source/distribution/profile.json` selects the boot package, target, and user programs while keeping kernel code in `source/kernel/` and drivers in `source/platform/drivers/`. `startup.initial` and `startup.launches` accept `cpu_budget_us` in `0..100000` and `ipc_channels` in `0..20` (default 4, at most 32 total), validated by [resource-budgets](../../../tools/boot/image/budgets/build.omg) and kernel admission. Storage profiles may list `startup.programs` and `startup.realm_programs`, installed under root 0 via [volume-cli](../../../tools/storage/build.omg) with a 2 MiB limit per installed program, including title and artwork.

[artifact-capture](../../../tools/boot/image/artifacts/build.omg) captures compiled roles into content-hashed loadable ELF artifacts. The [rendering fixture](../../architecture/distribution/labs/rendering.md#rendering-lease-investigation) runs host pixel benchmarks via pure-Omega `source/distribution/lab/rendering/host/build.omg`, and `tools/hosted/boot/harness-cli/` runs standalone UEFI kernel policy and boot checks.

Timing and trace analyzers run directly in pure Omega:
- `build/host/desktop-timing/cathedral_desktop_timing report <artifact-dir>` summarizes `boot-N-latency.json` and `boot-N-boot-timing.json`.
- `build/host/desktop-soak/cathedral_desktop_soak report-dir <artifact-dir>` summarizes soak accounting and cold reopen results. The runner requires 32 KiB of provider headroom at each sample. For heap-backed storage it checks capacity above peak usage. The fixed-workspace store reports zero heap usage and must have at least eight spare 4 KiB pages in both its private-page quota and physical frame budget. Missing reserve measurements fail the check.
- `build/host/timing-report/cathedral_timing_report control <serial.log>` breaks `Matrix t:` intervals into elapsed, charged CPU, and off-CPU time.
- `build/host/timing-report/cathedral_timing_report <serial.log> [--all] [--verify-waits]` summarizes kernel phases and optionally verifies periodic waits. Use `--verify-waits-only` to skip the phase summary.
- `build/host/timing-report/cathedral_timing_report hop-latency <serial.log>` and `startup-timeline <serial.log> [INDEX]` analyze stage hop latency and matrix startup request timelines.

Runs default to QEMU TCG (`-machine q35 -cpu Haswell -accel tcg -smp 1`); compare timing numbers only within the same accelerator.


The `notes-test` and `notes-recovery-test` profiles install Matrix at the
first root object and Notes beneath it. The running desktop receives its
initial services from the bundle and reads both program images from storage.
The root sibling starts with storage withheld and then receives its own
provider. The nested editor receives its program subtree. Both profiles keep
`notes-seed.raw` from immediately after installation for the exact cold-volume
verification.
