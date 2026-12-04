# Follow the running distribution

The [desktop and recovery contract](../../wiki/spec/human_surface/compositor_and_seat.md)
keeps taskbar and background apps replaceable while keeping protected outer recovery
chrome. The OS-key long-press escape is not implemented in this lab; launcher restarts
and child close do not yet provide that guarantee.

Press **F5** at the repository root, or run:

```powershell
python tools/boot-harness-rs/run.py --release --window
```

F5 boots to a full-screen user picker with avatar tiles. **NEW USER** copies the hidden
template; clicking a user opens its workspace. The user gets a bottom taskbar with
**Notes**, **Colors**, **Split**, and **Nested** tiles and the rest of the screen for the
active app. Click an app to focus it. Notes and Colors each have an **X**; Notes prompts
**Save / Discard / Cancel** for unsaved work. Ordinary UI has no storage test toggle,
extra launcher entry, or permanent status bar.

[Split](../../source/distribution/applications/split/README.md) runs two persistent Notes side by side in its own
matrix. **DEEPER** checks both for unsaved work, then starts another Split under a
separate saved realm. Both levels manage their own layout and narrow child services; an
unfunded deeper level shows **NO ROOM** without losing drafts.

**Nested** launches a scoped copy of the same login and desktop inside the app area. You
can create and enter an inner user and run Notes or Colors whose files stay inside that
Nested realm. Close it from the outer taskbar X; any unsaved descendant blocks closing.
Owner-mediated funding supports four nested desktops inside the outer one with a leaf app
at the bottom; hitting process, surface, or memory limits shows **NO ROOM** (close other
outer apps first). This is a bounded composition proof, without authentication,
encryption, or hardware virtualization.

Notes stores up to eight 240-character notes: **F1** saves or reconciles, **F2** reloads,
**F3** duplicates a saved note, **F4** switches notes. Colors cycles on **Enter**. Arrow
keys and Enter navigate a focused picker or launcher. Installed
[Colors](../../source/distribution/applications/colors/README.md),
[Notes](../../source/distribution/applications/notes/README.md), and Background run as
standalone Omega processes with the same controls and scoped storage; chooser and matrix
still use Rust hosts. Logout is not implemented yet—restart QEMU to switch users. The
picker shows up to three users without scrolling and hides New User at three.

Click **SETTINGS** on the bottom taskbar to adjust bar height and outer margin. **SAVE**
persists and applies the layout to live apps; **CANCEL** discards edits. Apps keep their
document state while rebuilding their views, and saved layouts survive reboot. If live
resize fails, SAVED; RESTART separates the persisted save from placement. A refused launch
shows **CANNOT OPEN**; a crashed app shows **APP STOPPED**, leaving the launcher ready. A
user matrix that fails while loading its config returns to the user picker. Normal close
shows no crash message.

For a hung app, **END APP** appears above Settings while an app is running, warns
**UNSAVED WORK MAY BE LOST**, and defaults to **CANCEL**. Confirming ends that exact app
and its descendants while keeping saved data. With launcher focus, **F3** opens the
dialog, arrows pick, and Enter confirms. A restarted launcher can manage an existing app.
This is ordinary delegated launcher authority, not recovery from a failed matrix or input
service.

If `Login` or `Users` is missing, picker code is rejected, or the picker crashes, the
startup owner shows **SIGN-IN UNAVAILABLE / TRY AGAIN** using a boot-bundled
[recovery screen](../../source/distribution/desktop/recovery/process/main.omg) that needs no stored binary. Click the button
or press Enter to retry. Display and input start before storage, showing **STARTING...**
while the volume opens; failed, malformed, or timed-out storage startup becomes retryable
after cleanup without repairing or overwriting disk data. Earlier display, input, and
root startup gets one full retry after cleanup; persistent root or input failure shows
**COULD NOT START / PLEASE RESTART** on display alone, and persistent display failure
logs to the launch terminal without opening storage.

If the bottom taskbar crashes, its matrix retries once locally while keeping the running
app, its draft, and current layout. A second crash or load failure shows
**LAUNCHER UNAVAILABLE / TRY AGAIN** in the bar; clicking Try Again (or pressing Enter)
requests one more attempt without replenishing automatic retries. A broken recovery
screen does not restart itself, and apps can still save and close themselves.

Default settings live in [matrix.conf](matrix.conf); installation preserves existing
configs. Legacy vertical layouts decode as an 80-pixel bottom bar with compact spacing,
leaving authority fields unchanged. Inner users and templates keep their saved code
snapshots. **Cathedral: Build & Run in QEMU** passes `--fresh`, moving the old disk aside
and seeding a new desktop; **Cathedral: Resume Saved Lab in QEMU** keeps the disk across
launches. Recursive migration of old lab snapshots is not required.

The input service negotiates QEMU's absolute virtual mouse so the guest pointer tracks
the host cursor, falling back to relative PS/2 if unavailable.
[Stock-program upgrades](migrations/README.md) refresh recognized user launchers and apps
while preserving saved data and customized binaries.

State lives in `build/boot-harness-rs/cathedral-storage.raw`. Fresh launches archive and
reseed it; Resume Saved Lab reuses it, creating it if missing and updating only changed
programs, leaving earlier lab disks untouched. Each program's data nests under its own
object, and a new user is a cheap subtree copy of the template until notes diverge.

[Split](../../source/distribution/applications/split/README.md) also includes a
[capture viewer](../../source/distribution/applications/capture-demo/native/main.omg): follow Split's
[capture entrance](../../source/distribution/applications/split/process/capture.omg) through the
[platform protocol](../platform/contracts/capture.rs) to the viewer's
[client loop](../../source/distribution/applications/capture-demo/process/preview.omg). This is a fixed masked-crop demo;
ordinary apps get no capture rights.

## Executable route

Start at [desktop/main.rs](desktop/main.rs), then
[session entrance](desktop/session/session.rs) and
[shell policy](desktop/session/shell/shell.rs). Admission launches providers and a funded
root matrix. The desktop runs the chooser in root slot 0 over `Users`, resolves `Login`
and `Users` by path, and opens slot 1 with a standing launch policy for whatever user the
chooser selects. Once the user matrix starts, the desktop stops the picker and sends
`CONFIGURE`. The
[user matrix](../distribution/matrix/service/children/configuration/configuration.rs)
reads its `Matrix` object, resolves its launcher, and sets child budgets and layout. The
outer owner supervises storage and restores the user's binding after provider restarts;
the user matrix restores its own children. Every stock level runs the same matrix binary
over shared platform libraries; the
[three-peer matrix proof](lab/matrix-composition/README.md) uses a separate binary.

The process tree differs from the package tree:

```mermaid
flowchart TD
    owner[Startup owner] --> services[Display / input / storage processes]
    owner --> root[Root matrix process]
    root --> picker[User picker: transient process]
    root --> recovery[Recovery screen when picker is unavailable]
    root --> user[User matrix process]
    user --> launcher[App launcher process]
    user --> background[Replaceable background process]
    user --> app[Up to three Notes / Colors / Split instances]
```

The root matrix launches the user beside the picker, and the startup owner stops and
collects the picker before asking the user to load its launcher so the picker never stays
visible or interactive during startup. The app launcher is a new chooser process, not a
mode switch, and Colors runs in its own confined process.

The [login design](../../wiki/design/part_1_authority/07_sessions_and_login.md) specifies
a transient credential broker that verifies credentials, hands the unlocked realm and
seat over via root, and exits without holding realm keys or hosting the session (see
[matrix authority boundary](../../wiki/spec/execution/components_and_matrices.md)). This
Rust picker only tests selection, sibling launch, and lifecycle—it has no Warden,
authentication, or encrypted realms, and holds broader unencrypted storage access than
the future broker.

[profile.json](profile.json) defines the composition shared by F5, CLI boots, and
[the desktop test](../../tools/boot-harness-rs/desktop_test.py). The harness builds boot
programs for [kernel startup](../kernel/boot/uefi/startup.rs), trims `programs` to
loadable bytes, appends optional `display_title` footers, and installs them into the
notes root in profile order (with `folder` entries as empty containers). The kernel sees
only code and grants; the distribution sets budgets and layout, and choosers launch realm
objects by ID. The UI hides the template and launcher and shows user avatars at boot and
NOTES / COLORS tiles inside a user; see [chooser](applications/chooser/README.md) for the
display-title format.

| Role | Composition entry | Entrance / receiving implementation |
| --- | --- | --- |
| Desktop owner | Initial | [main](desktop/main.rs), [admission](desktop/session/admission/admission.rs), [shell](desktop/session/shell/shell.rs) |
| Display | Launch 0 | [display main](../platform/services/display/main.rs), [retained compositor](../platform/services/display/compositor/compositor.rs) |
| Input | Launch 1 | [input main](../platform/services/input/main.rs), [matrix source](../platform/services/input/matrix.rs) |
| Root matrix | Launch 2 | [matrix main](../distribution/matrix/main.rs), [service loop](../distribution/matrix/service/service.rs) |
| Object storage | Launch 3 | [storage main](../platform/services/storage/main.rs), [object contract](../platform/contracts/storage.rs) |
| Sign-in recovery | Catalogue executable 0 | [recovery main](../../source/distribution/desktop/recovery/process/main.omg), controlled by [login phases](desktop/session/shell/login.rs) |
| Chooser | Program 1 | [chooser](applications/chooser/session/session.rs), shown the folder of users |
| Users | Program 2, a folder | Holds the template and every user copied from it |
| Template user | Program 3, inside Users | Same matrix service; a user matrix hosts its chrome and one app |
| Chrome | Program 4, inside the template | The chooser again, over the user's realm |
| Notes | Program 5, inside the template | [notes main](../../source/distribution/applications/notes/native/main.omg), [editor session](../../source/distribution/applications/notes/app/session/session.omg) |
| Colors | Program 6, inside the template | [Colors main](applications/colors/main.rs), [session](applications/colors/session/session.rs) |

A chooser lists executable entries in its realm and sends `LAUNCH`. The host reads the
object through the chooser's binding (confining launches to what it can see), starts it
as a sibling in the open slot with the entry's subtree, and returns the slot ID. `CLOSE`
asks the host to stop that sibling after a clean `LOSS` check. Choosers hold no other
launch rights and write to storage only when copying the template on NEW. Apps see only
local geometry and input, never global layout, siblings, or ancestor services. See
[matrix contract](../platform/contracts/matrix.rs) and
[child launches](../distribution/matrix/service/children/children.rs).

## Engineering proofs

```powershell
python tools/boot-harness-rs/desktop_test.py
```

This builds F5, copies a user, drives apps with physical mouse and keyboard input, checks
note glyphs and status, tests dirty-close protection, duplication, note switching,
optional/required storage checks, repeated app replacement, picker removal, cold reboot,
and host-model verification of retained records on a disposable disk.

Recursive whole-user LOSS and teardown/relaunch stay tested in `--matrix-test`, not as a
desktop logout UI. Other profiles are focused mechanism and fault tests; see
[the desktop guide](desktop/README.md). `--smoke` runs `user_programs` kernel tests. The
[implementation map](../STATUS.md) lists remaining limits (this is a bounded three-app
desktop, not a package manager, full window manager, or production filesystem).

[Split](../../source/distribution/applications/split/README.md) is also on the bottom taskbar as an alternative
matrix with two Notes realms, its own layout and close rules, and AUTO/STOP for a private
input participant with a yellow cursor typing in the right note while physical input
edits the left. Stock desktop still owns user login, launcher, and outer layout.

App tiles launch instances; rows beneath them switch running instances, and each row's X
requests a loss-checked close while drafts survive switching and each app's X offers
save/discard. Background and taskbar are replaceable programs; see
[stock matrix roles](matrix/CHARTER.md#desktop-roles-and-instances). Neither app limits
nor desktop roles are fixed by the platform.

## Nested startup and scene switching

The Nested tile is the [stock matrix](matrix/main.rs) launched as an app with its own
subtree. A hosted matrix inspects its realm to pick behavior: `Matrix` starts a workspace
with its configured launcher; `Login` plus `Users` starts a desktop with that user
picker; neither leaves it waiting for owner commands. `desktop-host` only declares the
funding a desktop needs in an app slot. Its
[startup coordinator](matrix/service/children/startup/startup.rs) runs the picker over
`Users`, retires it on selection, and runs `CONFIGURE` on the chosen user. The installer
prebuilds nested realms five levels deep (so first launch copies nothing; four levels
offer NESTED and the fifth has none). Creating a user at any level is one subtree copy
(52 objects at the outer level, 42 at the first nested level, fewer below). Shared scope
logic caches bounded containment proofs so repeated storage calls skip redundant ancestry
checks without ever giving a child a direct provider link.

[Admission](matrix/service/children/admission.rs) checks declared resource needs against
owner limits before spawn. Surface ranges allocate without shifting live siblings, and
storage forwarding stamps every hop. Nested seeding is distribution policy, not a
platform filesystem feature.

[Workspace selection](matrix/service/children/workspace.rs) batches visibility changes
through [scene publication](matrix/service/parent/scene.rs) so upstream matrices commit
the old and new apps together (aborting cleanly on rejection). This gives atomic scenes,
not display-vblank sync.
