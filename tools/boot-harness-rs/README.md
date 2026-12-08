# Rust boot harness

Run `python tools/boot-harness-rs/run.py --smoke` from the repository root to build `source-rs/` and test its UEFI boot under QEMU/OVMF (~40 s against a 120 s timeout). The serial log records kernel phases and, from the IPC echo client, `STORAGE_TRACE ipc-roundtrip 32 <fastest us> <total us>`: eight bursts of 32 round trips between two small tasks, showing the fastest burst (the switch cost per hop without timer ticks or preemption) and total time. Needs only standard Python 3.

In VS Code, press **F5** with **Cathedral: Build & Run in QEMU** selected. It runs:

```powershell
python tools/boot-harness-rs/run.py --release --window --fresh
```

Each F5 launch starts a fresh disk: after building, it backs up the saved disk and receipt to `build/boot-harness-rs/before-fresh-*` and creates a new disk with current stock programs (you must recreate users). To keep state across runs, pick **Cathedral: Resume Saved Lab in QEMU** or drop `--fresh`. Old lab users and templates are not kept compatible. The reset fails if the disk is busy and rolls back if moving the receipt fails.

Click **NEW USER** to create a user, click its avatar to enter, then click **Notes**, **Colors**, or **Split** and click the app to focus it. Notes: type, F1 save/check, F2 reload. Colors: Enter changes color. Both apps have an **X** button (Notes asks Save / Discard / Cancel for unsaved drafts, or Discard / Cancel without storage). Entering a user replaces the boot picker with the full display and bottom taskbar; restart QEMU to switch users. The picker lists users horizontally; the user's launcher shows app tiles. Default QEMU input uses an absolute virtual mouse with PS/2 fallback. The taskbar's SETTINGS saves bar height and outer spacing and applies them immediately without closing apps; Cancel discards local edits, and SAVED; RESTART means live apply failed after commit (retry Save or restart). Build logs and serial output appear in the integrated terminal; close QEMU or press Ctrl+C to stop.

Close any running QEMU before starting F5. On Windows, the launcher checks for a busy disk before building and prints how to stop the old session without killing the guest; the installer and QEMU still enforce file locks.

The desktop stores state in `build/boot-harness-rs/cathedral-storage.raw`, creating it on first launch and never reformatting automatically. Existing 4, 8, or 16 MiB extents are backed up and grown offline to 32 MiB while preserving records, volume ID, and guard bytes (redb doubles usable pages and adds metadata on growth). The logical root quota is 8 MiB, including installed code and nested snapshots. Label migration upgrades recognized stock launchers so old Notes/Colors keep data while gaining labels; customized programs stay untouched. Changed installs write a `.before-compact-<digest>.raw` backup first. Profile `realm_programs` entries install under each stock user as a program, `folder`, `matrix_config`, or `copy` of an earlier subtree (enumerated before writing so prebuilt nested desktops can copy inside themselves five levels deep). Builds print each trimmed program's share of the 2 MiB object cap and reject oversized binaries before install. Updates run on a larger private scratch disk, compact, verify extent bounds and cold-compare before replacing the locked saved disk; errors leave unchanged disks intact, and unchanged installs do not reopen current-size disks. Quota checks run after all replacements so mixed generations never pass, and pressure collection keeps live data and pins.

Full-image replacement is offline maintenance, not a power-loss-atomic commit. Errors attempt rollback; an interruption mid-copy requires restoring the content-named backup. Standalone migration commands keep their older per-stage backups. Extent and root caps remain lab limits, and maintenance errors abort without formatting.

If F5 builds with no QEMU window, check the terminal: pre-object-program images fail with "holds something other than a program". Move `cathedral-storage.raw` and any `.programs` sidecar aside and relaunch for a fresh disk.

On a saved desktop disk, run `python tools/boot-harness-rs/colors_test.py IMAGE --users 2 --user 2` (matching your user count). It upgrades a disposable copy, launches Colors first, checks toggle save, close/reopen, and cold persistence, rejects provider restarts/panics, and logs timing—catching upgrade-garbage stalls missed on fresh disks. Add `--recovery` to drop one committed-save reply and verify Colors reconciles and persists across cold boot.

`python tools/boot-harness-rs/desktop_test.py` tests the default image with physical input, repeated launches, draft checks, and cold-boot persistence on a disposable disk. See [Distribution navigation](../../source-rs/distribution/README.md).

`python tools/boot-harness-rs/launcher_recovery_test.py IMAGE` uses disposable copies of a one-user disk to crash the launcher with an unsaved Notes draft, verifying one retry, fresh layout rights, no loop on a second crash, surviving app I/O/save/close, and cold persistence, plus clean exit, repeated startup failure, owner STOP, and storage revoke. Test hooks stay out of F5 and use a separate ESP.

`python tools/boot-harness-rs/hierarchy_test.py PATH/guest.raw` edits disposable copies of a one-user disk to check renamed launchers, non-executable text files with executable-looking names, rerun preservation, and missing-launcher fallback to the picker without panics.

`python tools/boot-harness-rs/settings_test.py PATH/guest.raw` uses a disposable copy to test Cancel, Save, live layout with Colors and dirty Notes, cold persistence, and template defaults for new users. `--recovery` drops one settings-save reply across two boots and verifies readback before retry. `--profile PATH/profile.json` selects another composition (use a matching one-user disk). For retained Omega layout work, `python tools/boot-harness-rs/omega_layout_test.py --mode complete` holds parent COMMIT while testing owner HEALTH, input, old placement, Notes draft, and later launches; `--mode refuse` rejects commit, and `--mode cancel` stops a captured sibling during the hold (all include cold reopen; run settings tests separately for persistence). `--render-race` (mutually exclusive with `--recovery`, absent from F5) gates Notes surface creation and bitmap publication during live settings changes to verify both invalidation paths, single load, and continued typing.

[artifact-capture](artifact-capture/build.omg) captures each compiled role before Cargo overwrites its path, keeping loadable bytes and program headers without touching Cargo's debug binary so debug info never overflows bundle limits. Content-hashed paths ensure feature changes rebuild watched kernel inputs even if Cargo restores old timestamps. Verify with `omega run --psi-work-budget 100000000 tools/boot-harness-rs/artifact-capture/build.omg -- --self-test`; run different profile builds sequentially.

`notes`, `matrix-database`, and recovery profiles are engineering fixtures tested by `matrix_database_test.py --release --notes` and `--release --notes-recovery` (adding isolated catalogs, glyph checks, timing, and a database oracle). Recovery profiles are build-only in `run.py`.

Add `--trace-storage` for opt-in timing. `python tools/boot-harness-rs/matrix_database_test.py --release --recovery` tests provider cuts, startup save timeouts, sibling input, grants, readback, and cold restore on a disposable disk, writing timing and ATA CSVs. See [object store guide](../../source-rs/platform/libraries/database-objects/README.md) and [notes guide](../../source/distribution/applications/notes/README.md). `database_image_test.py` checks that image prep keeps existing bytes and rejects bad extents.

`python tools/boot-harness-rs/volume_test.py --release` runs the [volume transport proof](../../source-rs/platform/libraries/storage-volume/CHARTER.md) via [profiles/volume.json](profiles/volume.json) across four boots (byte I/O/flush, cold reopen, damaged envelope), keeping artifacts in `build/boot-harness-rs/volume/` (omit `--release` for debug). This tests the volume envelope and block boundary while guest redb stays pending.

`python tools/boot-harness-rs/run.py --matrix-storage-test --release` runs [profiles/matrix-storage.json](profiles/matrix-storage.json) from [storage/process/main.omg](../../source/distribution/desktop/lab/storage/process/main.omg) on a private reset disk (`build/boot-harness-rs/matrix-storage-test/test-storage.raw`) to test two-level catalog delegation, stale binding refusal, revocation, and tree/provider replacement.

`source-rs/distribution/profile.json` picks the boot package, target, and user ELFs while keeping kernel code in `kernel/` and UART in `platform/drivers/`. Normal boots build `startup.initial`, `startup.launches`, and the catalog; the kernel spawns `distribution/desktop`, which starts providers and recursive matrices. Kernel fixtures compile only with `--smoke`. `--kernel-only --smoke` tests kernel and raw-user paths without services; `--kernel-only` boots only the kernel; `--profile tools/boot-harness-rs/profiles/minimal.json` boots a bare hello task.

Smoke tests cooperative and timer-preempted tasks, dynamic admission, slot exhaustion, allocation rollback, stale IDs, and stack/page-table/heap reclamation beside a spinning peer (add `--release` for optimized runs). Fault tests run separately; both x86 and `arm64/run.py` test text/data writes, heap/stack/alias execution, and guard pages ([kernel protection guide](../../source-rs/kernel/arch/memory/README.md)). Smoke also tests ELF isolation and capability IPC (echoes, stale handles, raw-name collisions, rights, backpressure, copyout, wakeups on revoke/exit/fault, full heap/frame refund), userspace supervision across 32 crashes/restarts with shared IPC and notifications ([supervision proof guide](../../source/distribution/lab/supervision/README.md)), and the watchdog recovering four blocked and four spinning services via clock grants, deadlines, and cancellation while an observer progresses.

The memory fixture allocates private pages, seals buffers to a peer, tests RO/NX/guards/stale tokens/zeroing/budgets/peer failures, injects allocation faults at every table/backing boundary, and checks full reclamation (plus shared pixel tiles and malformed-buffer lease release in recovery/storage builds). The [rendering fixture](../../source/distribution/lab/rendering/README.md) compares direct rows against flattened shared leaves, checks intra-page bypass vs unmapped page faults, and checks edit/IPC counts and reclamation (host pixel benchmarks run via `tools/rendering-lab/run.py`). The display fixture starts a display service and client to test provider-fault redraw, sibling progress, exclusive device maps, NX/guard faults, and admission budgets on linear RGB/BGR GOP modes.

`--window` opens QEMU interactively (Ctrl+C stops); `desktop_test.py` checks scanout headlessly, waiting for userspace readiness and rejecting lab profiles. Interactive serial output overwrites `serial.log` in its output directory (`build/boot-harness-rs/interactive/` for F5); copy it before restarting. See [the Rust lab guide](../../source-rs/README.md); `tools/boot-harness/` still runs Omega boots.

Smoke also runs a 3-child/2-link graph across 16 alternating app/provider replacements with full memory reclamation, plus readiness checks (two channels, first-ready order, peek, denied clock/rights, close, timeout).

Select the standalone Omega stock matrix with `--omega-desktop`:

```sh
python tools/boot-harness-rs/run.py --release --window --fresh --omega-desktop
python tools/boot-harness-rs/desktop_test.py --omega-desktop
```

Both share [desktop-composition](desktop-composition/build.omg), running Omega for root, user, and nested matrices while keeping Rust kernel and hardware/storage providers. F5 keeps the Rust matrix during qualification ([the handoff](../../TASKS_RUST.md#shared-omega-desktop-launcher-qualification)).

## Retained compositor profile

`python tools/boot-harness-rs/run.py --compositor-test` runs [profiles/compositor.json](profiles/compositor.json) with client/provider fault probes and exact scanout pixel checks (add `--release` for optimized, or `--profile tools/boot-harness-rs/profiles/compositor.json --window` interactively). See [lab guide](../../source/distribution/lab/compositor/README.md).

## Pointer interaction profile

`python tools/boot-harness-rs/run.py --pointer-test` drives PS/2 mouse input over QMP, checks capture and app/source recovery, compares every scanout pixel, and writes `build/boot-harness-rs/pointer-test/display.png` (add `--release` for optimized). See [pointer lab](../../source/distribution/lab/compositor/POINTERS.md).

## Persistent session profile

`python tools/boot-harness-rs/run.py --session-test --timeout 60` runs [profiles/session.json](profiles/session.json), testing waits, input regions, key masks, a clipped child app, compositor replacement mid-drag, child survival across host replacement, and input-source replacement with a held key, checking exact pixels at multiple stages into `build/boot-harness-rs/session-test/display.png` (add `--release` for optimized). See [session guide](../../source/distribution/lab/compositor/SESSION.md) for interactive F4-F7 recovery keys.

Startup skips destructive probes unless `--startup-probes` is passed. Session tests also send 120 mouse events at ~100 Hz, checking motion, release, and keyboard input, and log cursor time to `latency.json`. Add `--pressure` to `--session-test` to run a hostile peer that exhausts grants, floods the compositor, and crashes repeatedly into `pressure-session-test` ([pressure lab](../../source/distribution/lab/compositor/PRESSURE.md)); disabled in normal boots.

## Recursive matrix boundary profile

`python tools/boot-harness-rs/run.py --matrix-test --timeout 60` runs [profiles/matrix.json](profiles/matrix.json) (headless, add `--release` for optimized): two matrix instances and two leaf apps checking local views, clamped capture, attenuated keys, ancestor revoke, resize, and replacement ([matrix lab](../../source/distribution/desktop/lab/matrix/process/main.omg)).

## CPU turn sharing and measured ceilings

`--smoke` runs the [CPU sharing fixture](../../source-rs/kernel/core/scheduler/README.md): one then three spinning descendants competing against an outer account, checking preemption shares, progress, loan return, reclamation, capped spinners, yield loops, replacements, and all-throttled idle with microsecond/exhaustion totals.

`startup.initial` and `startup.launches` accept `cpu_budget_us` in 0-100000 (e.g. 20000 gives a 20 ms burst refilling at 20% CPU; 0 adds no local cap, while ancestors still cap). Caps persist across restarts and loans and are token-bucket ceilings (not guarantees), validated by [resource-budgets](resource-budgets/build.omg), boot prep, and the kernel. Overruns under the 100 Hz timer become debt; QEMU clocks and unpreemptible kernel code give no hard real-time guarantees ([accounting contract](../../source-rs/kernel/core/scheduler/README.md)).

## Ordinary application IPC profile

`python tools/boot-harness-rs/run.py --ipc-test --timeout 90` runs [profiles/channels.json](profiles/channels.json) (headless, logs in `build/boot-harness-rs/channels-test/`, add `--release` for optimized). It creates runtime channels, transfers endpoints, cancels with queued messages, tests atomic initial-bundle rejection, enforces a 50 ms / 50% ancestor CPU cap, retains sponsored channels across creator restarts, checks per-account limits, and delegates launch budgets across three recursive supervisors ([guide](../../source-rs/distribution/lab/channels/README.md), [admission guide](../../source-rs/distribution/lab/channels/README.md#recursive-child-admission)). [protocol_test.py](protocol_test.py) watches both this and the matrix test.

`startup.initial` and `startup.launches` accept `ipc_channels` in 0..20 (default 4), with all initial and dormant reservations totaling at most 32. Charges last until both endpoints close; launch loans share the account without adding capacity. Validated by [resource-budgets](resource-budgets/build.omg) (`omega run --psi-work-budget 100000000 tools/boot-harness-rs/resource-budgets/build.omg -- --self-test`), boot config, and kernel admission. Boot connections use a separate fixed arena.

## Desktop over the Omega stock matrix

`python tools/boot-harness-rs/omega_desktop_test.py` runs the desktop with the [standalone Omega stock matrix](../../source/distribution/matrix/process/README.md) as root and user template under `shell`, checking startup, user creation/login, self-configuration, Colors launch/paint/checker image through both matrices, QMP cursor tracking, focus click, and Enter color save (logs and PNG in `build/boot-harness-rs/omega-desktop/`).

`python tools/boot-harness-rs/omega_desktop_test.py --profile-only` writes that composition so `desktop_test.py --profile <path>` can run the full F5 suite with every matrix sharing one stored Omega image. Set `CATHEDRAL_CHECK_FRAMES=1` to save each passing frame beside any failure screenshot.

## Integrated matrix desktop

Links Omega Colors and matrix components into Rust hosts. On Linux, point `OMEGA_BIN` to Omega `c7333e5ca38bdecd90b9abd247bffa5706e90f72` and its matching library (cloud setup provides `build/cloud/bin/omega-components`).

`python tools/boot-harness-rs/run.py --matrix-desktop-test --release --timeout 120` runs [profiles/matrix-desktop.json](profiles/matrix-desktop.json): compositor and decoder connect to a root matrix, which admits a sibling app and an inner matrix with its own app. [The verifier](matrix_desktop_test.py) checks clipping and focus isolation across subtree replacement into `build/boot-harness-rs/matrix-desktop-test/`. For interactive use, run `python tools/boot-harness-rs/run.py --profile tools/boot-harness-rs/profiles/matrix-desktop.json --release --window` ([implementation map](../../source-rs/STATUS.md)). `--pressure` adds a spinner sharing a 20% CPU cap with the nested tree, reporting key-to-scanout latency (not a guarantee).

`--admission-test` runs `profiles/admission.json` (recursive executable pools, load rollback, account funding, sibling survival). Profiles set `startup.dynamic_tasks` so initial + static + dynamic accounts fit eight; dynamic accounts start at zero and consume explicit funding.

`--trace-input` adds `INPUT_TRACE <stage> <tick> <caller_cpu_us>` (10 ms ticks, caller-local CPU; tracing perturbs timing—one capped-spinner run dropped from 937 ms to 532 ms after atomic polling, including 160 ms of harness sleeps) and `INPUT_EVENT source <key> <state> <tick>` / `INPUT_EVENT matrix|omega <realm> <kind> <a> <b> <channel> <group> <tick>` (KEY uses a/b for key/state; names are local and prove transport only). The formatter avoids page-aligned scratch, and failed bootstrap cleanup preserves child fault state.

Storage profiles may list `startup.programs`: packages built, trimmed, and installed as objects 1, 2, 3... under the notes root, optionally `inside` an earlier entry (or `folder` for empty containers). A sidecar skips unchanged installs and publishes changed programs as new revisions, refusing to overwrite non-program objects. The default desktop uses this; matrix desktop uses `startup.executables` and `dynamic_tasks` with owner RUN requests (up to 20 channels per account within 32 global / 20 local dynamic handles), testing delegation failure, exhaustion, replacement, and sibling survival.

Matrix desktop checks owned surface allocation/exhaustion, stale handles, single-object removal, movement, and subtree stacking. Pressure startup runs extra probes included in the scene-ready timer; recent optimized runs measured 469-907 ms under pressure (907 ms traced) and ~190-200 ms normally (including 160 ms sleeps).

Physical-memory checks run under `--admission-test` (nested exhaustion, sibling allocation, failed-load refunds, recovery), `--smoke` (retained charges and load boundaries), and `--matrix-desktop-test` (sibling rendering during failed nested admission); see [funding contract and implementation](../../source-rs/kernel/core/user_tasks/resources/physical/README.md).

## Funded heap and guest engine

`python tools/boot-harness-rs/database_test.py [--release]` runs the [database proof](../../source-rs/distribution/lab/database/README.md) on fresh guarded disks: explicit heap funding, exhaustion/fault reclamation, live commit, QEMU kill, cold recovery, and host verification.

**Split** opens two persistent Notes instances in an inner matrix with separate realms. `python tools/boot-harness-rs/desktop_test.py --nested` tests input, close, live resize, repeated teardown, and cold boot on disposable media.

## Ordinary desktop timings

`python tools/boot-harness-rs/desktop_test.py --trace-storage --trace-input` times login, launches, typing, switching, and saves across two boots on a disposable disk. Summarize with `omega run --psi-work-budget 100000000 tools/boot-harness-rs/desktop-timing/build.omg -- report <artifact-directory>`; `boot-N-latency.json` pairs host timings with storage/compositor samples, and `boot-N-boot-timing.json` splits QEMU-to-QMP from QMP-to-ready (excluding build/install).

Recursive timings:

```powershell
python tools/boot-harness-rs/desktop_test.py --latency --trace-storage --trace-input
python tools/boot-harness-rs/desktop_test.py --nested-desktop --nested-depth 4 --pointer-stress --trace-storage --timeout 300
omega run --psi-work-budget 100000000 tools/boot-harness-rs/desktop-timing/build.omg -- report build/boot-harness-rs/desktop/ARTIFACT_DIRECTORY
```

The [latency workload](desktop_latency.py) times picker, user creation/entry, Notes launch, pointer, typing, save, and close across three nested levels (four with `--nested-depth 4`) plus cold boot on a disposable disk; compare operation counts alongside wall times.

`python tools/boot-harness-rs/desktop_test.py --soak 12 --nested-depth 2 --trace-storage --timeout 400` runs the [soak workload](desktop_soak.py): each cycle enters nested desktops, verifies the prior token in Notes, saves a new token, closes, and tears down the subtree, followed by cold boot plus two cycles. It checks provider heap live/peak/capacity, kernel-charged pages/frames (quietest floor must not drift), request/collection counts, exact `matrix-reclaimed` accounts after each child reclaim, and quietest `shell-account` levels, failing on provider restarts, offline storage, matrix exits, workspace exhaustion, refused bulk replies, OOM, <32 KiB heap headroom, or accounting drift. Results go to `soak-boot-N.json` (`omega run --psi-work-budget 100000000 --run-directories-readonly ARTIFACT_DIRECTORY::/in tools/boot-harness-rs/desktop-soak/build.omg -- report-dir /in`). Add `--pointer-stress` (depth 1..4) or `--collection-pressure` (enables the lab `collection-pressure` 2 KiB collector feature so windowed collection must run every cycle; omitted from normal builds).

[nested_existing_test.py](nested_existing_test.py) copies a saved disk (`--depth 1..4`, default 3) and drives existing nested programs without migrating them (expects outer User 1 and compact chrome), exposing any gap between retained snapshots and fresh installs.

`--trace-storage` also logs recursive LOSS/CLOSE traffic without changing timeouts or policies (incarnations and slots are matrix-local). Omega matrices pair `Matrix t:` samples (startup stamp, event/slot, monotonic us, account CPU us) for `omega run --psi-work-budget 100000000 tools/boot-harness-rs/control-timing/build.omg -- SERIAL_LOG` to break intervals into elapsed, charged CPU, and off-CPU time, estimate trace overhead, and reject clock regression or incomplete pairs (do not mix boots; stamps are boot-local, charged time includes other account/kernel work, and off-CPU cannot separate IPC wait from contention).

Host timings include input pacing, QMP, and polling (upper bounds, not benchmarks). Storage samples report provider CPU, 100 Hz ticks, sectors/flushes/polls, and nested collection/commit phases (do not add nested phases to the enclosing total). Per-step `input` records track isolated single-key delivery; do not compare CPU counters across different processes. Notes paint includes synchronous drawing IPC; compositor samples cover redraw-to-scanout only. Every stage line includes the shared kernel microsecond clock as field five so `omega run --psi-work-budget 100000000 tools/boot-harness-rs/trace-timing/build.omg -- hop-latency SERIAL_LOG` can separate send-to-receive hops, matrix turns, and provider work net of each matrix's startup `trace-calibrate` gap (accurate for single chains like startup; normal F5 omits tracing). `omega run --psi-work-budget 100000000 tools/boot-harness-rs/trace-timing/build.omg -- startup-timeline SERIAL_LOG [INDEX]` lists every provider request in a matrix startup (defaulting to the deepest nested matrix) in milliseconds until the launcher names its tiles.

Runs default to QEMU TCG; pass `--accel whpx` to `run.py` or `desktop_test.py` for Windows hypervisor hardware paging/TLB timing (TCG rebuilds its software TLB on every CR3 switch, so compare only within the same accelerator). WHPX lacks QEMU's VM port, so desktop runs use `--relative-pointer` (paced relative moves), and serial output costs ~0.9 ms per trace line vs ~0.25 ms under TCG, making net figures more informative than raw ones.
