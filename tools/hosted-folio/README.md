# Folio process check

Build [Folio](../../source/distribution/applications/folio/README.md) with
`--build-cxe` first. This check reads the direct linker output,
`build/omega-cxe/distribution/applications/folio/native/program.cxe`.
It leaves the desktop's preview file and saved installation untouched.

From the Cathedral root on Linux x86-64 with Omega and LLVM installed, run

```sh
omega build --target linux_x86_64 --build-dir build/tools/harness tools/boot-harness-rs/harness/build.omg
build/tools/harness/omega-program --build-cxe "$PWD" "$(command -v omega)" linux_x86_64 distribution/applications/folio/native
omega build --target linux_x86_64 --build-dir build/hosted-folio tools/hosted-folio/build.omg
build/hosted-folio/omega-program
```

For Windows, use the [Windows harness command](../omega-user/README.md#build-a-cathedral-executable)
with `distribution/applications/folio/native` as the source package. Then run

```powershell
omega build --target windows_x86_64 --build-dir build/hosted-folio tools/hosted-folio/build.omg
.\build\hosted-folio\omega-program.exe
```

The [check](main.omg) compares both 32-byte display records with Folio's
expected icon and title, including padding. It then runs the CXE in the
[CINE interpreter](../hosted-x64/README.md).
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
Window dispatch and guest kernel execution need separate tests.
