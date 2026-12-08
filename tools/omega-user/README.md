# Building an Omega process

[build.py](build.py) builds a compiled Omega `runtime::entry::Program`, assembles the platform's native entry and syscall wrappers, and links an ELF for the reference kernel. It does not translate Omega, generate app code, link Rust, or import a Linux runtime. Use the standalone-runtime compiler below with LLVM `clang` and `ld.lld` on PATH; the desktop compiler and other checkouts stay separate.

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
omega run --psi-work-budget 100000000 --run-directories-readonly .::/repo tools/omega-user/check-boundary/build.omg -- --root /repo
```

The four stock apps also have hosted tests at `source/distribution/applications/{background,chooser,colors,notes}/bridge/test` that call the shipped adapter with a host packet and verify state size, alignment, and protocol version. On Linux x86-64, set `OMEGA_BIN` and run from the Cathedral root:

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

The [standalone source migration](https://github.com/CathedralOS/Cathedral/tree/752ef2f9dc6490fc35b6dfda175273aead52bc1e) updates the runtime, Colors, and Background to current Omega. Its runtime passed review with all 62 function-table bindings. On 2026-11-29, a Linux compiler with the layout-query and staged-contract fixes compiled the staged regression, then rejected the full Colors process during native binding verification:

```text
native function table needs provenance from an admitted foreign issuer; a readable record alone cannot establish its function address
```

The desktop bridge has its own hosted check: [Layout-query repair](https://github.com/CathedralOS/Omega/pull/6996) · [Staged contract repair](https://github.com/CathedralOS/Omega/pull/7006) · [Hosted Colors qualification](../../TASKS_RUST.md#stock-colors-native-component-on-linux-x86-64).

To reproduce from that migration checkout with a compiler containing both fixes:

```sh
cd source/distribution/applications/colors/native
"$OMEGA_BIN" build --target linux_x86_64 build.omg
```

On the same checkout, desktop prep built the supervisor (28 of 496 load pages), then package review for Background stopped before QEMU with `joined Product inputs differ from the handoff of a supplied Build library`.

[x86-64 startup](../../source/platform/libraries/user-runtime/arch/x86_64/entry.S) passes its read-only 496-byte gate table (62 PC-relative 8-byte relocations, one per local syscall wrapper) to the Omega export, and the kernel checks caller handles on every call. Because the Linux driver currently creates an ordinary local `Gate` while Cathedral links a relocation-free component with its startup afterward, Omega needs checked evidence tying the component's gate argument to startup's exact table and wrappers while rejecting any substitute. [Runtime contract](../../source/platform/libraries/user-runtime/README.md) · [Omega function-table contract](https://github.com/CathedralOS/Omega/blob/ea8ce40465b9b0191a699dc510833e20e4dccd99/wiki/spec/build/foreign_bindings.md#function-table-bindings) · [Native verifier](https://github.com/CathedralOS/Omega/blob/ea8ce40465b9b0191a699dc510833e20e4dccd99/source-rust/subsystems/compiler/psi-to-native/verification/native-bindings/function_field.rs)

## Qualified standalone producer

The qualified compiler is Omega `6310a4b16e2df3070548e6882f21f8667b93daa2` with [producer.patch](producer.patch), built release opt-level 3 (SHA-256 `70978409eb15df628a603adb5043e3a6a35287215905d798eae2f0d701c105f4`). The patch raises the component description cap from 8 MiB to 64 MiB and its table cap from 4096 to 65536 rows because the stock matrix outgrew the old limits. Build `cargo build --locked --release -p omega` in an isolated worktree at that revision with the patch applied. Earlier compilers stay in `build/omega-user/compiler-92aec21e/` (source `92aec21e421bb10fe28012c521cf34b3813088e5`), `build/omega-user/compiler-8mib-baseline/`, and `build/omega-user/compiler-chooser-baseline/` (source `a88a8b63956f99da3f6a1338d6e9d9bf2badc61d`); the current executable and receipt live at `build/omega-user/compiler/omega.exe` (qualification in TASKS_RUST.md). Do not swap in a newer compiler without re-qualifying.

Keep this compiler separate from the [legacy desktop app producer](../omega-component/README.md) and [UI library producer](../omega-ui/README.md#build) (some retained component source still uses `state`). Pass `--compiler` to pick the compiler. Builds cap at 12 GiB RAM, 20 minutes, and one checking worker, sharing one compiler slot across Cargo runs.

## Reviewing the standalone native bindings

Initial builds may ask you to review the runtime's native boundaries. Compare `build/omega-component/distribution/lab/user-entry/native/review.log` and `source/platform/libraries/user-runtime/kernel.omg` + `arch/x86_64/gate.omg` against `entry.S`. The gate covers process, IPC, clock, shared memory (alloc, release, read-view transfer, bounded word access), notifications (create, handoff, signal, wait, control, drop), owner endpoints, typed endpoint receive, immutable object create/send/read, private chunk staging/seal/unmap, 48-interest waits, child launch/spawn (176-byte record), owner-control connect, cancel, exit collection (40-byte record), endpoint transfer, and account budget snapshots. Verify the assembly preserves buffers, bounds, blocking flags, and calling convention, accept the reviewed rows, and resume:

```powershell
python tools/omega-component/process.py 4294967296 path/to/new/omega.exe update --project source/distribution/lab/user-entry/native --offline --resume
```

Local locks are gitignored and checkout-specific; the builder never auto-accepts new native grants.

Component compilation and native linking write separate receipts (the link receipt embeds the component receipt and hashes entry code, linker script, component, and builder, rejecting mid-link edits). There is no dynamic loader, runtime relocation, writable load segment, or extra image-page grant. F5 builds chooser, Background, Colors, and Notes from `distribution/applications/{chooser,background,colors,notes}/native/main.omg` using `OMEGA_USER_BIN` (or the saved compiler above), while Rust entries use Cargo.

An optional `process.json` beside the native consumer declares `imports` (`contract`, `minimum`, `maximum`, `required`), `channels`, `descendants`, and optional `profile` (`private_pages`, `reader_pages`, `surfaces`) so an owning matrix fits the launch to its offer. [manifest](manifest/build.omg) (`omega run --psi-work-budget 100000000 tools/omega-user/manifest/build.omg -- <process.json> <imports.bin>`) encodes these records at the start of the read-only load segment, verified by packaging (declaring requests only, granting nothing). All four standalone apps and the stock matrix include one.

An optional `link.json` declares `stack_pages` (1..256), written into PT_GNU_STACK so the kernel maps that many pages instead of the default 8, charged to task frames. The standalone stock matrix sets 128 for its World and connections; apps keep 8.

Because the compiler rejects raw `int` in checked user assembly as a hidden jump, native wrappers use Omega's declared `TableFunction` boundary until a native Cathedral target replaces this adapter.

Focused standalone app tests against controlled Rust peers:

- `colors_test.py`: holds a save while checking owner HEALTH/LOSS, rejects the save, checks pixels/loss, tests checker/close images, repeats with owner control closed, verifies idle parking, single-wake drain past the app batch limit, and full budget refund on cancel.
- `notes_test.py`: checks keystrokes arriving with first placement survive document load, single-wake drain past eight inputs, idle parking, owner HEALTH/LOSS during held/rejected saves, full-size 4-chunk reads and exact writes, owner-control close with storage alive, and cancel refunds (fixture funds 20 private / 4 reader pages without altering defaults).
- `chooser_test.py`: checks 51-row directory pages and continuation, malformed metadata/order/count refusal, owner HEALTH/LOSS during held listings, image bytes/padding, refresh without extra wakes, and cancel refunds.
- `connection_test.py --service` ([service witness](../../source/distribution/lab/user-entry/README.md#independent-service-clients)) and `connection_test.py --admission` ([admission witness](../../source/distribution/lab/user-entry/README.md#child-admission)): test multi-client v4 transport and child admission/reclamation used by the [independent Omega matrix](../../source/distribution/lab/matrix-composition/README.md) (`tools/boot-harness-rs/matrix_composition_test.py --omega` and `--upstream`). Normal F5 still runs the Rust stock matrix while `tools/boot-harness-rs/omega_desktop_test.py` tests the standalone Omega replacement.
