# Building an Omega process

[build.py](build.py) packages an independently compiled Omega implementation of
`runtime::entry::Program`, assembles the platform-owned native entry and kernel
call leaves, and links an ELF accepted by the reference kernel. It does not
translate Omega, generate app logic, link Rust, or import a Linux runtime.
Use the standalone-runtime compiler below, plus LLVM `clang` and `ld.lld` on PATH.
The desktop's compiler and the other agent's checkout need not move.

```powershell
python tools/omega-user/build.py source/distribution/lab/user-entry/native --compiler path/to/new/omega.exe
python tools/omega-user/run_test.py --compiler path/to/new/omega.exe
python tools/omega-user/run_test.py --matrix --compiler path/to/new/omega.exe
python tools/omega-user/connection_test.py --compiler path/to/new/omega.exe
python tools/omega-user/connection_test.py --service --compiler path/to/new/omega.exe
python tools/omega-user/connection_test.py --admission --compiler path/to/new/omega.exe
python tools/omega-user/connection_test.py --pipeline --compiler path/to/new/omega.exe
python tools/omega-user/background_test.py --compiler path/to/new/omega.exe
python tools/omega-user/colors_test.py --compiler path/to/new/omega.exe
python tools/omega-user/notes_test.py --compiler path/to/new/omega.exe
python tools/omega-user/chooser_test.py --compiler path/to/new/omega.exe
python -m unittest discover -s tools/omega-user -p "test_*.py"
```

The four stock applications also have hosted tests at
`source/distribution/applications/{background,chooser,colors,notes}/bridge/test`.
Each test calls the shipped adapter with its host packet and checks the reported
state size, alignment and protocol version. From the Cathedral root on Linux
x86-64, select an Omega compiler in `OMEGA_BIN` and run the four projects.

```sh
set -e
for app in background chooser colors notes; do
    project="source/distribution/applications/$app/bridge/test"
    "$OMEGA_BIN" packages update --target linux_x86_64 --project "$project"
    "$OMEGA_BIN" run --target linux_x86_64 "$project/build.omg"
    "$OMEGA_BIN" build --target linux_x86_64 --build-dir "build/host-adapters/$app" "$project/build.omg"
    "build/host-adapters/$app/omega-program"
done
```

## Current Omega and the executable-owned gate

The [standalone source migration](https://github.com/CathedralOS/Cathedral/tree/752ef2f9dc6490fc35b6dfda175273aead52bc1e)
updates the runtime, Colors and Background entries to current Omega. Its runtime
package passed review with all 62 reflected function-table bindings. On
2026-11-29, a Linux compiler containing the fixes for independently published
layout queries and staged calling contracts compiled the staged source
regression. With the complete Colors process and its real bindings it reached
native binding admission with this diagnostic.

```text
native function table needs provenance from an admitted foreign issuer; a readable record alone cannot establish its function address
```

The current desktop bridge has a separate hosted qualification. [Layout-query
repair](https://github.com/CathedralOS/Omega/pull/6996) · [Staged contract
repair](https://github.com/CathedralOS/Omega/pull/7006) · [Hosted Colors
qualification](../../TASKS_RUST.md#stock-colors-native-component-on-linux-x86-64)

To reproduce the process check with a compiler containing both repairs, run
these commands from the linked Cathedral migration checkout.

```sh
cd source/distribution/applications/colors/native
"$OMEGA_BIN" build --target linux_x86_64 build.omg
```

The stock desktop preparer on the same migration built the release desktop
supervisor at 28 of 496 load pages. Package review for the standalone
Background process then returned `joined Product inputs differ from the
handoff of a supplied Build library`. The desktop image stopped at that
earlier package handoff, before QEMU started.

The executable's [x86-64 startup](../../source/platform/libraries/user-runtime/arch/x86_64/entry.S)
passes the address of its own read-only gate to the Omega export. A fresh
assembly of that file placed 62 eight-byte relocations in the 496-byte table.
Every relocation selected the local executable wrapper corresponding to the
Omega field at that byte offset. Startup references the table with a PC-relative
relocation. The reference kernel checks the caller's handles on each operation.

The current Linux driver constructs an ordinary local `Gate` for compilation.
The native verifier accepts a qualified table from an admitted native import or
syscall. Cathedral's process producer consumes a component payload with no external imports or
runtime relocations and statically links its startup afterward. Omega therefore
needs checked evidence connecting that component's gate argument to the exact
table supplied by startup and the wrappers in the final executable. The
verified native path must carry that evidence through the independent component
and reject a substituted table or wrapper. [Runtime
contract](../../source/platform/libraries/user-runtime/README.md) · [Omega
function-table contract](https://github.com/CathedralOS/Omega/blob/ea8ce40465b9b0191a699dc510833e20e4dccd99/wiki/spec/build/foreign_bindings.md#function-table-bindings)
· [Native verifier](https://github.com/CathedralOS/Omega/blob/ea8ce40465b9b0191a699dc510833e20e4dccd99/source-rust/subsystems/compiler/psi-to-native/verification/native-bindings/function_field.rs)

## Qualified standalone producer

The standalone producer is source
`6310a4b16e2df3070548e6882f21f8667b93daa2`, the revision the nested-machine
header form was qualified with, with [producer.patch](producer.patch)
applied, release opt-level 3, SHA-256
`70978409eb15df628a603adb5043e3a6a35287215905d798eae2f0d701c105f4`. The patch
raises the component description bound from 8 MiB to 64 MiB and its roster
bound from 4096 to 65536 rows: the description embeds the compiled closure, and
the stock matrix outgrew the old bound. Build `cargo build --locked --release
-p omega` in an isolated worktree at that exact source with the patch applied,
following Omega's build-slot instructions. The previous patched producer,
source `92aec21e421bb10fe28012c521cf34b3813088e5`, is kept locally at
`build/omega-user/compiler-92aec21e/`, and the unpatched one at
`build/omega-user/compiler-8mib-baseline/`. The local
`build/omega-user/compiler/omega.exe` is the saved executable with its
source/hash/build receipt beside it. Qualification and artifact paths are
recorded in TASKS_RUST.md. This compiler includes upstream checking fixes that
allow the chooser to compile within the existing bound, without changing its
font/raster implementation or manually restating app contracts.

The preceding `a88a8b63956f99da3f6a1338d6e9d9bf2badc61d` producer is preserved
locally at `build/omega-user/compiler-chooser-baseline/`. Earlier runtime and
compiler evidence remains in TASKS_RUST.md. Do not substitute a newer compiler
without affected qualification.
Keep this compiler separate from the
[legacy desktop app producer](../omega-component/README.md) and the migrated
[UI library producer](../omega-ui/README.md#build). Some retained component source still contains `state`; that broader migration
remains unfinished.
`--compiler` explicitly chooses the producer for these standalone runs.
Compilation is capped at 12 GiB, twenty minutes and one checking worker by default.
Component and UI builds share one compiler slot across Cargo processes.

## Reviewing the standalone native bindings

The compiler may request initial review of the runtime's native boundaries.
Inspect the review path printed in `build/omega-component/distribution/lab/user-entry/native/review.log`
and the declarations in `source/platform/libraries/user-runtime/kernel.omg` and
`arch/x86_64/gate.omg` against `entry.S`. The table includes process/IPC/clock calls plus shared-memory allocation,
release, typed read-view transfer, bounded shared word access and notification
creation, handoff, signal, wait, control and drop, plus lookup of installed owner
endpoints, typed endpoint acceptance, bounded immutable object creation/send, and sealed
reply acceptance/read, private chunk copying and sealing/unmapping, a
page-contained wait for up to 48 interests, child launch indexing, spawn with a
staged 176-byte startup record, owner-control connection, cancellation,
collection of the 40-byte exit record, endpoint transfer, and own-account
resource and notification budget snapshots.
The native leaves must preserve the declared buffers,
range bounds, blocking and calling convention. Accept the inspected rows in the
generated review document and resume with the same qualified compiler:

```powershell
python tools/omega-component/process.py 4294967296 path/to/new/omega.exe update --project source/distribution/lab/user-entry/native --offline --resume
```

Local locks contain checkout-specific identities and are ignored. The builder
does not automatically accept newly requested native authority. No owner-level
OS design decision is implied by this compiler review.

The component compiler and native linker have separate receipts. The linked
receipt embeds the component receipt and hashes the entry adapter, linker
layout, component and builder. Publication rejects input changes during linking.
There is no dynamic loader, runtime relocation, writable load or additional
image-page allowance. The ordinary F5 profile selects the chooser's, Background's, Colors' and Notes'
`distribution/applications/{chooser,background,colors,notes}/native/main.omg` entries. The mixed-producer
harness uses `OMEGA_USER_BIN`, or the saved standalone compiler above, for that
entry. Rust entries retain their normal Cargo build.

An optional `process.json` beside the native consumer declares `imports`
(`contract`, `minimum`, `maximum`, `required`), `channels` and `descendants`,
and optionally a `profile` of `private_pages`, `reader_pages` and `surfaces`,
which an owning matrix fits to its offer instead of lending the whole offer.
[manifest.py](manifest.py) encodes the platform's existing funded and profile import records;
the linker places it first in the read-only load, and packaging verifies that
position. This requests launch authority from the owner; it grants none itself.
The four installed standalone apps and the stock matrix supply such a record;
the matrix declares interaction and storage with the channels and descendants
a nested instance needs, so a parent's stock policy admits it.

An optional `link.json` beside the native consumer declares `stack_pages`, one
to 256. The build writes that size into the image's PT_GNU_STACK header and the
kernel maps that many pages below its fixed stack top instead of the default
eight, charged to the task's frames like any other backing. The standalone
stock matrix declares 128 for its World and connection records; the installed
apps keep the default.

The current compiler rejects a raw `int` inside checked user assembly as a
hidden control transfer. The native leaves use Omega's existing declared
`TableFunction` boundary instead; this preserves explicit external-contract
admission and does not teach the compiler to treat arbitrary interrupts as safe.
A native Cathedral target/entry provider can eventually replace this adapter.

`colors_test.py` runs the actual standalone Colors process against a controlled
Rust service. It holds a save while requiring owner HEALTH/LOSS responses,
rejects that save and checks confirmed pixels and loss reporting, validates
checker/close image backing, and repeats with the owner connection retired.
It also checks that idle Colors parks, one real notification resumes it, and
a queued batch longer than the app drain bound needs no second signal.
Cancellation must refund channels, pages and notifications in both cases.
The ordinary desktop test additionally checks successful saves and cold reopen;
this focused test alone is not desktop acceptance.

`notes_test.py` runs standalone Notes against a controlled service. A keystroke
arriving with first placement must survive the sealed-document load. One wake
must drain more than eight queued inputs, and idle Notes must remain parked.
The provider holds a save while owner HEALTH/LOSS progresses, rejects it, then
checks that the draft and error survive. A full-size case also checks all four incoming read chunks and every outgoing
record byte. A second case retires owner control
while the independent storage connection remains usable. Cancellation with a
published image must refund pages, channels and notifications. The fixture
funds twenty private pages and four reader pages for Notes: the text image needs
twelve private pages, and three shared mailboxes plus a document need four reader
pages. These fixture grants do not alter kernel limits or default matrix grants.

`chooser_test.py` runs the actual login/taskbar process against a controlled
provider. It checks 51-row directory pages and continuation, rejects malformed
metadata/order/count, answers owner HEALTH/LOSS during a held listing, validates
image bytes/padding, and observes refresh without another notification. Cancelling
the process refunds its pages, channels and notifications. Full desktop and
settings/recovery tests cover user copy, app launch, saved configuration and
nested login against the ordinary services.

`connection_test.py --service` runs the standalone multi-client service fixture.
It checks asynchronous setup, sealed request/reply custody, independent owner
progress, malformed handoffs and cleanup under a tight reader allowance. See the
[service witness](../../source/distribution/lab/user-entry/README.md#independent-service-clients)
for the exact scenarios. `connection_test.py --admission` runs the standalone
supervisor that admits Rust peers from lent launches, offers them interaction
and storage, and reclaims them; see the
[admission witness](../../source/distribution/lab/user-entry/README.md#child-admission).
Together these qualify the reusable transport and child lifecycle that the
[independent Omega matrix](../../source/distribution/lab/matrix-composition/README.md)
now runs on; `tools/boot-harness-rs/matrix_composition_test.py --omega` and
`--upstream` boot it. The installed stock matrix still uses its Rust resource
host; its standalone Omega replacement is admitted at the display root by
`tools/boot-harness-rs/omega_desktop_test.py`.
