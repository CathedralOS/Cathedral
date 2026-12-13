# Running the distribution's Notes and Colors in CINE

The Windows launcher can stage the distribution's two Cathedral executables
and pass their digests to the desktop. Use the usual Notes and Colors buttons
or F10 and F9. Each running app has a private interpreter in its own Matrix.
At the current level every active app gets bounded execution slices until
it parks. A save can finish after you switch to a utility. Selecting the
same app in a child Matrix starts an independent instance.

## Build and identity

[The harness](../boot-harness-rs/harness/bundle.omg) handles
`--stock-apps <repo> <compiler> <host-target> [omega-lib-root] [llvm-bin-dir]`.
Its [packaging step](../boot-harness-rs/harness/stock.omg) stages
`build/apps/Notes.cxe` and `build/apps/Colors.cxe` and prints one
`--stock=<Notes digest><Colors digest>` argument. Each digest is the
64 lowercase hexadecimal digits of BLAKE3 over the entire staged file,
including metadata. The trusted launcher supplies that argument to the
desktop from the repository root after any saved-session and size options.

[The desktop](stock.omg) reads each file once. Both snapshots must match
their pins, parse as Cathedral executables and declare the expected service
contracts before either can launch. If verification of an explicit pair
fails, the desktop aborts startup. Without that argument the desktop uses
its linked implementations, including when the launcher lacks the LLVM
tools to stage the pair. Leftover files in `build/apps` have no effect.

The launcher and host command line are trusted. The digests bind the
launcher’s chosen bytes to this run. They provide no publisher authentication.
A separately opened or installed CXE stays on the [independent package
path](packages.omg) even with identical bytes, icon, title and filename.
It cannot claim a stock store or occupy one of the two stock roles.

## Scope and persistence

The [guest adapter](guest.omg) resolves each image's imports against the
local Matrix offer. Both require Interaction. Colors requires Storage.
Notes accepts an Interaction-only offer and then runs with a temporary draft.
Granting Storage exposes a private [volume](../hosted-x64/core/volume.omg).
The guest gets Cathedral service operations and receives no host path or
Windows file handle.

The desktop seeds the volume from the profile and Matrix's existing
committed records. Notes keeps up to eight NTS1 documents and Colors keeps
one MC01 preference. Writes go through the same read-only check as other
interpreted apps. After each slice the desktop checks revisions and decodes
all changed records before publishing any of them to the normal workspace
backing. A saved profile can alternate between staged and linked runs
without converting its on-disk format. Drafts and interpreter memory stay
out of saved profiles.

The host conservatively tracks possible edits until the guest can answer
the owner's loss survey. A confirmed save can clear this warning. A denied
save, an edit queued after a save, or multiple queued write commands can
leave it set. Resolve the draft inside the app before closing the workspace.

## Verification

[Stock checks](stock_checks.omg) exercise maximum-length documents,
revision checks, malformed records and isolation in memory. For the
additional interpreter test, run the Linux desktop check binary from the
repository root with the complete `--stock=…` argument from the same
harness build. It launches both staged apps, delivers real key events,
switches storage offers and verifies relaunch from the committed records.
The checks use private test data and leave saved profiles alone.
