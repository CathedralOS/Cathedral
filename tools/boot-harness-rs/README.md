# Cathedral boot harness

The Cathedral host harness and every supporting tool under `tools/boot-harness-rs/`
are written in pure Omega (zero Python, zero Rust). Build and run
[harness/build.omg](harness/build.omg):

```sh
omega --target linux_x86_64 --build-dir build/tools/harness tools/boot-harness-rs/harness/build.omg
build/tools/harness/omega-program --self-test
build/tools/harness/omega-program --format-check "$PWD" "$OMEGA_BIN" origin/main
build/tools/harness/omega-program --source-layout "$PWD" "$OMEGA_BIN" linux_x86_64
build/tools/harness/omega-program --check-boundary "$PWD" "$OMEGA_BIN" linux_x86_64
build/tools/harness/omega-program --self-test-all "$PWD" "$OMEGA_BIN" linux_x86_64
build/tools/harness/omega-program --boot "$PWD" "$OMEGA_BIN" linux_x86_64 smoke 120000 256 /usr/bin/qemu-system-x86_64 -
build/tools/harness/omega-program --boot "$PWD" "$OMEGA_BIN" linux_x86_64 matrix-desktop-test 120000 256 /usr/bin/qemu-system-x86_64 -
build/tools/harness/omega-program --boot "$PWD" "$OMEGA_BIN" linux_x86_64 desktop 180000 256 /usr/bin/qemu-system-x86_64 -
```

A warm `--boot` verifies the UEFI image against the compiler and builder executables, the kernel’s local package sources, and the bundled Omega library sources and registry. Changing an input or replacing the EFI triggers a rebuild. The harness also rebuilds when it cannot measure those inputs.

For a user-installed LLVM toolchain, append its binary directory after the Omega library root. Use `-` for the library root to keep its default. Bundled userspace profiles use the `clang` and `ld.lld` executables in that directory.


Supported `--boot` modes: `build-only`, `smoke`, `minimal`, `interactive`, `database-test`, `objects-test`, `objects-retention-test`, `batch-test`, `deletion-test`, `watch-test`, `cursor-test`, `drawing-test`, `audio-test`, `budget-test`, `shared-ipc-test`, `update-test`, `ipc-test`, `admission-test`, `matrix-test`, `matrix-storage-test`, `compositor-test`, `pointer-test`, `session-test`, `matrix-desktop-test`, `omega-desktop`, `desktop`, `desktop-omega-ui`, `desktop-split`, `desktop-split-deep`, `desktop-nested`, `desktop-latency`, `desktop-soak`, `desktop-storage-capacity`, `desktop-service-imports`, and `desktop-service-imports-incompatible`.

Individual native pure-Omega engines live beside `harness/`:
[omega-kernel](omega-kernel/build.omg), [qemu-runner](qemu-runner/build.omg),
[desktop-runner](desktop-runner/build.omg), [desktop-composition](desktop-composition/build.omg),
[desktop-timing](desktop-timing/build.omg), [desktop-soak](desktop-soak/build.omg),
[bundle-v2](bundle-v2/build.omg), [disk-image](disk-image/build.omg),
[artifact-capture](artifact-capture/build.omg), [elf-limits](elf-limits/build.omg),
[probe-programs](probe-programs/build.omg), [resource-budgets](resource-budgets/build.omg),
[timing-report](timing-report/build.omg), [control-timing](control-timing/build.omg),
and [trace-timing](trace-timing/build.omg).

Click **NEW USER** to create a user, click its avatar to enter, then click **Notes**, **Colors**, or **Split** and click the app to focus it. Notes: type, F1 save/check, F2 reload. Colors: Enter changes color. Both apps have an **X** button (Notes asks Save / Discard / Cancel for unsaved drafts, or Discard / Cancel without storage). Entering a user replaces the boot picker with the full display and bottom taskbar; restart QEMU to switch users. The picker lists users horizontally; the user's launcher shows app tiles. Default QEMU input uses an absolute virtual mouse with PS/2 fallback. The taskbar's SETTINGS saves bar height and outer spacing and applies them immediately without closing apps; Cancel discards local edits, and SAVED; RESTART means live apply failed after commit (retry Save or restart). Build logs and serial output appear in the integrated terminal; close QEMU or press Ctrl+C to stop.

Close any running QEMU before starting F5. The installer and QEMU enforce file locks on the saved storage extent.

The desktop stores state in `build/boot-harness-rs/cathedral-storage.raw`, creating it on first launch and never reformatting automatically. Existing 4, 8, or 16 MiB extents are backed up and grown offline to 32 MiB while preserving records, volume ID, and guard bytes. The logical root quota is 8 MiB, including installed code and nested snapshots. Label migration upgrades recognized stock launchers so old Notes/Colors keep data while gaining labels; customized programs stay untouched. Changed installs write a `.before-compact-<digest>.raw` backup first. Profile `realm_programs` entries install under each stock user as a program, `folder`, `matrix_config`, or `copy` of an earlier subtree (enumerated before writing so prebuilt nested desktops can copy inside themselves five levels deep). Builds print each trimmed program's share of the 2 MiB object cap and reject oversized binaries before install. Updates run on a larger private scratch disk, compact, verify extent bounds and cold-compare before replacing the locked saved disk; errors leave unchanged disks intact, and unchanged installs do not reopen current-size disks. Quota checks run after all replacements so mixed generations never pass, and pressure collection keeps live data and pins.

Full-image replacement is offline maintenance, not a power-loss-atomic commit. Errors attempt rollback; an interruption mid-copy requires restoring the content-named backup. Standalone migration commands keep their older per-stage backups. Extent and root caps remain lab limits, and maintenance errors abort without formatting.

If F5 builds with no QEMU window, check the terminal: pre-object-program images fail with "holds something other than a program". Move `cathedral-storage.raw` and any `.programs` sidecar aside and relaunch for a fresh disk.

## Desktop and recovery suites

- `cathedral-harness --boot ... desktop` tests the default image with physical input, repeated launches, draft checks, cold-boot persistence, and host `storage-lab verify-desktop` on a disposable disk. See [Distribution navigation](../../source/distribution/README.md).
- `cathedral-harness --boot ... omega-desktop` composes and runs the desktop with the [standalone Omega stock matrix](../../source/distribution/matrix/process/README.md) as root and user template under `shell`, checking startup, user creation/login, self-configuration, Colors launch/paint/checker image through both matrices, QMP cursor tracking, focus click, and Enter color save.
- `cathedral-harness --boot ... desktop-omega-ui` exercises the installed Omega UI application (`native-trace`) across cold reboot.
- `cathedral-harness --boot ... desktop-split` and `desktop-split-deep` exercise the independent **Split** matrix (two persistent Notes instances with separate realms, dirty-close, live resize, repeated subtree reclamation, and cold reboot).
- `cathedral-harness --boot ... desktop-nested` exercises recursive nested desktops (depth 3, protected close, saved Notes/Colors, repeated subtree reclamation, and isolation across cold reboot).
- `cathedral-harness --boot ... desktop-service-imports` and `desktop-service-imports-incompatible` patch `CTHIMP03` on Notes to verify scoped service acquisition (`undeclared` / `incompatible` storage refusal while Colors retains its own binding).
- `cathedral-harness --boot ... desktop-storage-capacity` establishes a 1-user desktop disk, fills root quota via `volume-cli capacity-fixture`, verifies saves refuse and drafts survive across two cold boots, and confirms `volume-cli verify-unchanged`.
- `cathedral-harness --boot ... desktop-latency` and `desktop-soak` run recursive latency and multi-cycle soak workloads with `desktop-timing` / `desktop-soak` summary reports.
- Specialized QMP recovery harnesses (`--run-colors-test`, `--run-hierarchy-test`, `--run-startup-test`, `--run-bootstrap-test`, `--run-matrix-db-test`, `--run-notes-db-test`, `--run-lifecycle-test`, `--run-provider-startup-test`, `--run-settings-test`, `--run-provider-live-test`, `--run-launcher-recovery-test`, and `--run-management-test`) live directly inside [qemu-runner](qemu-runner/build.omg).

## Storage, matrix, compositor, and kernel lab suites

- `cathedral-harness --boot ... smoke`: verifies the UEFI boot path, persistent W^X enforcement, hardware timer wakes, and Ring-3 syscall/fault containment ([kernel architecture guide](../../source/kernel/arch/README.md)).
- `cathedral-harness --boot ... minimal`: boots [profiles/minimal.json](profiles/minimal.json) running a bare separately compiled Omega `hello` user ELF.
- `cathedral-harness --boot ... database-test`: runs [profiles/database.json](profiles/database.json) on a 4 MiB guarded CoW volume across two abrupt cold boots (explicit heap funding, exhaustion/fault reclamation, live commit, QEMU kill, cold recovery, and `volume-cli verify-guest`).
- `cathedral-harness --boot ... objects-test` and `objects-retention-test`: run [profiles/objects.json](profiles/objects.json) / [profiles/objects-retention.json](profiles/objects-retention.json) on a 32 MiB guarded CoW volume across abrupt cold boots with `volume-cli verify-objects` / `verify-retention`.
- `cathedral-harness --boot ... batch-test`: runs [profiles/batch.json](profiles/batch.json) across three cold boots on a 32 MiB guarded CoW volume exercising explicit atomic storage batches (`BATCH` / `BATCH_STATUS`), N-prerequisite / M-mutation atomicity, scope isolation, FaultGate crash-before-commit and lost-reply recovery, BLAKE3 digest reconciliation, and `volume-cli verify-guards`.
- `cathedral-harness --boot ... deletion-test`: runs [profiles/deletion.json](profiles/deletion.json) across three cold boots on a 32 MiB guarded CoW volume exercising policy-aware reference deletion (`DELETE` / `DELETE_STATUS`), honest pre-mutation cryptographic-erasure refusal, retained-pin protection, ordinary vs no-history deletion, CoW copy independence, mandatory deletion audit, scope isolation, FaultGate crash-before-commit and lost-reply recovery, and `volume-cli verify-guards`.
- `cathedral-harness --boot ... watch-test`: runs [profiles/watch.json](profiles/watch.json) across three cold boots on a 32 MiB guarded CoW volume exercising object-rooted live watches (`WATCH_OPEN` / `WATCH_POLL` / `WATCH_ACK`), before/after `REPARENT` matching and parent scrubbing, live overflow + `RESYNC`, atomic `BATCH` commit grouping, durable subscriptions, cold-recovered mandatory always-on audit (`WATCH_POLICY`) with fail-closed capacity refusal and retention beyond acknowledgement, FaultGate crash-before-commit and crash-after-commit recovery, and `volume-cli verify-guards`.
- `cathedral-harness --boot ... cursor-test`: runs [profiles/cursor.json](profiles/cursor.json) across live Display Compositor ← Root Matrix ← Nested Matrix ← Leaf App exercising zero-copy 1-page sealed cursor asset forwarding (`CURSOR_ASSET` / `MATRIX_POINTER_ASSET`) with hotspot alignment, 20 zero-leaf-redraw pointer moves with measured motion-to-scanout latency, drag-capture persistence and release restoration, hide and hover-leave restoration, generation replacement, physical vs synthetic channel zero-provenance equivalence, hostile/malformed control refusal, and child-exit custody reclamation.
- `cathedral-harness --boot ... drawing-test`: runs [profiles/drawing.json](profiles/drawing.json) across live Display Compositor ← Root Matrix ← Nested Matrix ← Leaf Apps + Destination-Side Remote Host Proxy exercising caller-funded sealed `CHDRAW1` drawing command batches (`FILL_RECT`, `STROKE_RECT`, `GLYPH_RUN`, `IMAGE`, `PUSH_CLIP`, `POP_CLIP`) and bounded 16-slot registered image resources with zero per-ancestor pixel materialization, missing-image omission with prior-frame erasure and per-submission reporting, stale-generation refusal and reacquire, cross-client namespace isolation and `STOP` incarnation retirement, hostile/malformed/mutation-race/non-control refusals, one-shot vs retained backing custody, and destination-side remote upload/reuse/replacement.
- `cathedral-harness --boot ... audio-test`: runs [profiles/audio.json](profiles/audio.json) across 7 live processes (leased Intel 82801AA AC'97 userspace driver, platform audio service, policy-only Root Matrix and Nested Matrix, dual independently funded `CTHAUD1` clients, and reserved OS system stream) over QEMU `-audiodev wav -device ac97,audiodev=snd0`, verifying zero per-ancestor sample copies, hierarchical ancestor attenuation/mute and system-stream immunity, 6/6 unauthorized cross-stream/control/hardware refusals, hostile rollback/overrun/concurrent-mutation/stalled-producer isolation, abrupt producer death custody, scoped subtree revocation, policy-only vs genuine non-linear combined-bus DSP timing comparison, halt-before-unpin stale-DMA custody, and host RIFF/WAVE PCM verification (`harness/audio_wav.omg`).
- `cathedral-harness --boot ... budget-test`: runs [profiles/memory-budgets.json](profiles/memory-budgets.json) across 5 live multi-process phases exercising `source/platform/libraries/ordinary-backing/` linear `Extent in OrdinaryBacking` allocation/zeroing/rounding/recycling/local carving and hardware Ring-3 NX `#PF(21)` enforcement, conserved hierarchical delegation with sibling survival and live `task::grow`, substituted allocator provider with `private_pages=0` anti-bypass and exclusive writable kernel transfer/revocation, retained external readers + unread queued grants + slot re-launch + subtree death without premature refund or account-reuse escape, and separate induced-metadata ceilings establishing a total-memory bound.
- `cathedral-harness --boot ... shared-ipc-test`: runs [profiles/shared-ipc.json](profiles/shared-ipc.json) across 5 live multi-process phases exercising cross-process shared-memory + `signal_and_wait` ping-pong, mapping isolation, early request/reply pending memory, pre-signal vs post-signal failure distinction, notification coalescing, `signal_all` waking 2 parked waiters without leftover entitlement, local drop vs `close_object`/`revoke_waits`/`cancel_waits`, denied foreign/wrong-right/retired handles, hostile-writer mailbox validation on `user-runtime/connection/` plus retained sealed-object/notification custody across producer death, real multi-process scoped self-coordination via `source/platform/libraries/coordination/` with direct P2P surviving discovery revocation and stale-incarnation rejection, and exact budget/notification/slot reconciliation.
- `cathedral-harness --boot ... update-test`: runs [profiles/update.json](profiles/update.json) across two cold boots on a 32 MiB guarded CoW volume with two separately compiled native app ELFs (`native-v1`, `native-v2`) exercising failed candidate admission refusal, immutable v2 installation and atomic `CHBATCH1` `LaunchRef`/`ReleaseMeta` publication while v1 runs, unauthorized child `UPDATE_NOTIFY`/`UPDATE_STATUS` refusal, owner-authorized non-blocking `UPDATE_NOTIFY`/`UPDATE_PREPARE`/`UPDATE_STATUS` with checkpoint-and-restart vs explicit deferral, non-blocking timeout + late-reply drain + forged reply rejection + exit-on-prepare preservation + empty-slot `PEER_CLOSED`, nested Matrix subtree teardown, cold-reboot persistence, and `volume-cli verify-guards`.
- `cathedral-harness --boot ... ipc-test`: runs [profiles/channels.json](profiles/channels.json) (channels, endpoint transfers, atomic initial-bundle rejection, ancestor CPU cap, sponsored channels, and recursive supervisor budgets).
- `cathedral-harness --boot ... admission-test`: runs [profiles/admission.json](profiles/admission.json) (recursive executable pools, load rollback, account funding, sibling survival).
- `cathedral-harness --boot ... matrix-test`: runs [profiles/matrix.json](profiles/matrix.json) with `qemu-runner --verify-matrix matrix` (two matrix instances and two leaf apps checking local views, clamped capture, attenuated keys, ancestor revoke, resize, and replacement).
- `cathedral-harness --boot ... matrix-storage-test`: runs [profiles/matrix-storage.json](profiles/matrix-storage.json) with `qemu-runner --verify-matrix matrix-storage` (two-level catalog delegation, stale binding refusal, revocation, and tree/provider replacement).
- `cathedral-harness --boot ... compositor-test`: runs [profiles/compositor.json](profiles/compositor.json) with exact 1024x768 scanout pixel checks ([lab guide](../../source/distribution/lab/compositor/README.md)).
- `cathedral-harness --boot ... pointer-test`: runs [profiles/pointer.json](profiles/pointer.json) driving PS/2 mouse input over QMP and verifying exact scanout pixels ([pointer lab](../../source/distribution/lab/compositor/POINTERS.md)).
- `cathedral-harness --boot ... session-test`: runs [profiles/session.json](profiles/session.json) verifying waits, input regions, key masks, compositor/host/input-source replacement, 120 drag reports, and exact scanout pixels ([session guide](../../source/distribution/lab/compositor/SESSION.md)).
- `cathedral-harness --boot ... matrix-desktop-test`: runs [profiles/matrix-desktop.json](profiles/matrix-desktop.json) across both cold boots checking clipping, focus isolation, subtree replacement, and nested key-to-scanout timing.
- `cathedral-harness --boot ... interactive`: opens QEMU interactively against `build/boot-harness-rs/cathedral-storage.raw` (Ctrl+C stops; serial output writes to `serial.log`).

## Composition, resource limits, and timing analysis

`source/distribution/profile.json` selects the boot package, target, and user ELFs while keeping kernel code in `source/kernel/` and drivers in `source/platform/drivers/`. `startup.initial` and `startup.launches` accept `cpu_budget_us` in `0..100000` and `ipc_channels` in `0..20` (default 4, at most 32 total), validated by [resource-budgets](resource-budgets/build.omg) and kernel admission. Storage profiles may list `startup.programs` and `startup.realm_programs`, installed under root 0 via [storage-lab](../../tools/storage-lab/build.omg) with 2 MiB trimmed-program size checks.

[artifact-capture](artifact-capture/build.omg) captures compiled roles into content-hashed loadable ELF artifacts. The [rendering fixture](../../source/distribution/lab/rendering/README.md) runs host pixel benchmarks via pure-Omega `source/distribution/lab/rendering/host/build.omg`, and `tools/boot-harness/harness-cli/` runs standalone UEFI kernel policy and boot checks.

Timing and trace analyzers run directly in pure Omega:
- `build/tools/desktop-timing/omega-program report <artifact-dir>` summarizes `boot-N-latency.json` and `boot-N-boot-timing.json`.
- `build/tools/desktop-soak/omega-program report-dir <artifact-dir>` validates soak heap headroom (`>= 32 KiB`), accounting floors, and cold reopen summaries.
- `build/tools/control-timing/omega-program <serial.log>` breaks `Matrix t:` intervals into elapsed, charged CPU, and off-CPU time.
- `build/tools/trace-timing/omega-program hop-latency <serial.log>` and `startup-timeline <serial.log> [INDEX]` analyze stage hop latency and matrix startup request timelines.

Runs default to QEMU TCG (`-machine q35 -cpu Haswell -accel tcg -smp 1`); compare timing numbers only within the same accelerator.

