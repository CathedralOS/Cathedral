# Cathedral Rust lab

A bootable Rust OS lab for building and testing Cathedral's mechanisms while Omega
matures. `source/` holds the Omega implementation; this workspace mirrors its layers and
names as features land. This is an experimental kernel with explicit `unsafe` hardware
access and no claim to Omega's proof or safety guarantees.

Read the [implementation map](STATUS.md) for the integrated matrix desktop, test
coverage, limits, and next kernel steps. Before bundling,
[elf-limits](../tools/boot-harness-rs/elf-limits/build.omg) (`omega run --psi-work-budget 100000000 tools/boot-harness-rs/elf-limits/build.omg -- <elf>`) checks each user ELF's load-page
demand (including BSS) against the kernel's image-page cap so oversized providers fail at
build time with filename and page count instead of hitting QEMU as BAD_EXECUTABLE (this
does not replace kernel checks).

The [ARM64 portability proof](kernel/arch/isa/aarch64/README.md) runs the shared core on
a second CPU; the graphical desktop remains x86-64.

Desktop UI builds from
[`source/distribution/libraries/omega-ui`](../source/distribution/libraries/omega-ui/README.md):
build the supported Omega compiler in `build/omega-ui/compiler`, set `OMEGA_BIN`, or put
it on PATH (see [UI build guide](../tools/omega-ui/README.md#build)). Installed
[Background](../source/distribution/applications/background/README.md),
[Colors](../source/distribution/applications/colors/README.md),
[Notes](../source/distribution/applications/notes/README.md), and
[chooser](../source/distribution/applications/chooser/README.md) run as standalone Omega
processes using the [Omega runtime](../source/platform/libraries/user-runtime/README.md)
for scoped service transport (see [standalone build guide](../tools/omega-user/README.md)).
The kernel, matrix host, and remaining services stay Rust during this incremental move.

Press **F5** at the repository root, or run
`python tools/boot-harness-rs/run.py --release --window --fresh`. Boot opens a user
picker: NEW copies the template user, clicking a user enters its desktop, and the bottom
taskbar launches Notes, Colors, Split, Nested, or Omega UI. Use taskbar buttons to switch
apps, click an app to focus it, and click its upper-right X to close with draft
protection (Notes: F1 save/check, F2 reload; Colors: Enter). See
[controls and executable routes](distribution/README.md). Normal F5 starts fresh each
run, moving the old disk and receipt to `build/boot-harness-rs/before-fresh-*` before
seeding a new disk. Use **Cathedral: Resume Saved Lab in QEMU** (or omit `--fresh`) to
keep users, notes, and colors across runs; legacy lab templates are not a compatibility
target. `python tools/boot-harness-rs/desktop_test.py` tests this default desktop
(three independent Notes drafts, capacity refusal, switching, close) and writes QMP
input-latency upper bounds to `input-latency.json`. Add `--trace-storage --trace-input`
for provider I/O, storage, and compositor samples (see
[desktop timing interpretation](../tools/boot-harness-rs/README.md#ordinary-desktop-timings)).
`--soak CYCLES --nested-depth D` repeatedly enters nested desktops, edits/saves at the
bottom, tears down the subtree, and checks exact text, heap headroom, and zero provider
restarts. `--latency` measures picker, Notes, pointer, typing, and saves across three
Nested levels plus cold reopen (`--nested-depth 4` with `--latency` or
`--nested-desktop` adds a fourth level; `--pointer-stress --trace-storage` adds
continuous motion and recursive close diagnostics).

**Split** runs two saved Notes side by side. **DEEPER** enters another copy of Split in
a separate saved realm (blocked by unsaved drafts; unfunded levels show **NO ROOM** while
keeping live notes). `python tools/boot-harness-rs/desktop_test.py --deep --trace-storage`
tests this through F5 including close and cold reboot.

`python tools/boot-harness-rs/desktop_test.py --nested-desktop` tests three Nested
desktops, deepest Notes persistence, dirty-close protection, and repeated subtree cleanup
across reboot (use Fresh Lab so new users get current code at every depth).
`python tools/boot-harness-rs/nested_existing_test.py PATH_TO_SAVED_DISK --depth 4`
replays a saved disk untouched with its existing program snapshots and current kernel/
providers, expecting outer User 1 and compact chrome (see
[harness guide](../tools/boot-harness-rs/README.md#ordinary-desktop-timings)). The
default bottom bar is 80 pixels high; Settings adjusts bar height and spacing.

`python tools/boot-harness-rs/nested_failures_test.py PATH_TO_THREE_LEVEL_IMAGE` faults
the local picker, user, and background on disposable copies, checking bounded retries and
surviving outer drafts.
`python tools/boot-harness-rs/storage_capacity_test.py PATH_TO_ONE_USER_IMAGE` fills
quota on a disposable copy, verifying refused saves/close-save, sibling reads, reload,
and unchanged records after cold reboot (extent refusal is also host-tested in
`platform/libraries/database-objects/capacity_tests.rs`).

`python tools/boot-harness-rs/lifecycle_test.py PATH_TO_ONE_USER_IMAGE` injects invalid
code, early/post-admission app faults, and user-matrix CONFIGURE faults on disposable
copies, checking repeated recovery, healthy saves, and normal close (fault hooks are
absent from F5). Headless `--matrix-storage-test` also tests launch receipts, placement
rollback, broken control channels, and close/exit races.

`python tools/boot-harness-rs/launcher_recovery_test.py PATH_TO_ONE_USER_IMAGE` checks
local launcher restart while Notes holds a draft, retry exhaustion, pointer/keyboard
retries, repeated startup failure, fallback failure/exit, clean exit, owner stop/
revocation, layout control, and cold persistence on disposable copies.

`python tools/boot-harness-rs/management_test.py PATH_TO_ONE_USER_IMAGE` tests the
launcher's **END APP** dialog on a hung Notes process, Cancel actions, saved state,
recovered launcher, cold reboot, and refusal of ungranted endpoints, stale tickets, and
revoked manager rights on disposable copies.

Integrated proofs (run from repo root):
`python tools/boot-harness-rs/run.py --matrix-desktop-test --release` checks recursive
atomic presentation; `--matrix-storage-test --release` checks
[private root delegation](../source/platform/libraries/matrix/world/README.md); smoke
covers [combined IPC/IRQ/deadline waits](kernel/core/user_tasks/devices/README.md).

`python tools/boot-harness-rs/matrix_composition_test.py` tests an
[independent three-peer matrix](distribution/lab/matrix-composition/README.md) over real
IPC with no stock desktop or disk (add `--omega` for the Omega matrix, or `--upstream`
to run under a real parent with nested attenuation and teardown). The stock matrix now
runs its [close/loss decisions](../source/distribution/matrix/service/children/control/README.md),
[ticketed async launcher recovery](../source/distribution/matrix/service/children/recovery/README.md),
[launch orchestration](../source/distribution/matrix/service/children/launch/README.md),
and [local startup recovery](../source/distribution/matrix/service/children/startup/README.md)
in Omega while Rust keeps async IPC and task cleanup.

Split also includes a bounded masked capture demo (F5 -> user -> Split -> CAPTURE; HIDE
RIGHT hides presentation without blocking capture; see
[Split's guide](../source/distribution/applications/split/README.md)). `python tools/boot-harness-rs/desktop_test.py
--capture` verifies actual delivered pixels; `--capture-case ordinary|source|recipient|timeout`
selects normal delivery or disposable faults across fresh and cold boots.

Notes **F6** toggles cursor hiding for pointers in that keyboard's group.
`python tools/boot-harness-rs/desktop_test.py --cursor-preferences --trace-storage` tests
input while hidden, independent AUTO, target-exit restore, and Split-in-Split;
`--cursor-producer --trace-storage` tests a disposable AUTO invoking F6 on its own group
while physical input stays usable, both on fresh and cold boots.

## Start reading

For handoffs, read [TASKS_RUST.md](../TASKS_RUST.md) first for the default boot, recent
work, priorities, and test results.

Follow [boot main](kernel/boot/uefi/main.rs) for startup,
[the user-task session](kernel/core/user_tasks/user_tasks.rs) for kernel execution,
[desktop policy](distribution/desktop/session/shell/shell.rs) for distribution startup,
or [the Notes workflow](../source/distribution/applications/notes/app/session/session.omg)
for app input, storage, and drawing. The [composition map](distribution/README.md) links
binaries and IPC edges, and [discoverability](../wiki/architecture/discoverability.md)
explains how to keep these paths clear.

Public boundaries have clear owners: [kernel contracts](kernel/contracts/README.md)
define syscalls and grants, and [platform contracts](platform/contracts/README.md) define
service messages without importing providers.

Inside any subsystem folder, start at its named file (such as `memory/memory.rs`) for
state and dispatch, then read sibling modules. `mod.rs` holds only Rust module wiring and
vanishes in the Omega port; small leaves stay plain files.

## Layout

| Path | Responsibility / Omega counterpart |
| --- | --- |
| `kernel/boot/uefi/main.rs` | Visible orchestration of firmware entry and post-handoff kernel startup |
| `kernel/boot/uefi/firmware/firmware.rs` | UEFI crate adapter and memory-inventory policy |
| `kernel/boot/uefi/graphics.rs` | GOP snapshot before firmware handoff |
| `kernel/boot/uefi/startup.rs` | Admit a supplied initial program and its bounded launch grants |
| `kernel/boot/uefi/lab/lab.rs` | Smoke-only orchestration, fixtures and display recovery verification |
| `kernel/boot/uefi/memory.rs`, `handoff.rs` | Compose core frame policy with architecture mappings, then transfer boot state |
| `kernel/boot/uefi/interrupts.rs`, `diagnostics.rs` | Interrupt bring-up and serial/fatal reporting |
| `kernel/boot/uefi/heap.rs` | Heap installation; smoke-only heap verification |
| `kernel/boot/uefi/lab/kernel_tasks/kernel_tasks.rs`, `lab/kernel_tasks/lifecycle.rs` | Cooperative/preemptive workloads and dynamic lifecycle checks |
| `kernel/boot/uefi/lab/user_tasks/user_tasks.rs` | Ring-3 syscall, isolation, fault containment and admission rollback experiments |
| `kernel/boot/uefi/lab/applications.rs` | Run the bundled executable twice per session and check loading, private state, exit statuses and cleanup |
| `kernel/boot/uefi/lab/ipc/ipc.rs` | Compose explicit endpoint grants and check service/failure sessions |
| `kernel/core/user_tasks/lifecycle/supervision/supervision.rs` | Host-testable launch authority, child identity and outcome consumption |
| `kernel/core/user_tasks/time.rs` | Boot-issued clock grants and wrapping deadline comparisons |
| `kernel/boot/uefi/lab/supervision/supervision.rs` | Supply launch bounds and verify userspace recovery/cleanup |
| `kernel/boot/uefi/lab/supervision/watchdog.rs` | Verify hung-service cancellation, deadline wakeups and independent progress |
| `kernel/core/ipc/ipc.rs` | Process-local endpoint grants, dynamic channels, checked moves, queues and teardown |
| `kernel/boot/uefi/smoke/smoke.rs` | Test-only fault injection and QEMU result reporting |
| `kernel/core/memory/inventory.rs` | Core-owned memory inventory validated at firmware handoff; internal kernel data |
| `kernel/contracts/user.rs` | Shared experimental entry/syscall constants for kernel and user runtime |
| `kernel/contracts/memory.rs`, `kernel/core/user_tasks/memory/regions/regions.rs` | Page-object grants, quotas, sealing and reader lifetime |
| `kernel/core/user_tasks/memory/memory.rs` | Boot-stack frame ownership, mapping changes and cleanup |
| `../source/distribution/lab/memory/` | Pure-Omega private allocation, shared leases and permission-fault exercises |
| `../source/distribution/lab/rendering/`, [investigation](../source/distribution/lab/rendering/README.md) | Pure-Omega checked row delegation versus page-backed flattened composition, host costs and guest bounds probes |
| `kernel/contracts/framebuffer.rs` | Kernel framebuffer aperture, geometry and DISPLAY_INFO record |
| `platform/contracts/display/display.rs` | Userspace drawing requests; sibling files own composition, pointers and focus |
| `platform/libraries/block-device/lib.rs`, `platform/contracts/storage.rs` | Experimental block durability and private-object messages |
| `platform/drivers/ata-pio/` | Userspace bounded PIO driver for a dedicated QEMU data disk |
| `platform/services/storage/` | Private object provider: the disk grant, engine recovery, two private roots and sealed attachments |
| `platform/libraries/storage-volume/`, `distribution/lab/volume/` | Shared envelope and byte/sector adapter; separate transport and guest engine proofs |
| `platform/libraries/database-objects/` | Numbered objects over immutable content: shared chunks, cheap copies, pins and collection |
| `platform/contracts/input/input.rs` | Experimental physical-key events, independent of scan codes or UI policy |
| `platform/contracts/display/pointer.rs` | Experimental logical pointers, source updates, capture and scoped synthetic leases |
| `platform/contracts/display/interaction.rs` | Experimental attenuated keyboard focus and cross-process child placement |
| `kernel/core/memory/memory.rs` | Bootstrap frame accounting and reclaiming bitmap over usable RAM, corresponding to the resource work in `source/kernel/core/` |
| `kernel/core/memory/heap.rs`, `kernel/core/scheduler/scheduler.rs`, `kernel/core/kernel_tasks/kernel_tasks.rs` | IRQ-safe heap, pure scheduling policy, task admission and context/stack lifetime management |
| `kernel/core/user_tasks/user_tasks.rs` | Experimental user-task lifetime, checked diagnostic syscalls and outcomes |
| `kernel/core/user_tasks/admission/elf/elf.rs` | Bounded, host-testable ELF64 preflight before physical admission |
| `kernel/core/user_tasks/devices/devices.rs` | [Register/IRQ grants and driver replacement](kernel/core/user_tasks/devices/README.md), paired with the syscall/board entrances |
| `../source/distribution/lab/devices/` | Pure-Omega userspace serial loopback, authority rejection, masked interrupts, fault/restart and blocked cancellation |
| `platform/drivers/uart_16550/` | Userspace interrupt protocol plus polling serial diagnostics, corresponding to `source/platform/drivers/uart_16550/` |
| `platform/libraries/user-runtime/` | Entry stub, syscall and protocol clients, linker script and optional funded heap |
| `platform/services/display/` | Separately compiled userspace provider for linear framebuffer drawing |
| `platform/services/input/` | Userspace PS/2 configuration, keyboard/mouse decoding and IPC event delivery |
| `distribution/matrix/contracts/` | Shared stock matrix wire contracts used by remaining Rust crates; the stock matrix and matrix world library live in [source/distribution/matrix/](../source/distribution/matrix/README.md) and [source/platform/libraries/matrix/world/](../source/platform/libraries/matrix/world/README.md) |
| `kernel/core/ipc/link.rs` | Boot-approved peer graph without lifecycle rights |
| `../source/distribution/lab/display/` | Pure-Omega display smoke lab (test-pattern layout, client, direct service, and framebuffer probes) |
| `../source/distribution/lab/supervision/` | Pure-Omega userspace restart policy, persistent client, watchdog, sibling, link, and CPU-budget fixture roles |
| `distribution/lab/channels/` | [Ordinary parent/worker channels](distribution/lab/channels/README.md), endpoint transfer and reclamation |
| `../source/distribution/lab/ipc/` | Pure-Omega client, echo service and hostile IPC fixture roles in a standalone ELF |
| `distribution/lab/hello/` | Independently compiled `no_std` program exercising initialized data, BSS, yields and writes |
| `kernel/arch/lib.rs`, `kernel/arch/isa/isa.rs` | Explicit interface and compile-time CPU selection; [machine boundary and ownership](kernel/arch/README.md) |
| `kernel/arch/board/board.rs` | Actual board device selection; PC ATA/PS2/PIC/PIT and virt PL011/GICv2 adapters |
| `kernel/core/user_tasks/address_space/address_space.rs` | Shared image layout with the stack an image declares, frame ledger, construction rollback, checked copies and borrowed region mappings |
| `kernel/arch/isa/aarch64/` | EL1/EL0 paging, guarded task stacks, contexts, architectural timer and headless portability proof; [scope and commands](kernel/arch/isa/aarch64/README.md) |
| `kernel/arch/isa/x86/` | Shared x86 instructions; PC controller policy lives in `arch/board/pc/` |
| `kernel/arch/isa/x86_64/` | Paging, dynamic guarded stack mapping/teardown, CPU contexts, GDT/TSS/IDT and interrupt stubs, using the `x86_64` crate |
| `kernel/arch/isa/x86_64/user/user.rs` | CR3 entry/return policy; `memory/memory.rs` implements translation operations |
| `distribution/profile.json` | Built-in distribution composition consumed by the boot harness |
| `../tools/boot-harness-rs/` | Host build, QEMU launch and smoke verification |

Guest code and shared libraries are `no_std` (the rendering host benchmark uses `std`).
Core is host-testable with no firmware dependency; its hardware modules opt into `unsafe`
and depend on `kernel/arch/`; drivers never depend on core internals; boot wires
everything together. Bootstrap UART stays privileged while display, input, and storage
run in userspace. `omega run --psi-work-budget 100000000 tools/source-layout/build.omg` enforces layer imports so
`distribution/` stays replaceable without platform or kernel imports. `kernel/arch/`
groups Rust hardware code; both x86-64 and AArch64 boot via UEFI (`uefi` crate; shared
x86 helpers do not mean a 32-bit kernel). `foundation/` and desktop packages appear only
when their first code lands.

## Run

Prerequisites: Rustup, Python 3.10+, QEMU, and OVMF. The workspace pins Rust 1.94.0 with
`x86_64` / `aarch64` `unknown-uefi` and `unknown-none` targets (installed by Rustup when
running Cargo inside `source-rs/`), locked in `Cargo.lock` with no nightly features. Commands
below run x86-64; see [ARM64 runner](kernel/arch/isa/aarch64/README.md) for ARM64.

From the repository root:

```text
python tools/boot-harness-rs/run.py --build-only
python tools/boot-harness-rs/run.py --smoke
python tools/boot-harness-rs/run.py --kernel-only --smoke
python tools/boot-harness-rs/run.py --window
python tools/boot-harness-rs/run.py
```

The last command boots the desktop on serial stdio (services block when idle; Ctrl+C
exits; `--window` opens display).
`python tools/boot-harness-rs/startup_test.py PATH_TO_ONE_USER_IMAGE` tests missing login
paths, bad/crashing pickers, transient refusal recovery, and manual retry on disposable
copies.

`python tools/boot-harness-rs/provider_startup_test.py PATH_TO_ONE_USER_IMAGE` tests
crashed/hung/bad storage startup, damaged headers, live input while waiting, and manual
retry.

`python tools/boot-harness-rs/provider_live_test.py PATH_TO_ONE_USER_IMAGE` injects
precommit/lost-reply stalls into F5 storage while Notes holds a draft, checking
reconciliation, readiness timeout, exhausted retries, offline editing/close protection,
and cold reopen on a disposable copy (`--case precommit`, `postcommit`, `exhausted`, or
`readiness-stall`).

`python tools/boot-harness-rs/bootstrap_test.py PATH_TO_ONE_USER_IMAGE` runs 30 cases on
disposable copies testing display/root/input death, stalls, bad setup vs. bad INFO/HEALTH,
admission refusal, single vs. persistent retries, byte-identical storage on exhaustion,
resource/notification rollback, refused scene/input calls on bootstrap display control,
input readiness, source validation, and restart screen.

`python tools/boot-harness-rs/desktop_test.py` drives F5 over QMP using Python stdlib and
checks scanout. Add `--nested-desktop --pointer-stress --interaction-delay --timeout 240`
for three nested desktops with continuous pointer motion, 5-second upstream poll/image/
publication stalls, a 2-second outer storage stall during app close (requiring acceptance
within grace), mismatched poll replies, local child polling, draft survival, and subtree
cleanup (`interaction-delay` is absent from F5).

Omega matrix parent-boundary tests (no fixture hooks inside the Omega child):
- `python tools/boot-harness-rs/omega_parent_poll_test.py`: holds Omega user's poll,
  requires HEALTH before release, verifies one queued key and cold persistence.
- `python tools/boot-harness-rs/omega_parent_image_test.py`: guest F5 holds an image
  while HEALTH and input continue, checking cold Notes text.
- `python tools/boot-harness-rs/omega_loss_test.py` (with `--nested`, parent-only
  `loss-query-probe`): asks LOSS during a held image—dirty Notes refuses close, saved
  Notes reports clean before release, checked across cold boot.
- `python tools/boot-harness-rs/omega_parent_batch_test.py`: guest F3 holds/refuses a
  commit while HEALTH/input continue, requiring abort before replacement publishes.
- `python tools/boot-harness-rs/omega_selection_test.py`: holds a switch commit while
  HEALTH/input continue and checks refusal preserving both apps; `--cancel before`,
  `--cancel late` (F6), and `--cancel nested` (F7 across two intermediate Omega matrices)
  test LOSS BUSY, STOP waiting for abort/restore/cleanup, forwarded timeout without
  retrying STOP, and subsequent storage replies after late replies drain.
- `python tools/boot-harness-rs/omega_fallback_test.py --mode complete`, `--mode refuse`,
  or `--mode cancel`: closes Colors while parent holds the scene revealing Notes,
  checking slot reservation, saved data, slot reuse, and cold reopen.
- `python tools/boot-harness-rs/omega_storage_test.py` (F2 fixture key; `--nested` adds
  another desktop): holds sealed storage publication while HEALTH/input run, verifying
  repeated saves, slot reuse, and cold reopen.
- `python tools/boot-harness-rs/omega_layout_test.py --mode complete`, `--mode refuse`,
  `--mode cancel` and `omega_layout_fault_test.py --mode controller` (plus `--owner-read`,
  7 F2 presses holding RUN_OBJECT across two input polls) or `--mode ancestor` (F1/F8
  parent keys): holds layout COMMIT while testing settings apply, refusal, cancel,
  launcher replacement, and view-grant replacement without restoring old controller rights.
- `python tools/boot-harness-rs/omega_launch_test.py` (`--invalid`, `--regrant`,
  `--binding`; 1-6 F2 presses in Rust fixture): holds executable reads and binding
  refreshes during launches while HEALTH/input run; ordinary child construction and owner
  RUN_OBJECT now yield across turns (catalogue RUN, setup, first provider handshakes,
  shared failure cleanup, and shutdown drains still wait).
- `python tools/boot-harness-rs/omega_construction_test.py --mode health`, `--mode stop`,
  `--mode regrant`, `--mode requester` (optional `--rounds 4`, using
  [lab composition](../source/distribution/lab/matrix-construction/README.md) with a
  1-second observation window and zero kernel hooks): tests HEALTH, two input polls,
  cancellation, regrant, requester replacement, slot reuse, resource baselines, and cold
  persistence.
- `python tools/boot-harness-rs/omega_launch_scene_test.py` (plus `--cancel`): holds
  new-app scene commit while HEALTH/input continue, verifying refusal reclaims only new
  Colors, cancel restores old scene before cleanup, and drafts survive reboot.
- `python tools/boot-harness-rs/omega_funding_test.py` (`--refuse`, `--regrant`,
  `--nested`, parent `funding-delay` with F2): holds FUND during nested-OS launch while
  HEALTH, input, and Notes updates continue, checking refusal, regrant, and cold reopen.
- `python tools/boot-harness-rs/omega_display_wait_test.py`: tests root-compositor waits
  on images, commits, rects, and pointers while root HEALTH and hardware input continue
  (test-only probes; lifecycle waits remain).
- `python tools/boot-harness-rs/omega_desktop_test.py --rust-user`: tests an Omega root
  with Rust user/nested matrices via `desktop-host` across full desktop and cold reopen.

`--release` builds optimized binaries; `--memory 256` sets guest RAM in MiB. Smoke mode
has a 30-second deadline, checks ordered serial milestones and QEMU debug-exit (disabled
in normal boots), and fails on panic, reset, or hang. Ordinary boots build `startup.initial`
and `startup.launches`; smoke builds `user_programs` and passes ELFs via `bundled-user`.
`--kernel-only` omits user ELFs (usable with `--smoke` for raw user-isolation checks).
Guest boots load no executables from disk or network, boot has no Cargo dependency on
distribution, and Cargo tracks artifact paths/contents via build scripts.

Test real hardware exceptions separately:

```text
python tools/boot-harness-rs/run.py --smoke --fault guard
python tools/boot-harness-rs/run.py --smoke --fault invalid-opcode
python tools/boot-harness-rs/run.py --smoke --fault double-fault
```

These check vector, debug-exit, CR2/error bits (guard), and dedicated emergency stack
(double-fault), halting before timer setup; normal builds exclude smoke code.

The runner finds QEMU on PATH or default Windows paths (override with `QEMU`) and locates
OVMF (override with `OVMF`, or `OVMF_CODE` + `OVMF_VARS`), copying fresh firmware vars
each run. Outputs live under `build/boot-harness-rs/` (smoke log at
`build/boot-harness-rs/smoke/serial.log`).

From `source-rs/`:

```text
cargo test --locked
omega run --psi-work-budget 100000000 --run-allow ProgramLaunch --run-program /tools/rustfmt "$(rustup which rustfmt)" --run-program-read source-rs/kernel --run-program-read source-rs/platform ../tools/source-layout/format-rust/build.omg -- --check
cargo check-uefi
cargo build-uefi
cargo build --locked --package cathedral-hello --target x86_64-unknown-none
cargo check-userspace
```

Default members host-test contracts, core, storage, input decoding, fonts, and rendering.
`check-uefi` checks kernel crates (UEFI target) and `check-userspace` checks user crates
(freestanding ELF target); `cargo build-uefi` builds a standalone kernel (use the Python
harness for composed images or add `smoke-test`). Run Cargo inside `source-rs/` so
toolchain, aliases, and linker paths apply. x86-64 uses SysV and AArch64 uses AAPCS64
via the runtime entry stub.

## Current milestone

QEMU q35, single qemu64 CPU, software emulation, 128 MiB RAM by default:

1. Enter UEFI via OVMF and log over COM1.
2. Snapshot firmware memory map and call ExitBootServices via `uefi`.
3. Mask IRQs and copy map into a fixed-capacity inventory.
4. Reject overlapping, unaligned, overflowing, or oversized inventories.
5. Hand inventory to core's frame allocator, skipping reserved memory and page zero.
6. Deep-copy active 4-level page tables into owned frames (<=4,096 table pages), failing
   on exhaustion, missing NX/LA57/PCID, or collisions.
7. Map guarded 64-KiB kernel stack, four guarded 16-KiB emergency stacks, 256-KiB heap,
   and an unbacked virtual branch for task stacks (all NX).
8. Load owned CR3, enable WP/NX, switch stacks, and check RSP range.
9. Load GDT/TSS and 256-entry IDT with separate emergency stacks for #DF, NMI, #MC, and
   IRQs; test `int3` return.
10. Initialize reclaiming heap; smoke tests alignment, exhaustion, `Vec`/`Box`, and frees.
11. Start 100-Hz PIC/PIT timer; take three ticks and verify IRQ stack.
12. Enable bitmap frame reclamation (early boot stays reserved); run two cooperative
    kernel tasks (yield, sleep, wake, exit) with guarded stack alloc/free.
13. Preempt two spinning tasks under heap load, checking preserved GPR/SSE/x87/MXCSR and
    mutual progress across real timer switches.
14. Fail stack admission at all 19 boundaries (including partial tables) and heap-exhaust
    context admission with live peers, verifying full rollback.
15. Spawn and retire 128 dynamic kernel tasks across two sessions beside a spinner,
    checking limits, stale IDs, guards/canaries, and exact heap/frame baselines.
16. Build sparse user roots keeping supervisor-only image/heap/entry stacks; enter ring 3
    with RX code, RW/NX data, guarded 32-KiB stack, switching back to kernel CR3 on trap.
17. Test `int 0x80` write/yield/exit, bad calls/pointers/guards/lengths, binary copies,
    and user preemption preserving private data and FP state.
18. Contain 10 user faults (kernel read, CLI, port I/O, code write, stack exec, guard
    write, privileged int, #UD, alias read, CLI with bad RSP), checking metadata, peer
    progress, and full cleanup.
19. Fail every physical-frame admission boundary across two user tasks, restoring heap
    and frame baselines.
20. Load and validate ELF into two isolated roots with RX text, RO/NX rodata, RW/NX
    data/BSS, run via user runtime with distinct args, and collect exit statuses.
21. Repeat with fresh instances to verify zeroed BSS, private state across yields, and
    cross-page/cross-limit writes.
22. Reject malformed ELF beside a valid peer and fail every ELF frame-admission boundary
    with full cleanup.
23. Run 32 request/reply IPC echoes across two sessions on boot-granted endpoints,
    verifying rights, raw-name denial, closed handles, and blocking.
24. Revoke endpoints or exit/fault senders while receivers block, verifying errors and
    full cleanup.
25. Fill queues, reject bad/RO/cross-page/short copyouts without losing messages, and
    drain after sender exit.
26. Restart a crashing echo service 32 times from a userspace supervisor while a client
    reconnects and verifies stale grants.
27. Test supervisor-exit cancellation, 64-bit exit statuses, bad wait buffers, and
    repeated failed spawns beside live peers.
28. Recover four blocked and four spinning services via clock deadlines and cancellation
    while an observer progresses, checking stale grants and full cleanup.
29. Test completed-outcome precedence, clock copyout, and timer wakes when all user tasks
    block.
30. Allocate private pages and seal shared buffers to authorized peers, checking write/NX
    faults, quotas, stale handles, peer death, pinned readers, zeroing/reuse, rollback,
    and full cleanup.
31. Grant GOP framebuffer to an isolated display provider, draw a pattern, fault/restart
    it, reconnect/redraw while an observer runs, and test ungranted denial, NX, guards,
    copy checks, and all admission failures.
32. Print `CATHEDRAL_RS_BOOT_OK`, then idle or exit smoke QEMU.

Only ordinary conventional RAM enters the allocator (<=256 descriptors, fail closed);
loader, Boot Services, runtime, ACPI, MMIO, hot-plug, and specific-purpose regions stay
reserved. Core accounts for physical frames while arch accesses them; inherited identity
aliases and firmware tables remain reserved for bootstrap. The heap uses
`linked_list_allocator` under an IRQ-masked lock (fatal/NMI handlers never allocate).
Timer, yield, and syscall stubs save GPRs, return frames, and x87/MMX/SSE (qemu64 has no
AVX) onto heap-stored task contexts before running an allocation-free scheduler callback.
Tasks exit cleanly through the boot context, unmapping 64-KiB stacks in dedicated 2-MiB
slots, detaching empty tables, flushing TLB, and freeing frames. Exception stubs
normalize error codes; vector 48 handles cooperative yields; unexpected IRQs report 255.

Kernel tasks support 1-64 trusted tasks (default 8) with optional frame budgets via
`kernel_tasks::spawn(fn())` returning generational `TaskId` (`is_alive`, normal return;
no joins, closures, cancel, or panic recovery). They share an address space with guard
pages (no SMP or capability wall). Context admission returns `OutOfHeap` cleanly on
exhaustion. The scheduler separates task state from
[hierarchical turn selection](kernel/core/scheduler/README.md): flat round-robin for
kernel tasks, nested launch-tree turns for user tasks, with IRQ-masked state and no heap
locks across yields (preemption verified with a negative control).

CPU subtree smoke compares 1 vs. 3 userspace spinners against an outside account,
keeping combined turns bounded by their owner. The
[measured-budget extension](kernel/core/scheduler/README.md#measured-execution-and-configuration)
charges partial turns, spawns, page ops, and cleanup; `cpu_budget_us` sets burst and
`allowance / 100,000` continuous refill (0 inherits ancestors), gating exhausted subtrees
with debt surviving restarts (no hard deadlines, reservations, virtual cores, or call
donation yet).

## User-mode experiment

User sessions run 1-8 tasks (assembly probes or static ELFs) in isolated roots with no
firmware identity map, retaining only supervisor-only kernel image, stacks, and context
heap for entry/return. Global PTEs are disabled so CR3 switches flush translations. This
is architectural privilege containment on qemu64, not speculative-execution mitigation.
[Kernel image protection](kernel/arch/memory/README.md) enforces section permissions and
NX physical aliases per the
[Intel system programming manual](https://www.intel.com/content/www/us/en/developer/articles/technical/intel-sdm.html).

Temporary ABI: `int 0x80`, RAX call/return, RDI/RSI/RDX arguments, all other GPRs and FP
preserved, clean initial regs/FP and IOPL 0:

| Call | Arguments | Result |
| --- | --- | --- |
| 0: diagnostic write | Address, byte count | Count copied, or negative error |
| 1: yield | None | 0 |
| 2: exit | Status | Task cannot resume; status recorded for boot |
| 3: IPC handle | Local grant index | Already-installed ticket, or negative error |
| 4: IPC send | Ticket, address, length | Bytes queued, or negative error; never blocks |
| 5: IPC receive | Ticket, address, capacity | Bytes copied, or negative error; blocks on empty |
| 6: IPC revoke | Revoke ticket | 0, or negative error |
| 7: task launch grant | Caller-local launch index (0 for bootstrap) | Caller's boot-issued launch ticket |
| 8: task spawn | Launch ticket, ordinary argument | Child ticket after admission, or error |
| 9: task wait | Child ticket, destination, exactly 40 bytes | 0 after copying and consuming reaped outcome; blocks if live |
| 10: task port grant | Caller-local connection-port index (0 for bootstrap) | Designated peer's boot-issued port ticket |
| 11: task connect | Port ticket | First of two newly accepted local IPC grant indices |
| 12: clock read | Clock ticket, destination, exactly 8 bytes | 0 after copying the boot-local tick count |
| 13: task cancel | Child ticket | 0 after reclamation; leaves the outcome collectible |
| 14: task wait until | Child ticket, 40-byte destination, absolute deadline | Wait result, or `TIMED_OUT` (-110); requires a clock grant |
| 15: clock grant | None | Caller's boot-issued clock ticket, or `DENIED` |
| 16: display info | Destination, exactly 48 bytes | Boot-installed mapping geometry, or `DENIED` when no display grant |
| 17: keyboard read | 0: nonblocking, 1: wait | Raw keyboard byte or `512 | mouse_byte`, 256 on data loss, `WOULD_BLOCK` or `DENIED` |
| 18: keyboard write | 0: data or 1: command, byte | 0, `WOULD_BLOCK`, `INVALID_ARGUMENT` or `DENIED` |
| 19: IPC receive until | Ticket, 64-byte destination, absolute deadline | Bytes copied or error; requires clock access |
| 20: keyboard read until | Absolute deadline | Raw byte/loss or `TIMED_OUT`; requires keyboard and clock access |
| 21: peer link grant | Caller-local link index | Boot-approved connection ticket, no task control |
| 22: peer link connect | Link ticket | First of two accepted local IPC indices |
| 23: IPC wait two | Two receive tickets, absolute deadline | Index 0/1 ready, or error; requires clock, consumes no data |
| 24: Disk register read | Fixed register index 1?8 | One byte; exclusive disk grant required |
| 25: Disk register write | Fixed register index, byte | Whitelisted PIO command/configuration only |
| 26: Disk transfer | Buffer, direction (0 read / 1 write), length 512 | Checked full buffer before bounded single-sector I/O |
| 27: Memory allocate | Page count | Zeroed private RW/NX region handle, within explicit budget |
| 28: Memory address | Region handle | Caller-owned or accepted mapping address |
| 29: Memory release | Region handle | Remove caller mapping; owner waits for peer completion/death |
| 30: Memory seal | Region handle, link token | Irreversibly remove WRITE and offer to that live service |
| 31: Memory map | Producer-local offer, service link | Accept authorized RO/NX lease and return a fresh local reader handle |
| 32: Memory pages | Region handle | Caller-owned or accepted region page count |
| 33: IPC wait many | Pointer to 1-8 LE u64 receive tickets, count, absolute deadline | Ready index or error; validates the copied array and all receive rights, consumes no data, requires clock |
| 34: IPC create | 16-byte writable destination, 0, 0 | 0 after installing local send/receive handles; `NO_MEMORY` at quota |
| 35: IPC close | Local handle, 0, 0 | 0 after dropping the grant; copied handles become stale |
| 36: IPC send capability | Destination handle, 80-byte packet, 0 | Payload length after atomic one-endpoint move into the queue |
| 37: IPC receive capability | Receive handle, writable 80-byte packet, 0 | Payload length and optional installed handle; blocks on empty |
| 38: task spawn with endpoints | Launch grant, 56-byte request, 0 | Child ticket after admitting and moving the whole initial bundle; failure retains all source grants |
| 39: initial environment | Writable 48-byte destination, 0, 0 | 0 after copying count and up to five initial local endpoint names; never reinstalls grants |
| 40: task spawn with launch loans | Launch grant, 152-byte request, 0 | Child ticket after atomic endpoint moves and selected idle launch loans; failure retains all grants |
| 41: IPC budget | Writable 32-byte destination, 0, 0 | 0 after copying caller-local channel limit/charge and dynamic handle limit/charge as four LE u64 words |
| 42: CPU read | Local clock grant, 0, 0 | Caller-local direct CPU microseconds |
| 43/44: resource budget/assignment | Local output or owned idle launch and limits | [Conserved page/IPC quotas](kernel/core/user_tasks/resources/README.md) |
| 45-53: executable and process admission | Caller-local executable/launch grants | [Catalogue, funded reservations, code staging and idle CPU limits](kernel/core/user_tasks/admission/pool/README.md) |
| 54: physical budget | Writable 16-byte destination, 0, 0 | Caller-local reserved and charged physical frames as two LE u64 words |
| 55: physical assignment | Owned idle launch, requested frame reservation, 0 | Conserving reassignment; BUSY if a live charge would lose funding |
| 89: begin child admission | Owned launch, 176-byte spawn-tree record, 0 | Fresh owner-local receipt; parent keeps running |
| 90: collect child admission | Receipt, writable 16-byte result, cancel (0 or 1) | `WOULD_BLOCK`, or 0 after copying `[status, child]` and consuming the receipt |
| 91: begin child cancellation | Child ticket, zero, zero | 0 after requesting retirement; does not wait for physical cleanup |
| 92: try child wait | Child ticket, writable exit record, 40 bytes | `WOULD_BLOCK`, or 0 after copying and consuming the reclaimed outcome |

Async admission shares construction, funding, and final checks with blocking spawn (one
receipt per launch; pending or uncollected receipts block reuse/lending; bad copyout keeps
the result collectible; pre-publish cancel rolls back, while post-publish collection
returns the child; owner exit discards receipts; callers poll with no receipt wait yet).

Diagnostic write copies up to 256 bytes within one mapped user page via physical backing
(-14 bad address, -22 bad length, -38 unknown call, -5 sink error; zero-length still
checks address; lab-only sink). User faults record outcomes while kernel faults, NMI,
double fault, and machine check are fatal. Exit/fault returns to boot to free tables and
backing without allocating inside traps. Dynamic linking, executable discovery, admission
proofs, dynamic devices, and mixed kernel/user sessions are not implemented.

## Executable loading experiment

[ELF preflight](kernel/core/user_tasks/admission/elf/elf.rs) accepts little-endian ELF64,
SysV ABI 0, `ET_EXEC` for x86-64 or AArch64: <=4 MiB file, <=16 program headers, <=8 load
segments, <=80 image pages, 4-KiB aligned in file and RAM inside the 1-MiB window at
`0x8000000000`, non-overlapping, W^X, readable, entry in file-backed executable bytes,
plus a guarded 4-page stack at base + 2 MiB with zeroed BSS/tails. Only `PT_NULL` and one
NX `PT_GNU_STACK` are allowed beyond load segments (no interpreter, dynamic linking, TLS,
or sections), per [ELF program headers](https://gabi.xinuos.com/elf/08-pheader.html).

[user-runtime](platform/libraries/user-runtime/lib.rs) provides `entry!`, `write`
(splitting at 256 bytes and page edges), `yield_now`, `exit` (panic exits 255, no unwind),
and optional `heap` ([database proof](distribution/lab/database/README.md)).
[hello](distribution/lab/hello/main.rs) tests multi-page BSS, private data, and exit
status with a custom linker script. The
[kernel design](../wiki/design/part_5_lifecycle/04_kernel_architecture.md) isolates
unproved apps in hardware; proved component defaults stay open in
[`OWNER_QUESTIONS.md`](../OWNER_QUESTIONS.md).

## Capability IPC experiment

[kernel IPC](kernel/core/ipc/ipc.rs) runs local checks, transfer reservations, and commit
over 32 boot slots ([bootstrap.rs](kernel/core/ipc/bootstrap.rs)) and 32 dynamic channels
([channels.rs](kernel/core/ipc/channels.rs)), each one-way with one 64-byte slot (boot
channels may also assign a revoke holder; no service names or PID routing).

[grants.rs](kernel/core/ipc/grants.rs) resolves process-local names by trapping task (no
global IDs; copying numbers grants nothing; closed/moved names stay stale across slot
restarts; `IPC_HANDLE` lists boot grants only, while `ipc::channel()` and
`Handle::receive_with()` return dynamic endpoints).

See [ordinary-app channels](distribution/lab/channels/README.md) for creation, quotas,
moves, and proofs:

```powershell
python tools/boot-harness-rs/run.py --ipc-test --timeout 90
python tools/boot-harness-rs/control_lifecycle_test.py
python tools/boot-harness-rs/control_failure_test.py --mode split
python tools/boot-harness-rs/control_failure_test.py --mode matrix
```

The lifecycle test delays Notes LOSS to check live input, rejection of a stale clean
answer after edits, saving, close, and UI presenter shared control; failure tests cut
control to Split or nested desktop while descendants keep saving and uncertain closes
fail (both check cold reopen without enabling faults in F5).

`send_with` validates inputs and recipient space before moving one dynamic endpoint
(failure keeps ownership; success invalidates sender's name and `receive_with` installs a
local name after checking its 80-byte `[len, attach, 64B]` output, staged 128-byte
aligned; plain receive returns `TOO_SMALL` and keeps the message; boot handles cannot
move and dynamic ones cannot yet copy or independently revoke).

Each launch account reserves four channels by default (`ipc_channels` 0..32) inside the
36-channel pool (checked upfront against overcommit).
[Accounting](kernel/core/ipc/budget/budget.rs) charges the creator across moves, death,
and restarts until both ends close; recipients pay dynamic handle slots (<=24 including
escrow). [`ipc::budget()`](platform/libraries/user-runtime/ipc/budget.rs) reads caller
limits/charges; owners can subdivide reservations via launch grants.

Send returns `WOULD_BLOCK` (-11) when full; receive validates full destination first
(wrappers stage cross-page slices; short buffers keep messages; empty messages allowed;
zero runtime allocation). Sender close drains before `PEER_CLOSED` (-32); receiver close
drops queued payloads and attachments; boot revoke drops queues and returns `REVOKED`
(-125); wrong rights return `DENIED` (-13), unknown names `BAD_HANDLE` (-9). Dynamic
slots reuse after both ends close while names never repeat. Production transport remains
open in [`OWNER_QUESTIONS.md`](../OWNER_QUESTIONS.md).

### Deadline receives

`Handle::receive_until` needs clock rights, checks buffer/rights before expiry (ready,
revoked, or closed wins over `TIMED_OUT`), and wakes via timer even when all tasks block.
Timeout cancels only that receive—callers must drain late replies or replace links.
`keyboard::read_until` follows the same rule with the exclusive keyboard grant (idle
replies mean a completed timed read, not a hang).

### Peer links and readiness

Boot can wire request/reply links between child slots independently of launch owners:
both live peers must accept each instance, tickets grant connect-only rights, replacement
drops old data/tickets while keeping unrelated links intact. `ipc::wait_two` validates
both handles, returns the first ready index without consuming data (or `TIMED_OUT`), and
wakes on timers when all tasks block so providers prioritize control over data.

## Sealed objects over ordinary IPC

[Memory guide](kernel/core/user_tasks/memory/README.md) defines `Private::freeze`,
`Handle::send_memory`, and `receive_memory` (copied unmapped read rights, optional RO/NX
mappings, queued quotas, retained sponsor funding), verified on both CPUs and used for
zero-copy matrix desktop bitmaps.

## Userspace supervision experiment

Sessions allow up to 11 launch grants (within 12 tasks and 32 boot endpoints), each
binding one child slot, fixed executable, first arg, peer, and frame cap to a supervisor
and connection port (userspace passes the second arg and up to five dynamic endpoints;
launch loans move owner and peer together; no arbitrary images or device grants).

`task::Launch::spawn` parks its caller and runs on the boot stack (preallocated metadata;
fresh local names reserved upfront; active/uncollected child returns `BUSY` (-16), bad
ELF `BAD_EXECUTABLE` (-8), frame failure `NO_MEMORY` (-12) with rollback; `Launch::at(index)`
and `Port::at(index)` pick grants, `bootstrap()` picks 0). `Launch::spawn_with(argument, endpoints)`
moves up to five endpoints atomically (see
[startup environment](distribution/lab/channels/README.md#initial-child-environment) for
`entry_with_environment!`); `Launch::spawn_tree(argument, endpoints, launches)` also
lends idle launches ([recursive admission](distribution/lab/channels/README.md#recursive-child-admission),
[implementation map](STATUS.md)).

Children receive request-receive and reply-send handles; designated peers stay hidden
until `task::Port::connect` accepts that instance (second connect returns `BUSY`, dead
child fails, old tickets die on restart while unrelated links survive).

`task::Child::wait` blocks until reclamation (which stays ahead of peer scheduling) and
copies a 40-byte outcome (`[kind(0 exit/1 fault/2 cancel), status/vec, err, addr, rip]`,
wrapped as `task::Outcome`; bad buffers preserve it; duplicates fail). Distribution
decides restarts (fixture tests 32 crash cycles, `PEER_CLOSED`, stolen/stale tickets,
64-bit statuses, bad copyouts, supervisor faults, bad ELFs, frame caps 0/1/10, and exact
heap/frame baselines). Supervisor exit/fault abruptly tears down owned subtrees and
returns budgets to surviving lenders (no orphan adoption; see
[`OWNER_QUESTIONS.md`](../OWNER_QUESTIONS.md)).

### Deadline waits and hung-service recovery

Boot grants clock access via `Config::clock_readers` (local tickets; `time::now` copies a
64-bit nominal 100-Hz PIT counter without confining RDTSC). `time::after` builds wrapping
deadlines up to `2^63 - 1` ticks (exact half-cycle rejected). `Child::wait_until` returns
`TIMED_OUT` without touching live children when no outcome is ready.

`Child::cancel` abruptly tears down an owned child and waits for cleanup (`Cancelled`
outcome, `PEER_CLOSED` to peers, idempotent, preserves prior outcomes);
`Child::cancel_begin` submits retirement nonblockingly (authority drops before next user
entry; frames free in batches) paired with clockless `Child::try_wait` (`None` or
`Some(outcome)`), while `cancel` and `wait` stay blocking. Watchdog fixture tests four
blocked and four spinning services across eight recoveries with observer progress,
unauthorized/stale cancels, bad clock buffers, and all-blocked sessions.

## Userspace display experiment

UEFI snapshots GOP before `ExitBootServices` (preferring 1024x768 RGB/BGR; page-aligned
<=16 MiB aperture; no bitmask/BLT; excluded from RAM allocation). Boot binds it to at
most one supervised child (mapped on x86-64 at `0x0000_0080_0800_0000`, RW/NX/UC via PAT
index 3, guarded; device pages borrowed and excluded from RAM syscalls; `display::mapping`
reports 6 u64 geometry words; teardown clears translations before restart).

`platform/services/display` is a standalone ELF accepting 48-byte packets
`(operation, x, y, width, height, color)` for info (0), clear (1), and rect (2,
`0xRRGGBB`), plus 64-byte text (3: `(3, x, y, scale, color, length)` + <=16 ASCII bytes,
scale 1-4, 6x7 font in `platform/libraries/bitmap-font`), validating everything before
drawing. `distribution/lab/display` tests provider crash on call 9, reconnect, redraw,
cancel, observer progress, NX/guard/copy checks, and all frame-admission failures.

## Ordinary userspace startup

`main.rs` sets up firmware, memory, traps, heap, timer, and frame reclamation, then
launches `startup.initial` through `startup.rs` when `bundled-user` is enabled (printing
`CATHEDRAL_RS_BOOT_OK`; default desktop prints `Cathedral desktop: ready;
choose a program`). Profiles supply `startup.initial` and up to 11 `startup.launches`
with optional framebuffer, keyboard, disk, or `clock: true` grants (one owner per device).

The default initial program is [desktop owner](distribution/desktop/main.rs), which
starts display, input, root matrix, and storage, funds the root matrix, handles login,
launches apps, and supervises storage while apps get only scoped links (plus lab
diagnostic write). See [distribution map](distribution/README.md) and
[desktop guide](distribution/desktop/README.md). Custom profiles need not use platform
services:

```text
python tools/boot-harness-rs/run.py --profile tools/boot-harness-rs/profiles/minimal.json
```

All kernel lab suites live in `kernel/boot/uefi/lab/` (`smoke-test` only), and display's
`lab` feature keeps fault probes out of normal builds.

## Keyboard and independent-service experiment

Kernel arch drives PS/2 ports and IRQ1 while core checks the exclusive grant and queues
64 tagged bytes (no scan-code decoding; write allows only safe mode/interface/data bytes).
The input ELF selects scan set 2 -> set 1, decodes 13 navigation/function keys, answers
`NEXT` (or IDLE after 25 ticks), sends RESET on init/overflow, and times out hung
hardware (no USB, hotplug, layouts, or IME). Matrix desktop tests drive QMP keyboard/mouse and check scanout (provider loss, stalls,
and recovery run under `--matrix-desktop-test` and `matrix_database_test.py --recovery`);
smoke tests a 4-child/3-link graph across 16 restarts plus readiness and deadline checks.

## Bounded private pages and shared buffers

[Memory contract](kernel/contracts/memory.rs) sets per-task private (<=1024 4-KiB pages,
1-256 per object, <=8 owned objects) and reader (<=4x private, <=48 reader rights) caps
across 31 tasks, with guarded local mapping slots, NX runtime pages, pre-reserved page
tables, and kernel-owned backing. Follow
[regions.rs](kernel/core/user_tasks/memory/regions/regions.rs),
[syscalls/memory.rs](kernel/core/user_tasks/syscalls/memory.rs),
[memory.rs](kernel/core/user_tasks/memory/memory.rs),
[sharing.rs](kernel/core/user_tasks/memory/sharing.rs),
[retirement.rs](kernel/core/user_tasks/memory/retirement.rs), and
[address_space/regions.rs](kernel/core/user_tasks/address_space/regions.rs).

Producers fill RW pages, seal to a boot link (removing write forever), and pass the
handle; consumers call `Shared::accept_from` (`MEMORY_MAP`, `MEMORY_ADDRESS`;
`MEMORY_PRIVATE_ADDRESS` checks active private ownership before native writes without
pinning against later release/seal). Accepted readers survive producer death; unaccepted
offers cancel on death; teardown cleans up without user destructors.
[user-runtime](platform/libraries/user-runtime/memory/memory.rs) exposes `Private -> Sealed`
and `Shared` (not a heap, growable region, multicast, or executable memory; dangling VAs
are not made safe). Display lab blits checkerboards this way; `--smoke` tests quotas,
zeroing, stale/foreign handles, faults, restarts, rollback across all tables/slots, and
malformed blits. Transport/revocation remains open in [OWNER_QUESTIONS.md](../OWNER_QUESTIONS.md).

[Pressure lab](../source/distribution/lab/compositor/PRESSURE.md) stresses grants, unread replies,
and crashes; nonblocking syscalls and device IRQs preserve the caller's quantum so ready
reads do not yield to spinners (no CPU reservation or real-time claim).

## Retained compositor experiment

[Compositor lab](../source/distribution/lab/compositor/README.md) (`python tools/boot-harness-rs/run.py --compositor-test`)
runs two isolated retained-scene clients (rects, ASCII text, small shared image) with
link-authenticated memory offers, disconnect cleanup, and host pixel checks.
[Pointer lab](../source/distribution/lab/compositor/POINTERS.md) (`python tools/boot-harness-rs/run.py --pointer-test`)
adds PS/2 motion, hit-testing, capture, cursors, and a synthetic pointer;
[session lab](../source/distribution/lab/compositor/SESSION.md) (`python tools/boot-harness-rs/run.py --session-test --timeout 60`)
adds deferred waits, input regions, attenuated focus, nested child hosting, and live
compositor restart.

## Next bring-up steps

- Define executable admission/origin and service lifetime/adoption contracts.
- Add kernel-task arguments, join/result delivery, and explicit task-handle ownership.
- Discover ACPI/APIC topology and replace temporary PIC/PIT timers.
- Specify production endpoint/shared-region delivery, acceptance, and revocation.

Keep transitions recognizable beside Omega owners and document divergences (Rust checks
are not firmware custody proof, and QEMU is not physical hardware).

Runtime page and channel budgets subdivide via idle launches
([resource subdivision](kernel/core/user_tasks/resources/README.md); profiles may set
`private_pages` and `shared_pages`). [Executable-authorized admission](kernel/core/user_tasks/admission/pool/README.md)
separates code grants from `startup.dynamic_tasks` (`--admission-test --release --timeout 120`).
[Physical-memory funding](kernel/core/user_tasks/resources/physical/README.md) reserves
real frames via `Launch::assign_memory` and `Executable::reserve_funded`.

The recursive desktop saves colors in its matrix object root (`matrix-desktop.json --release --window`
uses `build/boot-harness-rs/matrix-database-storage.raw`; `--matrix-desktop-test` and
`--pressure` run disposable probes + cold reboot; see [matrix lab guide](distribution/desktop/README.md)).

[Private content lab](distribution/lab/objects/README.md) tests BLAKE3 chunks/manifests,
pins, collection, sealed bulk reads, recovery, and matrix database saves:

```powershell
python tools/boot-harness-rs/objects_test.py --release
python tools/boot-harness-rs/objects_test.py --retention --release
python tools/boot-harness-rs/matrix_database_test.py --release
python tools/boot-harness-rs/matrix_database_test.py --release --recovery
```

See [object store guide](platform/libraries/database-objects/README.md) (the intermittent
ATA timeout remains undiagnosed).

F5 **Cathedral: Build & Run in QEMU** uses the database provider, backing up
`build/boot-harness-rs/cathedral-storage.raw` and reseeding; **Resume Saved Lab** keeps
it and updates changed binaries. Supervision replaces dead/stalled storage providers up
to three times per session while apps keep drafts and reconcile on Enter. **Notes** opens
a scratchpad with text editing, atomic saves, and reconciliation (see
[notes guide](../source/distribution/applications/notes/README.md)).

## Scoped app bootstrap

Notes and Colors acquire services via [one scoped broker](platform/contracts/services/README.md):

```powershell
python tools/boot-harness-rs/matrix_composition_test.py
python tools/boot-harness-rs/desktop_test.py
python tools/boot-harness-rs/desktop_test.py --service-imports undeclared
python tools/boot-harness-rs/desktop_test.py --service-imports incompatible
```

Those last two alter a disposable Notes manifest to check absent optional storage,
dirty-close protection, and Colors persistence across cold reboot.

Disposable producer, participant, and render-demand tests:

```powershell
python tools/boot-harness-rs/desktop_test.py --input-producer complete
python tools/boot-harness-rs/desktop_test.py --input-producer partial
python tools/boot-harness-rs/desktop_test.py --input-producer denied
python tools/boot-harness-rs/desktop_test.py --participants --trace-storage
python tools/boot-harness-rs/desktop_test.py --render-demand
python tools/boot-harness-rs/desktop_test.py --participant-fault hold
python tools/boot-harness-rs/desktop_test.py --participant-fault disconnect
python tools/boot-harness-rs/desktop_test.py --participant-fault pressure
```

These test producer endpoints, partial handoff/capacity refusal, absent offers, Split
AUTO, focus, visible cursor, stop/start, resize revocation, cold saves, and scoped input
directory snapshots (checking AUTO and Pointer/Keyboard labels and retirement drain,
without adding registry or injection rights to ordinary Notes).

### Nested desktop in the normal installation

`python tools/boot-harness-rs/desktop_test.py --nested-desktop --trace-storage` tests
three Nested desktops on a disposable disk (never touching `cathedral-storage.raw`):
deepest Notes saves, recursive dirty-close refusal, repeated teardown/reopen, outer
isolation, and cold reboot (120 s timeout; see
[the distribution route](distribution/README.md#nested-startup-and-scene-switching)).

`--pointer-stress` moves the pointer continuously during scene waits and for three
seconds after each nested desktop appears, failing on any matrix exit and catching
input-poll starvation missed by spaced clicks.
