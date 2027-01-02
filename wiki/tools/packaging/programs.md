# Building an Omega process

[Tools](../index.md) · [Source](../../../tools/packaging/user/)

## Build a Cathedral executable

Use the Omega harness to build one x86-64 application. This works
independently of the firmware, guest disk and desktop build. From the
Cathedral root on Windows with Omega and LLVM installed, run

```powershell
omega build --target windows_x86_64 --build-dir build/host/harness tools/boot/harness/build.omg
.\build\host\harness\cathedral_harness.exe --build-cxe "$PWD" (Get-Command omega.exe).Source windows_x86_64 distribution/applications/notes/native
```

On Linux x86-64 use

```sh
omega build --target linux_x86_64 --build-dir build/host/harness tools/boot/harness/build.omg
build/host/harness/cathedral_harness --build-cxe "$PWD" "$(command -v omega)" linux_x86_64 distribution/applications/notes/native
```

The last required argument is a directory under `source/`, with forward
slashes. For nonstandard tool locations append the Omega library root
(default `../Omega/source/library`, use `-` to keep it) and the LLVM
directory containing Clang and LLD. The host target selects the tools.
Both commands produce the same Cathedral process ABI.

Choose `build/omega-cxe/distribution/applications/notes/native/program.cxe`
with **Insert** in a [Windows Matrix](../desktop/overview.md#install-a-cathedral-app).
To preview the same app in the Windows inspector or
[QEMU](../boot/harness.md#try-an-independently-built-app),
copy it to `build/preview.cxe`. Keep a separate copy of any existing preview.

### Build in a separate workspace

`--build-app` keeps the host tools in the Cathedral checkout and reads
the app, runtime, ABI sources and local dependencies from a separate
workspace. Pass both roots as absolute paths. The package argument is
relative to the workspace's `source/` directory. The existing packager
checks local dependency paths against that root. Build only projects you
trust on the host. Guest service imports are checked separately at launch.

[Signal](../../../tools/packaging/examples/signal/main.omg) is a small
persistent switch. It reuses the Colors state machine and transport as
source dependencies. Its own [view](../../../tools/packaging/examples/signal/signal.omg)
moves a marker between the left and right sides and uses amber for a
storage error. If the broker refuses storage with `UNAVAILABLE`, Signal
keeps interaction, shows a centered amber marker and blocks edits locally.
See the [permission test](../boot/harness.md#check-the-storage-permission-boundary).
Press **F8** then **C** to copy `on` or `off` to the
[desktop clipboard](../../architecture/distribution/documents.md#desktop-clipboard).
In Notes press **F8** then **V** to paste. The optional copy request uses
the same Interaction connection. See the [two-boot test](../boot/harness.md#copy-from-signal-to-notes).

With storage available, press Enter to change the saved position. It needs the
interaction and storage contracts and requests no child slots.

From a clean Cathedral checkout with the [toolchain](../boot/harness.md#omega-toolchain)
and harness above, choose a new absolute project path under an existing
writable directory. On Linux x86-64 run

```sh
project="$(dirname "$PWD")/My first app"
app="$PWD/build/host/harness/cathedral_harness"
"$app" --new-app "$PWD" "$project"
"$app" --build-app "$PWD" "$OMEGA_BIN" linux_x86_64 \
  "$project" signal "$OMEGA_LIBRARY_ROOT" "$LLVM_BIN"
```

`--new-app` copies the [listed source files](../../../tools/packaging/examples/signal.sources)
from your working tree into the new project. It needs a trusted checkout
and destination. Existing directories are refused. If copying fails,
inspect the partial project before retrying in a new directory.

Start with `source/signal/signal.omg` for the view, `main.omg` for the
event loop and `process.json` for service requests. Edit these files in
the new project and rerun just the build command. Keep the included runtime
and contract sources under version control with the app. They stay at
the copied version when the Cathedral checkout changes. No kernel source,
boot profile, stock native entry point or existing disk is required.

[Verify the original switch across two cold boots](../boot/harness.md#verify-an-external-cxe-across-cold-boots)
before changing its appearance. The automated test checks the original
colors and positions.

### Test a release

Before changing the example, [stage its CXE](../boot/harness.md#verify-an-external-cxe-across-cold-boots).
Start with the named install. The remaining tests use their own disposable
desktop images. They check the supplied Signal design, including its icon,
marker positions and colors. If your app changes these, adapt the
[UI probes](../../../tools/boot/desktop/runner/workloads_signal.omg).

| Question | Guest check |
| --- | --- |
| Can a separate install reach the launcher and retain state? | [Named install and cold reopen](../boot/harness.md#install-signal-by-name-and-launch-it) |
| Can another app receive a user-approved copy? | [Clipboard into Notes, undo, redo and explicit save](../boot/harness.md#copy-from-signal-to-notes) |
| Does the app preserve private state after a failed save? | [Interrupt one commit, retry and cold boot again](../boot/harness.md#recover-signal-after-an-interrupted-save) |
| What happens without a storage grant? | [Refusal and restoration](../boot/harness.md#check-the-storage-permission-boundary) |
| Does a replacement read the previous format? | [Upgrade, write, roll back and read](../boot/harness.md#upgrade-and-roll-back-signal) |
| Can removal preserve private state? | [Retire and reinstall](../boot/harness.md#remove-and-restore-the-app) |

For your own release, use a separate offline desktop copy. Check the
[required and optional service cases](../boot/harness.md#install-a-named-application)
and save the manifest from each successful installation. Record which
data formats each release can read before offering rollback.

### Build identity and release files

For [child fault diagnosis](../hosted/diagnostics.md), archive
`app.bin` and `native/omega-symbols.tsv` from the same component build.
Keep the exact tested CXE and its receipt for installation and rollback.
Omega's external local package identity includes the canonical package
path. Copies of the same source in different checkout directories can
therefore have different package owners and machine order in
`build/omega-component/signal/native/omega-symbols.tsv`. The build receipt
also records absolute input paths. For byte comparisons, use the same
workspace path, compiler, library tree, build inputs and target. The
installer selects the content of the release actually deployed.

Use plain, relative, forward-slash paths in local `Source::Path` literals.
The [manifest scanner](../../../tools/packaging/manifest-paths/scan.omg)
follows up to 128 path entries in each manifest. Use a literal in each
`location` field. Computed paths and escapes in path strings stop input
collection. This is a source convention for trusted projects. The tool
does not evaluate arbitrary build code to discover dependencies.

For a two-stage build, point `build.omg` at one sibling file with
`BuildProduct::InterpretedBuild { entry: "product.omg" }`. Use letters,
digits, underscores or hyphens in the filename before `.omg`. The
packager and layout checker follow literal dependencies in both files.
A missing, ambiguous or nested build entry fails the scan. See the QEMU
runner's [first stage](../../../tools/boot/qemu/build.omg) and
[product](../../../tools/boot/qemu/product.omg).

Keep
`build/omega-cxe/signal/program.cxe` and its `receipt.cxe.json` together
in that project. The builder also caches the component there. A failed
command can leave the previous good image in place. Check the exit code
before publishing. [Install under a new name](../boot/harness.md#install-a-named-application)
on an offline desktop disk to keep the app across boots. Use the [QEMU preview](../boot/harness.md#try-an-independently-built-app)
to run the resulting executable.

### App title and icon

For a labelled launcher tile, put an optional `presentation.json` beside
`process.json` in the app's native package. Here is
[Folio's complete example](../../../source/distribution/applications/folio/native/presentation.json).

```json
{
  "title": "Folio",
  "icon_hex": "44126b23d9146b239733ff2dd716dc2560483612404a3612"
}
```

The file must be a regular file of at most 4,096 bytes. Use a JSON object
with a required `title` of 1–13 printable ASCII characters and no leading
or trailing spaces. Optional `icon_hex` supplies 48 hexadecimal digits
in file byte order. It can describe up to six shapes or a bitmap mask.
See [launcher records](../../architecture/distribution/apps/chooser.md#launcher-presentation-records)
for the grid, colors and byte layout. With just a title, an exact stock
name such as `NOTES` selects built-in art. Other names leave the icon
slot empty. Omit the file to leave both slots empty.

Unknown or duplicate fields, invalid shapes and malformed text fail the
link. The direct CXE linker hashes the file into `receipt.cxe.json` and
checks it again before publishing. Presentation changes affect the two
reserved slots and the artifact digest. They leave the compiled component,
service imports and stack intact. A familiar title or icon cannot identify
an app or grant access. The ELF link ignores this file.
[elf-trim](elf-trim.md#build-a-cathedral-image) can still
decorate a separate copy after linking.

### What gets linked

The [builder](../../../tools/packaging/user/builder/build.omg) compiles the Omega component.
The [linker](../../../tools/packaging/user/linker/main.omg) assembles the platform entry, component
and [manifest](../../../tools/packaging/user/manifest/build.omg) from `process.json`. LLD uses
[the CXE layout](../../../source/platform/libraries/user-runtime/arch/x86_64/cxe.ld)
to write [CTHIMG01](../../spec/execution/executables.md#experimental-x86-64-encoding)
directly. Compiler objects can still be ELF internally. There is no
intermediate `program.elf` in this path. An optional `link.json` sets
`stack_pages` from 1 to 256. The default is eight.

Before publication the [verifier](../../../tools/packaging/user/linker/cxe.omg) applies the kernel
decoder, checks the stack and compares the decoded service declaration
with the manifest bytes. The linker rechecks its inputs and records
`cxe_sha256` in `receipt.cxe.json`. Keep the receipt with the original
artifact. Adding a title changes the digest. Each file goes through
admission independently. The service declaration alone grants no access.
For example, [Colors](../../../source/distribution/applications/colors/native/process.json)
requests two imports, three channels and no descendants.

### Lower-level commands

The [interactive boot harness](../boot/harness.md#stock-application-builds)
uses `build-cxe` for stock desktop applications. The `build-user`
route produces restricted ELF64 `ET_EXEC` for startup components,
Matrix, drivers, services, test profiles and other targets. It uses
a separate output directory and receipt. Neither route links a Linux runtime.

```text
omega-user-builder --self-test
omega-user-builder build-cxe <repo> <compiler> linux_x86_64 <source-dir> <clang> <ld-lld> <packager> <elf> <manifest> <linker> [omega-lib-root [digest-tool]]
omega-user-builder build-user <repo> <compiler> <target> <source-dir> <clang> <ld-lld> <packager> <elf> <manifest> <linker> [omega-lib-root [digest-tool]]
omega-user-builder build-user-root-options <repo> <compiler> <target> <source-dir> <clang> <ld-lld> <packager> <elf> <manifest> <linker> [omega-lib-root [digest-tool]]
```

The [builder](../../../tools/packaging/user/builder/main.omg) lets each
guest root select optimizations in `build.omg`. All modes use the same
compiler interface. `build-user-root-options` keeps its separate outputs
in `build/omega-root-component` and `build/omega-root-user` for comparisons.
The harness passes the compiler its library path, executable search path
and package cache. When invoking the user builder directly, export
`OMEGA_CACHE_DIR` for dependencies pinned to Git.

The builder holds an exclusive `publication.lock` in the component
output directory from dependency collection through the final program
link. This covers standalone component builds and both ELF and CXE
builds using that component. Other components can build concurrently.
Keep the lock file in place. The OS releases it when the owner closes
the file or exits. Direct calls to individual tools bypass the lock.
Keep sources and tool versions fixed during a build.

To check concurrent publication, start two identical `--build-app`
commands against one fresh project. Both should finish successfully
and report the same path. Compare the result with a separate serial
build of that source. A syntax error in a later build must leave the last
good program in place and a corrected build must complete without
removing any lock file.

On a cache miss the builder captures Omega's native publication line
(`published native output to ...`). The component must publish one
shared library directly under the requested native output directory.
The builder checks that path before extracting the component. A missing,
ambiguous or unrecognized publication fails the build. Stale libraries and
old launchers in the directory cannot select the input. Keep the full
build paths free of line breaks and pass absolute, normalized roots.

For component reuse the harness supplies the library root and the
`cathedral_omega_kernel` executable as the digest tool. The builder records
the library source tree and `packages.tsv` alongside the local package
sources, compiler, builder, packager, ELF reader and digest tool. It checks
the recorded outputs before reuse. Direct builds without a digest tool
compile afresh. A failed digest stops the build.

The x86-64 guest saves [FXSAVE state](../../../source/kernel/arch/isa/x86_64/context.omg).
Use the [boot Matrix build](../../../source/distribution/matrix/boot/native/build.omg)
as a reference for new guest roots. Set `Avx` to `CpuFeaturePolicy::Disabled`
in the `linux_x86_64` target row. Omega also disables extensions that
require AVX. A runtime processor probe alone cannot establish that the
kernel preserves the upper vector registers across a task switch.

Keep `SelectedPackedVectorPromotion` and `AutoVectorize` disabled as well
on Omega 7596166. That compiler can still emit VEX instructions with
AVX disabled in the target feature policy
([Omega #30938](https://github.com/CathedralOS/Omega/issues/30938)).
Upstream fixes for [vector promotion](https://github.com/CathedralOS/Omega/pull/31024)
and [scalar floating point](https://github.com/CathedralOS/Omega/pull/31054)
postdate this pin. Before removing the exclusions on a new compiler,
check generated code across the installed image and run a user workload.
The kernel-only smoke test uses its own Ring-3 probe.

### Receipt and load limits

The [component packager](../../../tools/packaging/component/packager/main.omg)
records the two linker inputs, `app.bin` and `component.S`. Component wrapper
receipts use `component-wrapper-v2`. The previous format is a cache miss.
An older output directory can still contain a generated Rust file. The
packager no longer writes or requires it.

The [ELF page checker](../../../tools/boot/image/elf-limits/main.omg)
counts each load segment including zero-filled memory. It imports the page
size and image limit from the [kernel executable contract](../../../source/kernel/contracts/executable.omg).
Run `cathedral_elf_limits <elf-path>` from any working directory.
For a boundary test, `--geometry <path>` reads a literal Omega declaration
such as `public const IMAGE_PAGES: u64 = 1u64;` from the given fixture.

The [boundary check](../../../tools/checks/boundary/boundary.omg) verifies
ELF admission and both architecture entry tables. For installed application
behavior, run [the desktop checks](../boot/harness.md#choosing-a-test),
including `desktop-files` and `desktop-storage-capacity`.

## Earlier standalone migration and the executable-owned gate

The [standalone source migration](https://github.com/CathedralOS/Cathedral/tree/752ef2f9dc6490fc35b6dfda175273aead52bc1e) updates the runtime, Colors, and Background to current Omega. Its runtime passed review with all 62 function-table bindings. On 2026-11-29, a Linux compiler with the layout-query and staged-contract fixes compiled the staged regression, then rejected the full Colors process during native binding verification:

```text
native function table needs provenance from an admitted foreign issuer; a readable record alone cannot establish its function address
```

The desktop bridge has its own hosted check: [Layout-query repair](https://github.com/CathedralOS/Omega/pull/6996) · [Staged contract repair](https://github.com/CathedralOS/Omega/pull/7006) · [Hosted Colors qualification](../../../TASKS_RUST.md#stock-colors-native-component-on-linux-x86-64).

To reproduce from that migration checkout with a compiler containing both fixes:

```sh
cd source/distribution/applications/colors/native
"$OMEGA_BIN" build --target linux_x86_64 build.omg
```

On the same checkout, desktop prep built the supervisor (28 of 496 load pages), then package review for Background stopped before QEMU with `joined Product inputs differ from the handoff of a supplied Build library`.

[x86-64 startup](../../../source/platform/libraries/user-runtime/arch/x86_64/entry.S) passes its read-only 496-byte gate table (62 PC-relative 8-byte relocations, one per local syscall wrapper) to the Omega export, and the kernel checks caller handles on every call. Because the Linux driver currently creates an ordinary local `Gate` while Cathedral links a relocation-free component with its startup afterward, Omega needs checked evidence tying the component's gate argument to startup's exact table and wrappers while rejecting any substitute. [Runtime contract](../../architecture/platform/runtime.md#omega-process-runtime) · [Omega function-table contract](https://github.com/CathedralOS/Omega/blob/ea8ce40465b9b0191a699dc510833e20e4dccd99/wiki/spec/build/foreign_bindings.md#function-table-bindings) · [Native verifier](https://github.com/CathedralOS/Omega/blob/ea8ce40465b9b0191a699dc510833e20e4dccd99/source-rust/subsystems/compiler/psi-to-native/verification/native-bindings/function_field.rs)

## Qualified standalone producer

This section records an earlier compiler qualification. For current builds use the [Cathedral executable guide](#build-a-cathedral-executable).

The qualified compiler is Omega `6310a4b16e2df3070548e6882f21f8667b93daa2` with [producer.patch](https://github.com/CathedralOS/Cathedral/blob/f44fa2571184605842b40e997c5cc015eda2bc39/tools/omega-user/producer.patch), built release opt-level 3 (SHA-256 `70978409eb15df628a603adb5043e3a6a35287215905d798eae2f0d701c105f4`). The patch raises the component description cap from 8 MiB to 64 MiB and its table cap from 4096 to 65536 rows because the stock matrix outgrew the old limits. Build `cargo build --locked --release -p omega` in an isolated worktree at that revision with the patch applied. Earlier compilers stay in `build/omega-user/compiler-92aec21e/` (source `92aec21e421bb10fe28012c521cf34b3813088e5`), `build/omega-user/compiler-8mib-baseline/`, and `build/omega-user/compiler-chooser-baseline/` (source `a88a8b63956f99da3f6a1338d6e9d9bf2badc61d`); the current executable and receipt live at `build/omega-user/compiler/omega.exe` (qualification in TASKS_RUST.md). Do not swap in a newer compiler without re-qualifying.

Keep this compiler separate from the [legacy desktop app producer](components.md) and [UI library producer](../hosted/ui.md#build) (some retained component source still uses `state`). Pass `--compiler` to pick the compiler. Builds cap at 12 GiB RAM, 20 minutes, and one checking worker, sharing one compiler slot across Cargo runs.

### Earlier standalone native binding review

The earlier producer required explicit review of native bindings.
For the current build and its inputs, use the [process builder](#build-a-cathedral-executable).

Component compilation and native linking write separate receipts (the link receipt embeds the component receipt and hashes entry code, linker script, component, and builder, rejecting mid-link edits). There is no dynamic loader, runtime relocation, writable load segment, or extra image-page grant. F5 builds chooser, Background, Colors, and Notes from `distribution/applications/{chooser,background,colors,notes}/native/main.omg` using `OMEGA_USER_BIN` (or the saved compiler above), while Rust entries use Cargo.

An optional `process.json` beside the native consumer declares `imports` (`contract`, `minimum`, `maximum`, `required`), `channels`, `descendants`, and optional `profile` (`private_pages`, `reader_pages`, `surfaces`) so an owning matrix fits the launch to its offer. [manifest](../../../tools/packaging/user/manifest/build.omg) (`omega run --psi-work-budget 100000000 tools/packaging/user/manifest/build.omg -- <process.json> <imports.bin>`) encodes these records at the start of the read-only load segment, verified by packaging (declaring requests only, granting nothing). All four standalone apps and the stock matrix include one.

An optional `link.json` declares `stack_pages` (1..256), written into PT_GNU_STACK so the kernel maps that many pages instead of the default 8, charged to task frames. The standalone stock matrix sets 128 for its World and connections; apps keep 8.

Because the compiler rejects raw `int` in checked user assembly as a hidden jump, native wrappers use Omega's declared `TableFunction` boundary until a native Cathedral target replaces this adapter.

Run [`omega-apps-test`](../../architecture/distribution/labs/apps.md#installed-app-scenarios)
for installed Colors, Notes and Background against controlled Omega providers.
It checks owner replies during held requests, idle and wake behavior,
storage errors, refused access, display changes and budget recovery in one boot.
Run [`omega-chooser-test`](../../architecture/distribution/labs/apps.md#chooser-catalogue)
for picker selection, directory pagination, corrupt catalogue refusal, owner
queries, image transfer and collection of each installed picker.

For historical comparisons, see the [service](../../architecture/distribution/labs/tasks.md#independent-service-clients)
and [admission](../../architecture/distribution/labs/tasks.md#child-admission) witnesses for
the [independent Omega matrix](../../architecture/distribution/labs/matrix.md#independent-omega-matrix).
