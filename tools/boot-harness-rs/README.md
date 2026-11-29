# Rust boot harness

Run `python tools/boot-harness-rs/run.py --smoke` from the repository root.
This builds the separate `source-rs/` Cargo workspace and exercises its UEFI
handoff under QEMU/OVMF; the full suite takes about 40 s on the reference host
against a 120 s default timeout. Its serial log carries the kernel's phase
report and, from the IPC echo client, `STORAGE_TRACE ipc-roundtrip 32 <fastest us> <total us>`:
eight bursts of 32 round trips between two small tasks, the fastest burst and
the whole exchange. The fastest burst is the switch cost every forwarding hop
pays with no timer tick or host preemption inside it. Host-side Python only; no
extra Python packages.

For the OS desktop in VS Code, open the repository root and press **F5** with
**Cathedral: Build & Run in QEMU** selected. It runs the same default composition as:

```powershell
python tools/boot-harness-rs/run.py --release --window --fresh
```

Each normal F5 launch starts a fresh prototype. After a successful build, it moves the saved disk and installation
receipt into `build/boot-harness-rs/before-fresh-*` and seeds a fresh disk with
current stock programs. Recreate users. To keep state across launches, select
**Cathedral: Resume Saved Lab in QEMU**, or omit `--fresh` from the command.
Old lab users/templates are not a compatibility
target. The reset refuses a busy disk and rolls back if moving the receipt fails.

Click **NEW USER** to create a user, click its avatar to enter, then click
**Notes**, **Colors** or **Split** in its chrome and click the program to focus it. Notes:
type, F1 save/check, F2 reload. Colors: Enter changes color. Notes and Colors have an **X**
button; Notes presents Save / Discard / Cancel for a draft, or Discard / Cancel
when storage is absent. Closing an app no longer requires using the launcher.
Selecting a user removes the boot picker and gives the user the full display,
with its taskbar at the bottom. There is no logout UI yet; restart QEMU to select
another user. The picker shows horizontal user tiles, and the user's launcher
shows only app tiles. Storage attenuation remains a platform mechanism, without
a test toggle in the normal desktop. Default QEMU input uses absolute coordinates
when its virtual mouse is available, with PS/2 fallback.
The user's taskbar has SETTINGS for saved bar height and outer spacing.
Save persists and applies the layout immediately; running apps keep their state.
Cancel returns to apps without saving local edits. SAVED; RESTART means live
application was refused even though the save committed; retry Save or restart.
Build output and serial diagnostics appear in the integrated terminal. Close
QEMU or press Ctrl+C there to stop. This uses VS Code's terminal launcher, not
an attached kernel debugger.

Close the previous QEMU before starting another F5 session. On Windows the
default launcher checks for a busy saved disk before building or replacing boot
files, and reports how to stop the existing session. It does not terminate the
guest or discard unsaved work. This is an early diagnostic; the installer and
QEMU still enforce their locks when opening the image.

The desktop retains `build/boot-harness-rs/cathedral-storage.raw`. First launch
builds the host formatter and creates the image; later launches preserve it.
Existing files are never automatically reformatted. On launch, old 4, 8 or
16 MiB database extents are backed up and grown offline to 32 MiB, preserving
every record, volume identity and outside guard bytes. Compacted engine extents
are not necessarily powers of two; redb doubles their usable pages and adds
metadata on growth. The physical extent leaves transaction space for this while
the independent logical root allowance is 8 MiB; installed
code and saved nested snapshots count too.
The desktop's explicit readable-label migration also updates recognized stock
launchers inside existing users. Old Notes/Colors gain labels while keeping
their code and saved data. Customized/unrecognized programs remain untouched.
Changed installs save a complete `.before-compact-<digest>.raw` backup before
preparation. Realm entries in the profile's `realm_programs` list are placed
under each recognized stock user by path: a program (built from its package), a
`folder`, a stock `matrix_config`, or a `copy` of an earlier entry's subtree,
which the installer enumerates before writing so it may land inside its own
origin; that is how the nested desktops are prebuilt five levels deep. Every
build prints each trimmed program's size as a share of the 2 MiB object
limit, and a program over it is refused there and again at install, since the
store would otherwise refuse its head as corrupt on first read.
Program publication, stock-copy refresh and named additions run on a
private larger host scratch disk. The resulting database is compacted, checked
against the assigned extent and cold-compared before publication to the locked
saved disk. Rejected program preparation leaves its bytes and receipt unchanged
after any successful extent growth; unchanged installs on current-size media do
not open it. Quota admission follows all stock and named program replacements,
so mixed generations are never mistaken for the final live set. Collection under
pressure preserves current data and pins.

The full-image publication is offline maintenance, not a power-loss-atomic disk
transaction. Ordinary publication errors attempt to restore the original; an
interruption during that copy requires restoring the content-named backup.
Direct standalone migration commands still create their older per-stage backups.

The fixed extent and root quota remain lab limits; maintenance failures stop
installation without formatting.

If F5 builds but no QEMU window appears, check the integrated terminal. An image
from before programs were installed as objects can fail with "holds something
other than a program". Move `cathedral-storage.raw` and its `.programs` sidecar
(if present) to backup paths, then launch again to create a fresh desktop.
The backup preserves the old data; this is a fresh installation, not a migration.

For a retained desktop disk, run
`python tools/boot-harness-rs/colors_test.py IMAGE --users 2 --user 2`
(adjust counts to the disk). This only opens a disposable copy, upgrades its
stock programs, launches Colors before any other app, verifies a saved toggle,
close/reopen and cold-boot persistence. It rejects provider retirement and
panics, and records launch timing. This catches upgrade-garbage stalls that a
fresh desktop fixture misses. Add `--recovery` to inject one lost committed-save
reply using the existing provider gate: the user must remain alive, Colors
must reconcile, and the saved result must survive cold boot. The fixture's
profile is written only under its artifact directory.

`python tools/boot-harness-rs/desktop_test.py` exercises this exact default image
using physical input, repeated app launches, draft protection and cold-boot saved
text checks on a disposable disk. [Distribution navigation](../../source-rs/distribution/README.md)
connects the shell, apps and platform providers.

`python tools/boot-harness-rs/launcher_recovery_test.py IMAGE` takes a one-user
desktop fixture and modifies only disposable copies. It crashes the configured
launcher with an unsaved Notes draft, checks one local retry, fresh layout
authority, a second crash without a loop, continued app input/save/close and cold
persistence. Separate cases check clean exit, immediate repeated startup failure,
explicit owner STOP and storage revocation. Test-only keys and owner probes are
absent from F5; the test also builds into a separate ESP.

`python tools/boot-harness-rs/hierarchy_test.py PATH/guest.raw` takes a one-user
desktop fixture and edits disposable copies. It verifies that a renamed launcher
works through its updated saved path, an extension-looking text document stays
out of executable filtering, installer reruns preserve edits, and a missing
launcher returns to the picker without a panic. It does not edit the source image.

`python tools/boot-harness-rs/settings_test.py PATH/guest.raw` takes a one-user
desktop fixture and uses a disposable copy. Physical clicks check Cancel, Save,
live placement with Colors and a dirty Notes draft, the saved layout after cold
boot, and a newly created user retaining the template defaults. `--recovery`
instead runs two boots with
one deliberately lost settings-save acknowledgement and verifies readback before
retrying. Generated recovery profiles and disks remain inside the artifact directory.

`--profile PATH/profile.json` selects another desktop composition for those same
settings checks. Use a one-user fixture created with that composition, so existing
user copies contain the executable under test. For retained Omega layout work,
`python tools/boot-harness-rs/omega_layout_test.py --mode complete` holds the
parent's COMMIT while checking owner HEALTH, input, the old displayed placement,
the exact Notes draft and later launches. `--mode refuse` rejects that commit;
`--mode cancel` stops a captured sibling during the hold and checks recovery.
Each mode includes cold reopen; run the settings suite separately to verify a
changed arrangement persists across reboot.

`--render-race` instead enables test-only Notes gates during surface creation
and bitmap publication. The driver observes each gate, changes layout through
the real settings UI, then checks that both invalidation paths ran, the document
loaded only once, and typing still works. These delays never enter the normal
F5 build. This mode and `--recovery` are mutually exclusive.

The build harness captures each compiled role in [artifacts.py](artifacts.py)
before Cargo reuses its package output path. It uses [elf_trim.py](elf_trim.py)
to retain loadable bytes and program headers, leaving Cargo's debug binary intact.
Debug information therefore cannot exhaust the boot bundle's file-size limit.
Paths include the content digest,
so changing cached feature sets changes the kernel build's watched ELF inputs
even when Cargo restores an older timestamp. This prevents a normal build from
reusing a previously bundled recovery image. Check with `python
tools/boot-harness-rs/artifacts_test.py`; keep builds of different profiles sequential.

The `notes`, `matrix-database` and recovery profiles remain focused engineering
fixtures. Their tests are `matrix_database_test.py --release --notes` and
`--release --notes-recovery`; they add isolated catalogs, exact glyph checks,
workload timing and an independent database oracle. Recovery profiles are
build-only in `run.py`.

Add `--trace-storage` for opt-in timing. Run
`python tools/boot-harness-rs/matrix_database_test.py --release --recovery` for
provider cuts, a real startup save timeout, sibling interaction, explicit grants,
exact readback and cold restoration on a disposable image. It emits timing and ATA
CSV files. See the [object store guide](../../source-rs/platform/libraries/database-objects/README.md)
and the [notes guide](../../source-rs/distribution/applications/notes/README.md)
for navigation, interpretation and remaining recovery limits. `database_image_test.py`
checks that ordinary image preparation preserves existing bytes and refuses malformed
file extents.

`python tools/boot-harness-rs/volume_test.py --release` runs the separate
[volume transport proof](../../source-rs/platform/libraries/storage-volume/CHARTER.md).
It builds [profiles/volume.json](profiles/volume.json), creates a new guarded image,
and makes four boots for byte IO/flush, cold reopen and damaged-envelope cases.
The full-image comparison and host engine reopen retain artifacts under
`build/boot-harness-rs/volume/`. Omit `--release` for the debug proof. Guest redb
execution is still pending; this exercises its volume envelope and block boundary.

`python tools/boot-harness-rs/run.py --matrix-storage-test --release` selects
[profiles/matrix-storage.json](profiles/matrix-storage.json) and checks private
catalog delegation through two matrix levels, stale binding rejection, revocation
and tree/provider replacement. The proof uses a reset private disk at
`build/boot-harness-rs/matrix-storage-test/test-storage.raw`; it never touches the
ordinary interactive disk. The guest starts at
[storage/storage.rs](../../source-rs/distribution/desktop/storage/storage.rs).

`source-rs/distribution/profile.json` selects the boot package, target and named user ELF programs. The
Cargo workspace keeps kernel implementation under `kernel/` and the UART under
`platform/drivers/`; replacing the distribution does not require moving those.

Ordinary boots build `startup.initial`, `startup.launches` and the executable
catalog. The kernel admits the initial desktop owner; `distribution/desktop`
starts providers and admits apps through recursive matrices. The kernel fixtures below are compiled
only with `--smoke`. `--kernel-only --smoke` runs kernel and raw-user tests without
building any platform service or distribution executable. `--kernel-only` boots
the kernel alone. `--profile tools/boot-harness-rs/profiles/minimal.json` supplies
only a hello initial program, with no child or display grant.

The smoke boot checks cooperative and timer-preempted tasks, dynamic admission,
task-slot exhaustion, allocation-failure rollback, stale IDs and repeated stack,
page-table and heap reclamation while a non-yielding peer stays alive. Use
`--release` for the optimized path. Expected-fault runs remain separate.
Both the x86 runner and `arm64/run.py` support kernel text/data write, heap/stack
execution, physical-alias execution and guard probes; see the
[kernel protection guide](../../source-rs/kernel/arch/memory/README.md) for commands
and exact assertions.
The composed image also checks isolated ELF programs and capability-addressed
IPC: echo exchanges, stale local handles, raw-name collisions, rights, backpressure, checked copyout,
and blocked-receiver wakeups on revoke or peer exit/fault. Each session must
return to its heap and physical-frame baselines. The userspace supervision fixture
keeps one client alive across 32 service crashes/restarts and checks explicit
reconnection, retired task/endpoint tickets, wait copyout, parent-exit cleanup,
and failed admission with live peers.
Its restart commands and echoes use shared IPC with per-incarnation transport
reclamation checks; lifecycle/CPU gates use notifications. See the
[supervision proof guide](../../source-rs/distribution/lab/supervision/README.md)
for the remaining copied fixtures and intentional authority probes.
The watchdog fixture then recovers four blocked and four non-yielding services
using clock grants, deadline waits and owner-authorized cancellation. An independent
observer must progress before cancellation; an all-blocked session must also wake
on its deadline. Completed outcomes, stale cancellation tickets and complete memory
reclamation are checked as well.

The memory fixture allocates private pages, seals buffers to a boot-approved peer,
and tests RO/NX permissions, guards, stale tokens, zeroing, budgets and both peer
failure paths. It injects allocation failures at each backing/table boundary and
requires complete heap/frame reclamation. Ordinary screenshot and interactive
checks include the app's shared pixel tile. Recovery/storage builds also require
malformed pixel buffers to complete with errors and release their read leases.

The [rendering fixture](../../source-rs/distribution/lab/rendering/README.md) then
compares direct rows and flattened shared leaves on real guest pages. It checks
that a native writer can bypass a software span inside its granted page, while
an unmapped page boundary faults. Two sessions assert page-edit/IPC counts and
full reclamation. Host pixel-copy and padding measurements have a separate runner
at `tools/rendering-lab/run.py`; these experiments do not adopt a surface protocol.

The display fixture launches a platform display-service ELF and a separate
distribution client. It verifies redraw after a provider fault, unrelated task
progress, exclusive device mappings, NX/guard faults and all failed-admission
budgets. The default QEMU display device must provide a linear RGB/BGR GOP mode.

`--window` opens the QEMU display for an ordinary interactive boot; Ctrl+C
stops that run. `desktop_test.py` is the bounded scanout check of that same
composition; it needs no GUI or extra Python packages. Every capture waits for
userspace startup readiness and rejects accidental lab execution.
Interactive serial output also goes to `serial.log` in the printed boot output
directory (`build/boot-harness-rs/interactive/` for default F5). Each boot replaces
that log; copy it before restarting when investigating a failure.

See [the Rust lab guide](../../source-rs/README.md) for setup, ordinary boots,
firmware overrides, logs, checks, current limitations and the bring-up sequence.
The existing `tools/boot-harness/` continues to build and boot Omega.

Smoke additionally checks a full three-child/two-link graph across 16 alternating
app/provider replacements and complete memory reclamation. The readiness fixture
checks two receive channels, first-ready precedence, no-consume observations,
denied clock/rights, peer closure and all-blocked timeout. Existing deadline,
copyout, late reply, exclusive-device and admission-failure coverage remains.

The standalone Omega stock matrix can be selected with `--omega-desktop`:

```sh
python tools/boot-harness-rs/run.py --release --window --fresh --omega-desktop
python tools/boot-harness-rs/desktop_test.py --omega-desktop
```

The launcher and regressions share [desktop_composition.py](desktop_composition.py).
It selects Omega for the root, user and nested matrices; the kernel and hardware/
storage providers remain Rust. F5's default is unchanged while the everyday
variants are being qualified; see [the handoff](../../TASKS_RUST.md#shared-omega-desktop-launcher-qualification).

## Retained compositor profile

`python tools/boot-harness-rs/run.py --compositor-test` selects
[profiles/compositor.json](profiles/compositor.json), runs client/provider failure
probes, and independently validates all final scanout pixels. Add `--release` for
the optimized build. For a visible run use `--profile tools/boot-harness-rs/profiles/compositor.json --window`.
The [lab guide](../../source-rs/distribution/lab/compositor/README.md) describes
scope, authority, retained storage and the experimental limitations.

## Pointer interaction profile

`python tools/boot-harness-rs/run.py --pointer-test` drives the PS/2 mouse through
QMP, checks capture and app/source recovery, and compares every final scanout
pixel. Add `--release` for the optimized build. It writes
`build/boot-harness-rs/pointer-test/display.png`. See the
[pointer lab](../../source-rs/distribution/lab/compositor/POINTERS.md) for the
interactive command, gestures, protocol ownership and bounds.

## Persistent session profile

`python tools/boot-harness-rs/run.py --session-test --timeout 60` selects
[profiles/session.json](profiles/session.json). It checks event waits,
explicit input regions, delegated key masks and a separate child app clipped by
its host. It replaces the compositor during a drag, preserves the child through
host replacement, and replaces the input source while a key is held. The host
compares every scanout pixel at several stages. Add `--release` for the optimized
build. Output is `build/boot-harness-rs/session-test/display.png`; see the
[session guide](../../source-rs/distribution/lab/compositor/SESSION.md) for the
interactive command and F4ÃƒÂ¢Ã¢â€šÂ¬Ã¢â‚¬Å“F7 recovery controls.

Normal session startup skips destructive bring-up probes. Add `--startup-probes`
to run those and the full-screen repaint timing probe. Session tests also drive
120 mouse reports at roughly 100 Hz and check exact motion, release and continued
keyboard input; `latency.json` records the final cursor observation time. The
interactive scene includes readable controls, focus status and recovery notices.

Add `--pressure` to `--session-test` or the interactive session profile to add a
peer that exhausts page/object grants, floods the compositor without reading
replies, and repeatedly spins/faults before supervised replacement. The same
interaction checks run under load; logs and images use the `pressure-session-test`
directory. See the [pressure lab](../../source-rs/distribution/lab/compositor/PRESSURE.md)
for navigation, checks and limits. Ordinary boots do not enable this workload.

## Recursive matrix boundary profile

`python tools/boot-harness-rs/run.py --matrix-test --timeout 60` selects
[profiles/matrix.json](profiles/matrix.json). It runs two instances of the same
matrix provider and two isolated leaf processes, checks local-only views,
clamped capture, attenuated keys, ancestor revocation, resize and replacement.
Add `--release` for optimized verification. This profile has no display grant;
its [guide](../../source-rs/distribution/desktop/README.md) documents the
execution paths and remaining environment/lifecycle work.

## CPU turn sharing and measured ceilings

The broader `--smoke` profile includes a
[CPU sharing fixture](../../source-rs/kernel/core/scheduler/README.md): one and then
three non-yielding descendants compete with an independent outer account. The
guest checks preemption shares, descendant progress, loan return and reclamation.
It also measures capped execution under single/nested spinners, competing yield
loops, repeated replacement and an all-throttled idle session. Reports include
direct/subtree microseconds and exhaustion counts, with heap/frame reclamation.

Each `startup.initial` or `startup.launches` entry may set `cpu_budget_us` to an
integer 0ÃƒÂ¢Ã¢â€šÂ¬Ã¢â‚¬Å“100000. For example, 20000 supplies a 20 ms burst and continuously refills
at 20% of one CPU. Zero/default adds no local cap; ancestors still constrain the
account. Limits persist through replacement and loans. These are token-bucket
ceilings, not fixed windows or guaranteed reservations, so their sum need not fit
one CPU. [resource_budgets.py](resource_budgets.py), boot generation and kernel
admission validate the values. The 100 Hz timer permits overruns which become
debt; the QEMU-calibrated clock and unpreemptible kernel work do not establish
hard real-time bounds. See the [accounting contract](../../source-rs/kernel/core/scheduler/README.md).

## Ordinary application IPC profile

`python tools/boot-harness-rs/run.py --ipc-test --timeout 90` selects
[profiles/channels.json](profiles/channels.json). Add `--release` for optimized
binaries. The parent creates runtime channels, moves endpoints to an ordinary
worker, exchanges messages and repeats cancellation with queued transfers. It
also launches children with complete initial endpoint bundles passed to main,
checks atomic rejection, and cancels children using their initial connections.
This is headless and terminates at the guest's success marker. Logs live in
`build/boot-harness-rs/channels-test/`. The [guide](../../source-rs/distribution/lab/channels/README.md)
explains local names, backed reservations, limitations and code entrances.
The initial account has a 50 ms CPU burst with 50% refill; every worker inherits
that ancestor ceiling. This also exercises non-default profile-to-kernel CPU limits.
The sponsorship scenario retains channels across creator restarts, rejects
creation at the account limit, proves sibling capacity and recovers after closure.
The same proof now delegates launch budgets through three identical recursive
supervisors, exercises subtree cancel/exit/restart, and keeps an omitted sibling
alive. Its [admission guide](../../source-rs/distribution/lab/channels/README.md#recursive-child-admission)
distinguishes the finite boot-approved budgets from future manifest/resource policy.
[protocol_test.py](protocol_test.py) monitors both this proof and the matrix proof.

Each profile `startup.initial` or `startup.launches` entry may set `ipc_channels`
to an integer 0..20 (default 4 regardless of task count). Reservations for all
initial and dormant launch accounts must total at most 32. Charges persist
across replacement until both channel endpoints close. Launch loans preserve
the same account; they do not grant fresh capacity. [resource_budgets.py](resource_budgets.py)
validates this before executable builds; boot configuration and kernel admission
also validate the bound. Run `python tools/boot-harness-rs/resource_budgets_test.py`
for profile validation tests. Existing boot connections use a separate fixed arena.

## Desktop over the Omega stock matrix

`python tools/boot-harness-rs/omega_desktop_test.py` composes the stock desktop
with the [standalone Omega stock matrix](../../source/distribution/matrix/process/README.md)
in the root matrix's launch and in place of the stock realm's user template,
under the ordinary `shell` supervisor. The proof reads the supervisor's and
the services' startup lines, creates and enters a user through the picker,
sees the user's matrix configure itself from its realm and paint its
launcher's tiles, clicks the Colors tile so the launcher launches Colors into
the workspace, sees Colors paint its view, indicator and checker image through
both matrices, moves the pointer over QMP and checks that the compositor's
cursor follows it, then clicks Colors and presses Enter and sees the saved
colour. Logs and a PNG are in `build/boot-harness-rs/omega-desktop/`.
The slices still missing from that program are listed in its README.

`python tools/boot-harness-rs/omega_desktop_test.py --profile-only` writes the
same composition and prints its path; `desktop_test.py --profile <path>`
then runs the whole F5 desktop test over the Omega matrices, which measures
how far the Omega stock matrix is from replacing the Rust host. Every stock
matrix in the realm, the nested desktops and their templates included, is the
Omega program in that composition, so the store shares one image between them.
`CATHEDRAL_CHECK_FRAMES=1` keeps the frame each passed check of the desktop test
saw, numbered in order beside the failure's screenshot.

## Integrated matrix desktop

This profile links the independent Omega Colors and matrix components into
Rust hosts. On Linux, set `OMEGA_BIN` to the compiler built from Omega
`c7333e5ca38bdecd90b9abd247bffa5706e90f72` and use its matching source
library. The cloud setup provides this pair through `build/cloud/bin/omega-components`.

`python tools/boot-harness-rs/run.py --matrix-desktop-test --release --timeout 120`
uses [profiles/matrix-desktop.json](profiles/matrix-desktop.json). The existing
compositor and physical decoder are connected explicitly to a root matrix; the
root admits an inner matrix and sibling app, and the inner admits its own app.
[The verifier](matrix_desktop_test.py) checks scanout clipping and physical focus
isolation after guest-side subtree replacement. Logs and a PNG screenshot are in
`build/boot-harness-rs/matrix-desktop-test/`.

For interaction, run `python tools/boot-harness-rs/run.py --profile tools/boot-harness-rs/profiles/matrix-desktop.json --release --window`.
Click either app and press Enter. This is the integrated matrix path; the older
session profile retains its richer compositor regression experiments. The
[implementation map](../../source-rs/STATUS.md) distinguishes their current scope.

The matrix desktop also accepts `--pressure`: a non-yielding descendant shares a
20% CPU ceiling with the nested matrix/app. Both normal and pressure tests check
quiet apps, retained placement without repaint, subtree replacement and physical
input. The harness reports key-to-scanout latency; this is not a deadline guarantee.

`--admission-test` selects `profiles/admission.json`: recursive executable-authorized
process pools, failed-load rollback, retained-account funding and sibling survival.
Add `--release` for optimized execution. Profiles can set `startup.dynamic_tasks`;
initial + static launches + dynamic accounts must fit eight. Dynamic accounts
start with zero page/channel allowances and consume explicitly assigned funding.

For opt-in input timing, add `--trace-input` to the matrix desktop command.
`INPUT_TRACE <stage> <tick> <caller_cpu_us>` records source decoding, nested matrix
receipt, Rust probe app handling and completed paint. Native Omega apps instead
report receipt through the shared host. Ticks are nominally 10 ms; CPU totals
are caller-local, and logging perturbs timing. One capped-spinner comparison went
from 937 ms to 532 ms after atomic view/event polling removed redundant round
trips. The host measurement includes 160 ms of key injection sleeps and scanout
sampling; this is regression evidence, not a response-time guarantee.

`INPUT_EVENT source <key> <state> <tick>` records decoded keys and source resets.
`INPUT_EVENT matrix|omega <realm> <kind> <a> <b> <channel> <group> <tick>` records
non-motion events at each nested receipt and before resuming a native app. For
KEY, a/b are key/state; cancellations, retirement and descriptors also appear.
Names and realms are local diagnostic context, not globally comparable identities.
These records establish transport delivery, not whether the app acted on it.
The bounded formatter stays off a page-aligned diagnostic scratch frame; failed
bootstrap cleanup preserves child fault vector/address/instruction before reaping.

Profiles with storage may list `startup.programs`: packages the harness builds,
trims to their loadable bytes and installs into the storage image as objects
one, two, three and so on of the notes root, each optionally `inside` an earlier
entry; an entry marked `folder` is an empty object for others to sit inside. A
sidecar beside the image records what was installed, so an unchanged
set never reopens the image and a changed program is republished as a new
revision on the next launch. The installer replaces only programs: an image
whose objects at those numbers hold anything else is refused rather than
overwritten. The default desktop runs every program this way;
the matrix desktop uses `startup.executables` for code-only catalogue grants and
`dynamic_tasks` for unbound accounts. Owner-only matrix RUN requests reserve and
admit each app/matrix recursively; static launches remain for the root and devices.
Its test checks failed image delegation, nested exhaustion, repeated replacement,
and outside sibling survival. Channel allowances can be up to 20 per account
(global backing remains 32 and local dynamic-handle capacity is 20), allowing
a matrix to subdivide funding while retaining its own connection capacity.

The matrix desktop now checks owned surface allocation/exhaustion, stale-handle
rejection, removal of one object, retained movement, and whole-subtree stacking.
Apps display a light accent over their base color. CPU-pressure startup also runs
repeated admission and surface lifecycle probes, so it takes longer than the normal
profile; the scene-ready timer includes those checks. Both run the same renderer.

After adding owned surfaces, recent optimized pressure runs measured 469-907 ms
(907 ms with tracing enabled); normal optimized input measured about 190-200 ms,
including the harness's 160 ms injection sleeps. Atomic polling removes redundant
round trips, but equal turns, queued input and synchronous IPC still impose visible
latency in a spinner-saturated 20% subtree. No latency guarantee is claimed.

Physical-memory checks now run with `--admission-test`: nested exhaustion, an
outside sibling's allocation, failed-load refunds and repeated subtree recovery.
`--smoke` also checks retained physical charges and every load funding boundary.
`--matrix-desktop-test` requires visible sibling rendering while nested admission
fails, before restoring the normal tree. See the
[funding contract and implementation](../../source-rs/kernel/core/user_tasks/resources/physical/README.md).

## Funded heap and guest engine

`python tools/boot-harness-rs/database_test.py [--release]` runs the
[database proof](../../source-rs/distribution/lab/database/README.md): explicit heap
funding, exhaustion and fault reclamation, an acknowledged live-engine commit,
QEMU kill, cold guest recovery and independent host verification. It creates fresh
guarded images and never uses the ordinary session disk.

The installed **Split** program opens two persistent Notes in an independently
arranged matrix, each with its own scoped realm. Run
`python tools/boot-harness-rs/desktop_test.py --nested` for its mouse/keyboard,
close, live-resize, repeated teardown and cold-boot checks. This uses disposable
media and a private ESP; the saved interactive disk is untouched.

## Ordinary desktop timings

`python tools/boot-harness-rs/desktop_test.py --trace-storage --trace-input`
drives the normal installed desktop on a disposable image through two boots.
The test records user creation/login, Notes launches, typing, switching and saves.
Use `python tools/boot-harness-rs/desktop_timing.py <artifact-directory>` for a
compact report. `boot-N-latency.json` holds host observations and matched storage
and compositor samples; `boot-N-boot-timing.json` separates QEMU launch-to-QMP
from QMP-to-ready-marker. Build/install time is outside those boot measurements.

For the same measurements through the recursive desktop:

```powershell
python tools/boot-harness-rs/desktop_test.py --latency --trace-storage --trace-input
python tools/boot-harness-rs/desktop_test.py --nested-desktop --nested-depth 4 --pointer-stress --trace-storage --timeout 300
python tools/boot-harness-rs/desktop_timing.py build/boot-harness-rs/desktop/ARTIFACT_DIRECTORY
```

The [latency workload](desktop_latency.py) measures picker launch, user creation,
user entry, Notes launch, pointer movement, typing, saving and closing, from the
outer desktop through three Nested levels (four with `--nested-depth 4`). A cold boot checks saved text and
repeats the applicable phases. It uses a disposable disk and private ESP built
from the F5 composition. Reports, serial logs and per-depth screenshots stay in
that artifact directory. Compare operation counts as well as wall observations;
there is no host-independent performance threshold.

`python tools/boot-harness-rs/desktop_test.py --soak 12 --nested-depth 2 --trace-storage --timeout 400`
runs one long session through the [soak workload](desktop_soak.py): each cycle
enters the nested desktops to the selected depth, opens Notes there, checks the
text the previous cycle saved, replaces it with a cycle token, saves, closes the
app and tears the whole subtree down from the outer taskbar, then the next cycle
re-enters. A cold boot checks the last token and runs two more cycles. Every
cycle records its host-observed seconds, the provider's heap live/peak/capacity
from its own allocator reports together with the private pages and frames the
kernel charges it (whose quietest level per cycle must hold, since a reply page
nobody releases would raise it), provider request and collection counts, and
every matrix's account after it reclaimed a child (`matrix-reclaimed`: pages
and frames the kernel still charges it and the launch slots free again), the
nested desktop's after closing Notes and then the root's after the teardown,
which must match the first cycle's exactly and in order, and the shell's own
account (`shell-account`, sampled about once a second while it idles), whose
quietest level per cycle must hold as well. It fails on a
provider replacement,
offline storage, a matrix exit, a workspace exhaustion, a refused bulk reply, an
allocation failure, less than 32 KiB of provider heap headroom or drifting
kernel accounting.
`soak-boot-N.json` keeps the records; `python tools/boot-harness-rs/desktop_soak.py ARTIFACT_DIRECTORY`
prints them. Cycle times are upper bounds under host load, not a trend proof.
`--pointer-stress` moves the pointer throughout; depth 1 to 4 is accepted.
`--collection-pressure` (with `--trace-storage`) builds the storage provider
with its lab `collection-pressure` feature: every write collects first inside a
2 KiB workspace, so the windowed collector runs and splits live on the real
desktop's records, and the soak fails any cycle without such passes. Ordinary
builds never carry the feature.

[nested_existing_test.py](nested_existing_test.py) takes a saved disk path and
`--depth 1..4` (default 3). It copies the disk, builds the current kernel/providers
in a private ESP, and drives existing nested programs without an installer or
migration. It enters or creates nested users, edits/saves Notes, checks dirty
subtree close protection and clean collection, then repeats after a cold boot.
The fixture expects one outer User 1 and stock compact chrome. It fails on a
provider restart or matrix exit. The source stays untouched. Retained executable
snapshots can still fail where freshly installed current programs pass; this
replay deliberately exposes that distinction rather than upgrading the evidence.

`--trace-storage` also records recursive LOSS/CLOSE sends, answers, deferrals and
stale reply drainage. Incarnations and slots are local to each matrix, not global
process identifiers; do not correlate unrelated matrices by those values alone.
No close deadline or refusal policy is changed by tracing.

The Omega matrix's sparse control diagnostics also pair each value with a
`Matrix t:` sample: startup stamp, event/slot, monotonic microseconds and that
account's charged execution microseconds. Run
`python tools/boot-harness-rs/control_timing.py SERIAL_LOG` on these logs to
separate queue-to-dispatch and question-to-answer intervals into elapsed, charged
execution and off-CPU time. Startup stamps correlate instances within one boot;
they are not globally unique process identities. Charged time includes other
work the same account performed during the interval, including kernel work;
off-CPU time alone does not distinguish IPC waiting from scheduler contention.
The report also estimates trace cost from consecutive status/loss samples and
rejects incomplete pairs or regressing clocks. Do not combine separate boots.

Host observations include input spacing, QMP and screenshot polling; they are
upper bounds, not service CPU benchmarks or latency guarantees. Storage samples
include provider CPU, nominal 100-Hz ticks, sector/flush/poll counts and nested
collection/commit phases. Nested phases must not be added to the enclosing
provider total. The collection span includes the cheap ledger check when
automatic maintenance is skipped below pressure. Per-step `input` observations
record source presses, successive matrix receipt ticks, Notes receipt and Notes
paint begin/end. Source-to-Notes guest ticks describe delivery only for isolated
single-key steps; matrix account CPU values belong to different processes and
must not be paired. Notes paint includes its synchronous drawing IPC, not just
rasterization. Compositor samples cover redraw through framebuffer output. They
exclude app bitmap generation, matrix IPC and scheduling. Trace logging perturbs
execution; absent spans mean no measurement, not proof of zero work. CPU values
are compared only within the same producer; no scheduler time is inferred by
subtracting unrelated clocks. Every stage line also carries the kernel's
microsecond clock as its fifth value, one clock for every task, and
`python tools/boot-harness-rs/hop_latency.py SERIAL_LOG` pairs consecutive
stages of a request chain by it: the hop from a send to the next receive is
kernel delivery plus the wake of the receiving matrix, receive to admit and
admit to send are that matrix's own turn, and the provider's begin to end is
its work. Each matrix writes two `trace-calibrate` stamps back to back at
startup, and the report shows every stage net of that gap, which is what a
trace line itself costs, beside the raw figures. It reads the log in serial
order, so it describes one chain at a time, which startup is; overlapping
chains dilute its figures. Normal F5 builds omit these trace features.

`python tools/boot-harness-rs/startup_timeline.py SERIAL_LOG [INDEX]` reads the
same stamps for one matrix startup. From its calibration stamps (the last
matrix's by default, the deepest of a nested entry; INDEX picks another) it
lists every request of the matrix's chain that reached the provider, in
milliseconds after the start, with the console lines between, and stops once
the launcher has named its tiles after the matrix's configured line: that is
where the startup ends and the user's next action begins.

Every run emulates the CPU with TCG unless `run.py` or `desktop_test.py` is
given `--accel whpx`, which runs the guest under the Windows hypervisor. Paging
and the TLB are then the host CPU's, so a figure such as the hop between two
matrices shows what the kernel's address-space switches cost on hardware. TCG
rebuilds its software TLB whole on every root switch, global pages or not, so
under TCG that hop measures the emulator as much as the kernel. Compare timing
only with timing taken under the same accelerator. The guest cannot see QEMU's
VM port under WHPX, so the desktop runs there with `--relative-pointer`, which
the latency and soak workloads accept (the pointer steps then time paced
relative moves rather than one absolute position); every serial byte is a
hypervisor exit there as well, so a trace line costs about 0.9 ms against
0.25 ms under TCG and the net figures matter more than the raw ones.
