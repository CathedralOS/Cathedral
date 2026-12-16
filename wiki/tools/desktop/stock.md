# Running the distribution's apps in CINE

[Tools](../index.md) · [Source](../../../tools/desktop/)

The CINE launcher on Windows and Linux can stage the distribution's desktop and app
executables and pass their digests to the desktop. Use the usual Notes and
Colors buttons or F10 and F9. Each running app has a private interpreter in
its own Matrix.
At the current level every active app gets bounded execution slices until
it parks. A save can finish after you switch to a utility. Selecting the
same app in a child Matrix starts an independent instance.

## Build and identity

[The harness](../../../tools/boot/harness/image/bundle.omg) handles
`--stock-apps <repo> <compiler> <host-target> [omega-lib-root] [llvm-bin-dir]`.
Its [packaging step](../../../tools/boot/harness/image/stock.omg) stages six
executables in `build/apps` and prints three separate arguments.

| Option | First file | Second file |
| --- | --- | --- |
| `--stock=<Notes digest><Colors digest>` | `Notes.cxe` | `Colors.cxe` |
| `--shell=<Background digest><Chooser digest>` | `Background.cxe` | `Chooser.cxe` |
| `--files=<Files digest><Folio digest>` | `Files.cxe` | `Folio.cxe` |

Each digest is the 64 lowercase hexadecimal digits of BLAKE3 over the entire
staged file, including metadata. The trusted launcher supplies the arguments
from the repository root after any saved-session and size options.

[The desktop](../../../tools/desktop/stock.omg) reads each file once. All supplied snapshots must match
their pins, parse as Cathedral executables and declare the expected service
contracts before any can launch. Invalid pins, duplicate options and
reusing a digest for two roles abort startup. Omitting an option selects
the linked implementations for that pair, including when the launcher
lacks the LLVM tools to stage the apps. Leftover files have no effect.

The launcher and host command line are trusted. The digests bind the
launcher's chosen bytes to this run. They provide no publisher authentication.
Chooser and Colors have identical import declarations. Only the launcher's
role assignment distinguishes their digests.
A separately opened or installed CXE stays on the [independent package
path](../../../tools/desktop/programs/packages.omg) even with identical bytes, icon, title and filename.
It cannot claim a stock store or occupy a stock role.

## Files and Folio

The owner launches [Files](../../architecture/distribution/apps/files.md#files)
on demand. Only the role launch gets a catalogue. [New user creation](../../../tools/desktop/workspace/workspace.omg)
seeds each of that user's three shelves with Folio as a removable install.
Older accounts keep their installs. A Files digest alone can also run the
browser without seeding an editor. To replace the browser see
[Choose a Files app](overview.md#choose-a-files-app).

## Shell

The [Chooser bridge](../../../tools/desktop/workspace/launcher/hosted_chooser.omg) runs the user picker and each
Matrix launcher as independent clients of the local directory and instance
catalogue. Chooser receives its owner's service replies. A separately
installed copy has no route to the launcher's directory.

The picker sees a user template and its own users. The bar sees its
program cards and a separate layout record. Only the latter may be
published. Launch and switch requests still go through the same
[instance catalogue](../../../tools/desktop/programs/services/tasks.omg) as the linked path.

A launcher with startup role 4 opts into a [dock report](../../../source/distribution/applications/chooser/app/dock_report.omg)
before waiting. It supplies local geometry, pin numbers and whether an
unsaved settings edit would be lost. An install or removal can request
one catalogue refresh in the reply. The owner retains control of file
selection, permissions, task admission and placement. The ordinary guest
boot roles work without this report.

Each Matrix runs its own [Background](../../../tools/desktop/workspace/appearance/wallpaper.omg). The desktop grants
Interaction only. Background probes Storage and confirms refusal before
painting. Launch and resize wait for a bounded number of interpreter slices
for a completed paint and a parked guest. Failure leaves the guest's frame
unapproved. The desktop never retries with the linked Background. Repainting
the same view reuses the approved frame without delivering input or waking
the guest. The compositor renders [Dusk](../../../tools/desktop/workspace/appearance/scenery.omg) for the stock solid
`#101827` background in local coordinates.

## Client coordinates

The owner resolves [title controls](../../../tools/desktop/windows/panes.omg) before routing input. The
[guest adapter](../../../tools/desktop/programs/guest.omg) applies the window's 1x or 2x setting to the
client grant. At 2x, pointer coordinates round down and client dimensions
round up. A final odd row or column stays inside the physical clip. Keyboard
events pass through unchanged. The stock draft guard uses the same pointer
mapping as the app, including toolbar hit tests.

A new grant takes effect when the guest parks. Old queued pointer events
are cancelled when the logical extent changes. Merely exposing a covered
window replays retained pixels without waking its guest. Scaling applies
to staged Notes and Colors and independent installs. The picker, launcher
and wallpaper always use the original grant.

## Scope and persistence

The [guest adapter](../../../tools/desktop/programs/guest.omg) resolves Notes and Colors imports against
the local Matrix offer. Both require Interaction. Colors requires Storage.
Notes accepts an Interaction-only offer and then runs with a temporary draft.
Granting Storage exposes a private [volume](../../../tools/hosted/x64/core/services/volume.omg).
The guest gets Cathedral service operations and receives no host path or
host file handle.

The desktop seeds the volume from the profile and Matrix's existing
committed records. Notes keeps up to eight NTS1 documents and Colors keeps
one MC01 preference. Writes go through the same read-only check as other
interpreted apps. After each slice the desktop checks revisions and decodes
all changed records before publishing any of them to the normal workspace
backing. A saved profile can alternate between staged and linked runs
without converting its on-disk format. Drafts and interpreter memory stay
out of saved profiles.

The Save button and F1 both request a save. A confirmed write can clear
the draft warning. An edit queued after a save or overlapping requests
can leave it set. Before closing, the [owner](../../../tools/desktop/programs/services/loss.omg) can ask a parked
stock app with storage about remaining changes. A dirty answer or an
unavailable reply keeps the warning. With storage withheld, the owner
keeps its conservative guard on edits.

## Verification

[Stock checks](../../../tools/desktop/checks/stock_checks.omg) exercise maximum-length documents,
revision checks, malformed records and isolation in memory. For the
additional interpreter tests, run the Linux desktop from the repository
root with `--check` followed by `--stock=…`, `--shell=…` and `--files=…`
from the same harness build. The app test delivers real key events,
switches storage offers and verifies relaunch from committed records.
The wallpaper test checks storage refusal, clipped drawing, replay without
execution and a fresh guest paint on resize.
The checks use private test data and leave saved profiles alone.
