# Cathedral desktop

Default boot enters [main.rs](main.rs), then [session/session.rs](session/session.rs):
it starts display and the root matrix, configures workspace policy, starts input, opens
storage, runs the user picker over `Users`, launches each chosen user matrix, and
supervises storage. [shell/](session/shell/shell.rs) looks up `Login` and `Users` by path
in the supplied root. [Root control](session/control.rs) keeps one shared connection for
startup, shell commands, and storage regrants; helpers borrow it rather than wrapping raw
handles. [Display admission](session/admission/display.rs) uses a temporary shared
configuration port so the root's presentation endpoints stay untouched, dropping it once
the root is ready. Input startup uses its own shared HEALTH link and drops it after
acceptance, leaving only the source stream for input delivery. The owner funds four
writer pages, two reader pages, and eight channel/notification allowances (four
transferred display/source channels, root/storage control, plus overlap with retiring
display and input-startup streams, since remote readers and signal rights can stay
charged briefly after local drop). Kernel limits stay unchanged.
[Colors](../applications/colors/main.rs) is a separate installed app. See the
[distribution map](../README.md) for F5, controls, composition, and the interactive test.

A failed user `CONFIGURE` returns to a fresh picker showing CANNOT OPEN. Cleanup accepts
an already-collected child to avoid racing normal exit. App launch refusals and crash
messages stay in the launcher; the desktop never inspects user grandchildren. Missing
`Login` or `Users`, bad picker code, or picker death trigger the
[login recovery controller](session/shell/login.rs), which launches the boot-bundled
[recovery program](recovery/main.rs) with no storage realm to ask for an explicit retry.
[Storage startup](session/persistence/startup.rs) runs after display and input, polling
readiness without blocking their loops: a 3,000-tick timeout, crash, or non-`ready` reply
cleans up the task and stream and enables one manual retry.
[Bootstrap admission](session/admission/admission.rs) gives display, root, and input two
tries before starting storage or users, collecting tasks, closing owner endpoints,
restoring root funding, and checking resource baselines on each failure (all startup
waits use a 300-tick deadline and validate replies). Persistent root/input failure shows
**COULD NOT START / PLEASE RESTART** on display alone; persistent display failure logs to
serial without looping or touching a running user. The matrix retries a crashed taskbar
once without restarting its app.

Colors draws an X and handles pointer clicks in its
[Omega input handler](../../../source/distribution/applications/colors/app/session/input.omg).
A clean close returns normally and lets the matrix reclaim the slot; an uncertain save
requires a second CLOSE ANYWAY click and reports dirty on LOSS so the launcher cannot
silently close it.

[Shell handoff](session/shell/shell.rs) stops and collects the picker as soon as the
selected user matrix starts—before loading the user launcher—so no invisible login
process remains. The
[user matrix's configuration loader](../../distribution/matrix/service/children/configuration/configuration.rs)
places the launcher on the left and app in the remaining space across the full display
while the root keeps forwarding with no visible boot chrome. If the user matrix exits,
the owner starts a fresh picker, and storage recovery never regrants a retired picker. A
dropped storage binding alone does not mean exit: the owner keeps the remembered realm
unless the child's control stream returns PEER_CLOSED, avoiding login resets during
storage outages. The [replacement controller](session/persistence/replacement.rs) polls a
new storage provider nonblockingly (30-second cap for unclean-volume recovery; 6-second
per-operation cap), restoring grants to the live user and remembered child realms only
after readiness succeeds and logging real errors if it fails. Apps stay alive with their
drafts; Notes flags failed saves and keeps its close dialog open. Automatic recovery
allows at most three restarts per session (never refilling on healthy replies), after
which the launcher offers one manual save retry. Logout UI is absent; recursive
whole-user LOSS stays a headless proof.

The same `shell` build drives the standalone Omega stock matrix in the
[Omega stock matrix proof](../../../tools/boot-harness-rs/omega_desktop_test.py) as both
root and user template with unchanged shell commands.

Without `shell`, this package builds the probe desktop in [lab/](lab/desktop.rs): a
nested matrix beside an outside sibling with feature-gated fault probes (Colors' test
commands live in [lab/commands.rs](lab/commands.rs) and never ship in `shell`). Without
`desktop`, it builds the headless matrix fixture: [fixture.rs](fixture.rs) holds one
shared control client borrowed by scenario and storage helpers, watching lifetime when
idle. The [storage fixture](storage/storage.rs) also holds shared provider control
requiring an exact `ready` reply, and [recovery.rs](storage/recovery.rs) collects the old
tree and provider, drops control clients, and checks zero writer/reader, channel, and
notification charges before restarting.

Headless profiles fund one writer, reader, and notification per control stream (one at
the owner for input, two for storage, one at each root/provider peer) without changing
kernel caps or F5. Nested matrices and [leaf.rs](leaf.rs) use separate shared
interaction, storage, and child control: leaves finish control setup before acquiring
services, get a wait-only wake notification, and keep raw malformed storage requests for
boundary tests. One held LOSS replaces the old eight-reply FIFO check: repeated surveys
never enqueue or replay, a late clean reply cannot authorize a later dirty close, and
both leaf and sibling survive. Stock matrix has no copied parent-data or child-control
path.

Each leaf funds three transport writers/readers/notifications plus its publication page
and retained read. The nested matrix funds three upstream and three downstream streams.
The storage root also funds dynamic leaf loans and the loader's 256-reader forwarding
reserve (an allowance, not eager allocation). Both profiles list exact grants.

Run from the repository root:

```powershell
python tools/boot-harness-rs/run.py --matrix-test --timeout 120
python tools/boot-harness-rs/run.py --matrix-desktop-test --release --timeout 120
python tools/boot-harness-rs/run.py --profile tools/boot-harness-rs/profiles/matrix-desktop.json --release --window
```

The headless [profile](../../../tools/boot-harness-rs/profiles/matrix.json) defines
executables with no boot links. Distribution launches only the root matrix and lends it
child launch grants; the root launches an inner matrix and outside sibling, and the inner
launches its leaf. Only direct parents hold child handles and private ports, installing
parent endpoints via IPC.

[main.rs](main.rs) selects distribution policy or leaf mode. Follow
[scenario entrance](scenario/scenario.rs) through layout,
[confinement/input](scenario/checks.rs), and [subtree replacement](scenario/recovery.rs).
Owner commands route down child slots asynchronously so waiting on a child cannot
deadlock its upward viewport query; child connections cannot invoke owner routes, spawn,
stop, inspect siblings, or read global pixels.

Checks preserve local views, pointer capture, key narrowing, revoke/resize, and fresh
bindings. Replacement stops only the inner matrix while the kernel reclaims its leaf,
returning the launch budget to admit a fresh subtree beside the surviving sibling.

## Storage integration

`--matrix-storage-test --release` enters [storage/storage.rs](storage/storage.rs),
sharing [fixture.rs](fixture.rs)'s tree and matrix binary while adding two private object
roots at the root. It verifies recursive grants, sibling isolation, stale revisions,
mid-transaction revocation, replacement, subtree realms, subtree copies, and persistence
across tree/provider restarts with no disk or provider links in leaves. See
[storage scopes](../../platform/libraries/matrix/world/storage/README.md).

## Visible integration

[Desktop policy](session/session.rs) sets layout and initial look, while the platform
matrix handles input, clipping, and child startup at both levels. Only the root gets
compositor and physical-source endpoints; apps get interaction, catalog, and a local wake
receiver. [Colors](../applications/colors/session/session.rs) waits for input/view wakes and
submits an oversized rectangle clipped at every level.

The probe desktop receives code grants and a funded process pool staged into the root by
[startup admission](session/admission/admission.rs); owner-only RUN funds descendants at
each level. The shell runs the chooser via RUN_OBJECT, opens slots with LAUNCH_POLICY,
lends one boot recovery binary with LAUNCH_IMAGES, and sets it as LAUNCHER_FALLBACK
before CONFIGURE (preserving any already-configured launcher's retry allowance). On
exhausted retries, that recovery binary runs in the taskbar strip with no storage or
child capacity and triggers one retry on click; ordinary apps inherit no catalogue
grants. Tests verify rollback, frame exhaustion, and repeated subtree replacement, while
device launches remain static.

[Owned surfaces](../../platform/libraries/matrix/world/surface/README.md) use local
handles and conserving budgets: each app owns base and accent rectangles clipped and
translated per hop and flattened by the root without ancestor pixel copies. Same-size
moves replay without app traffic; epoch changes, release, and teardown retire old
handles.

Click an app and press Enter to save and change color; the ordinary profile keeps
`build/boot-harness-rs/matrix-desktop-storage.raw` and restores colors on reboot (each
app uses object 2 in its root, since object 1 in root 1 is reserved by legacy empty
initialization). No app gets a provider link or disk grant.

`--matrix-desktop-test` enables `desktop-probes` on a disposable disk, running
[recovery checks](lab/recovery.rs) for revoked writes, stale bindings, crashes with
staged pixels/data, focus loss, and sibling survival, then cold-booting the same disk to
check saved colors (logs go to `first-boot-serial.log` and `serial.log`). Ordinary window
boots skip these probes.

The test injects real PS/2 mouse and keyboard input, verifies focus isolation, clipped
scanout, and startup replacement. The physical source shares controller/decoders on a
dedicated input-only stream, and only the root holds the compositor link.

This renderer has two direct children per matrix, 16 root surfaces, and sealed RGBX
images (without the older session's text, synthetic pointers, or full scene snapshots)
and uses no hard-coded two-level path keys. [Provider recovery](lab/providers.rs)
rebuilds the root tree after input/display loss; [storage stalls](lab/stalls.rs) prove
sibling repainting during blocked saves and readback reconciliation after restart. The
[nested peer](lab/stalls_peer.rs) shares the saving app's matrix, handles input and
repaints before the storage deadline, and survives revocation, provider restart, and
sibling exit (keeping volatile state because only the saver holds the catalog grant). See
[STATUS.md](../../STATUS.md); protocol locality does not prove timing isolation.

Retained rectangles survive placement moves; startup probes verify idle apps neither
repaint nor burn 20 ms/s of CPU. `--matrix-desktop-test --pressure --release --timeout 180`
adds a non-yielding spinner inside a 20% nested CPU cap beside storage, recovery, and
cold reboot, swapping in the interactive peer during the stall test before restoring the
spinner for physical-input latency checks. The ordinary profile reserves the same four
descendant slots with three outside probes and no spinner.

Positional profiles use the same shared display-config and root-control clients as F5:
the small Colors profile funds eight owner channel/notification allowances (four moved
channels plus root, storage, input readiness, and retiring display setup), two for
display, two for input, three for storage, and 49 for root (45 for Notes), with four
writer and three reader pages at the owner and one extra control stream at the root.
Provider control and [fault gates](lab/gate.rs) share one client for setup, health, and
gate queries/releases. The [source fixture](lab/source.rs) takes the untouched ingress
pair into a shared client for input injection during storage stalls, verifies it rejects
owner/display calls and blocks driver admission, then rebuilds the disposable tree on a
fresh pair (test-only; never in F5). `--trace-input` logs timing diagnostics without
latency guarantees. Compact rect packets skip BEGIN/stage/COMMIT hops and publication
yields to the event loop, with no priority, budget donation, or latency guarantee.

Owner-only `RUN_MEMORY` sets the physical frame grant for the next `RUN` on an empty slot
(consumed on failure too; default `RUN` gives 288 frames per account) without changing a
running child's funding. See
[physical-memory guide](../../kernel/core/user_tasks/resources/physical/README.md).

## Database desktop and save recovery

The [object store guide](../../platform/libraries/database-objects/README.md) documents
the store; `matrix_database_test.py` runs provider recovery and timing tests. Desktop
[persistence](session/persistence/persistence.rs) watches provider exit, retired streams,
and health probes, restarts storage, and restores root and nested grants while apps stay
alive. [Colors state](../applications/colors/session/state.rs) keeps confirmed colors, draws
a red mark on failed saves, and reconciles on Enter instead of toggling again. Test-only
[database recovery](lab/database_recovery.rs) drives startup timeout, pre/post-commit
cuts, sibling interaction, and readback, starting its temporary peer before gating the
startup save so admission never waits on storage.

`trace-storage` logs app, matrix, and provider phases (omitted from ordinary builds)
without adding kernel storage policy or global names. Timeouts never let apps revive
retired bindings. After three session restarts (or a failed reopen), storage stays
offline; lost app transports require app restart. Standalone restart-budget tests run
via:

```powershell
python tools/boot-harness-rs/recovery_policy_test.py
```

The `notes` profile swaps [notes](../../../source/distribution/applications/notes/README.md) in for Colors and
funds its retained/replacement image pages while keeping app protocol and drafts inside
Notes.
