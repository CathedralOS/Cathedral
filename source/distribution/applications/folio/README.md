# Folio

Folio is an independent Cathedral app for small private text files. Install
its CXE in a Windows Matrix or stage the same image as a QEMU preview.
It starts in a blank file the first time. Once files exist it opens the
directory. A file's first line is its title.

[Files](../../../../tools/native-desktop/UTILITIES.md) is the desktop owner's
reader for published Notes and the launch catalogue. Folio has its own
[process](process/main.omg), draft and directory. It receives only the
[Interaction and optional Storage imports](native/process.json) offered to
its instance. It has no host path picker, authority to enumerate another
app's private store or access to the owner's Files window.

## Try it

1. Type `garden`, press Enter and add a second line. Click **Save** or press
   **F1**. The indicator changes from **New** or **Draft** to **Saved**.
2. Click **New** or press **F3**, type `shopping` and save. Click **Files**
   or press **F4**. Click a row or use **Up**, **Down** and **Enter** to
   reopen a file. The row shows its text length in bytes.
3. Click in the text to move the caret. The arrow keys and Backspace work
   in the editor. Save, then close and reopen the installed app in the same
   Matrix to check the new revision.

Folio holds up to eight files of 240 text bytes each. It uses the stock
editor alphabet of lowercase letters, digits, spaces and line breaks.
Save or discard edits before switching files. **Reload** or **F2** reads the
directory again. With unsaved changes, repeat Reload to confirm discarding
the draft. A failed publication retains the draft and blocks further writes
until a readback, avoiding duplicate creates after lost replies.

**Session** means the Storage import was unavailable. Saves in this mode
show **In RAM** and live only in Folio's memory until the app exits.
**Private** means the app
uses a granted store. Its lifetime depends on the environment. A fresh CINE
installation, a scratch preview and a saved installation have different
lifetimes. In a saved workspace, removing the app removes its private files.

Folio answers the owner's loss survey for the whole directory. A changed
draft, a pending write or an unconfirmed publication reports work at risk.
A confirmed private save or successful directory readback resolves the
publication. Session-only files remain at risk even when a different file
is selected or the current draft is blank.

## Build and run

From the repository root, with the [Omega user prerequisites](../../../../tools/omega-user/README.md)
available on Linux x86-64, run the following commands. Use a fresh output
path for the decorated copy.

```sh
omega build --target linux_x86_64 --build-dir build/tools/harness tools/boot-harness-rs/harness/build.omg
build/tools/harness/omega-program --build-cxe "$PWD" "$(command -v omega)" linux_x86_64 distribution/applications/folio/native
omega build --target linux_x86_64 --build-dir build/tools/elf-trim tools/elf-trim/build.omg
build/tools/elf-trim/omega-program --cathedral --title Folio --icon-hex 44126b23d9146b239733ff2dd716dc2560483612404a3612 build/omega-cxe/distribution/applications/folio/native/program.cxe build/preview.cxe
```

On Windows x86-64 the same harness and packager support a Windows host target.
Use the [Windows instructions](../../../../tools/omega-user/README.md#build-a-cathedral-executable)
with `distribution/applications/folio/native` as the last argument and apply
the same title and artwork with [elf-trim](../../../../tools/elf-trim/README.md).
Press **Insert** in [CINE](../../../../tools/native-desktop/README.md#install-a-cathedral-app)
to install the decorated file. Alternatively use the
[QEMU app preview](../../../../tools/boot-harness-rs/README.md#try-an-independently-built-app)
with `build/preview.cxe`.

## Implementation and model check

- [Service adapter](process/service.omg) statically links the stock
  owner-aware command transport and scoped endpoint handshake from Notes.
  The [storage reader](process/disk.omg) validates every record before
  replacing the directory. A save names the selected object and revision,
  or uses the bound realm to publish a new object.
- [File model](app/files.omg) shares the NTS1 codec and editor operations
  with Notes. [Input](app/input.omg) handles page selection and edit guards.
  [Presentation](process/view.omg) repaints changed strips of the centered
  240 × 144 view using the distribution [typeface](../../libraries/typography/).
- [Model check](check/main.omg) covers creation, updates, malformed records,
  stale acknowledgements, pointer selection and raster bounds.
- [CINE process check](../../../../tools/hosted-folio/README.md) exercises
  the built executable, including loss surveys with and without Storage.

```sh
omega build --target linux_x86_64 --build-dir build/folio-check source/distribution/applications/folio/check/build.omg
build/folio-check/omega-program
```
