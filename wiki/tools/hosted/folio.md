# Folio, Files and Jot process checks

[Tools](../index.md) · [Source](../../../tools/hosted/apps/folio/)

Build [Folio](../../architecture/distribution/apps/folio.md#folio) with
`--build-cxe` first. This check reads the direct linker output,
`build/omega-cxe/distribution/applications/folio/native/program.cxe`.
It leaves the desktop's preview file and saved installation untouched.

From the Cathedral root on Linux x86-64 with Omega and LLVM installed, run

```sh
omega build --target linux_x86_64 --build-dir build/host/harness tools/boot/harness/build.omg
build/host/harness/cathedral_harness --build-cxe "$PWD" "$(command -v omega)" linux_x86_64 distribution/applications/folio/native
omega build --target linux_x86_64 --build-dir build/host/replay-folio tools/hosted/apps/folio/build.omg
build/host/replay-folio/cathedral_hosted_folio
```

For Windows, use the [Windows harness command](../packaging/programs.md#build-a-cathedral-executable)
with `distribution/applications/folio/native` as the source package. Then run

```powershell
omega build --target windows_x86_64 --build-dir build/host/replay-folio tools/hosted/apps/folio/build.omg
.\build\host\replay-folio\cathedral_hosted_folio.exe
```

The [check](../../../tools/hosted/apps/folio/main.omg) compares both 32-byte display records with Folio's
expected icon and title, including padding. It then runs the CXE in the
[CINE interpreter](x64.md).
It checks every pixel of the empty editor's first line, including the caret,
to catch stray glyphs in blank cells. It then types and saves two files,
launches a fresh process with the same private volume, opens a file by
pointer and checks both files' bytes and revisions.
It also refuses a write, restores write access and checks that pressing Save
again cannot replay the failed publication. Finally, it launches without a
Storage offer and checks that the app still interacts without publishing
to a volume.

The check sends the owner's LOSS request to the parked app between
operations. A draft must report changes until saved. An unconfirmed create
of an empty file must still report risk until the user reloads. With
Storage withheld, a file saved in memory must keep reporting risk after
switching to a new file or opening the directory. Each survey must leave
the live frame and write counts untouched. The launch test offers a maximum-length document, checks rejection of an
out-of-order read and a replay, then saves the copy beside two existing files.
The editing test drags across two lines, replaces the selection, uses Undo,
Redo and Select all, and checks the visible cells, loss state and write count.
The keyboard test selects with Shift+Left, saves with Ctrl+S and exercises
Ctrl+A, Ctrl+Z, Ctrl+Y and Ctrl+Shift+Z. A held Save must never publish.

The [scoped edit check](../../../tools/hosted/apps/folio/edit_checks.omg) offers one document and an
edit grant, with no Storage connection. It checks pending and refused
requests, retry, typing during review, successful and conflicting receipts,
and revocation. A receipt must cover only the submitted bytes. Reusing
the interpreter with the same launch argument and no new grant must fail.

## Files

Build the [Files app](../../../source/distribution/applications/files) and
use the same checker with `--files`. Only that app's CXE is read in this
mode. With the harness and checker built as above, run

```sh
build/host/harness/cathedral_harness --build-cxe "$PWD" "$(command -v omega)" linux_x86_64 distribution/applications/files/native
build/host/replay-folio/cathedral_hosted_folio --files
```

The [Files check](../../../tools/hosted/apps/folio/files_checks.omg) offers application and document
metadata. It drives filtering and navigation, checks the selected row
and revision, and refuses requests to make a folder, rename, copy, move
and delete. It then approves creating a document in a folder and signals
an updated listing. It also revokes the role and verifies that an
ordinary launch cannot recover it. The fixture records requests and
reports decisions without launching another app or modifying a store.

## Jot

The optional [Jot editor](../../architecture/distribution/apps/notes.md#jot)
uses the same scoped edit protocol as Folio. Build it and run this checker
with `--jot` to test the independent CXE.

```sh
build/host/harness/cathedral_harness --build-cxe "$PWD" "$(command -v omega)" linux_x86_64 distribution/applications/notes/editor-native
build/host/replay-folio/cathedral_hosted_folio --jot
```

The [Jot check](../../../tools/hosted/apps/folio/edit_checks.omg) drives an ordinary scratchpad with Storage
available, checks that it never binds the service, and clicks Undo and Redo.
An Open copy launch must receive exactly two unsaved bytes and no write
grant. The test also exercises Revert and Save on a shared document and
runs the same grant, refusal, receipt and revocation tests used for Folio.

All three checks use CINE. Window dispatch and guest kernel execution need
separate tests.
