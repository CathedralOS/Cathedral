# Folio

Folio is an independent Cathedral app for small private text files. Install
its CXE in a Windows Matrix or stage the same image as a QEMU preview.
A normal launch starts in a blank file the first time. Once files exist it opens the
directory. A file's first line is its title.

[Files](../../../../tools/native-desktop/UTILITIES.md) is the desktop owner's
reader for published Notes and the launch catalogue. Folio has its own
[process](process/main.omg), draft and directory. It receives only the
[Interaction and optional Storage imports](native/process.json) offered to
its instance. It has no host path picker, authority to enumerate another
app's private store or access to the owner's Files window.

On Windows the [Files panel](../../../../tools/native-desktop/UTILITIES.md#open-a-copy)
can start a closed Folio with a copy of one saved note. The received text
starts in a new draft. Save creates a file in Folio's own collection.
The original stays in Notes. Leave one of the eight file slots free.

## Try it

1. Type `garden`, press Enter and add a second line. Click **Save** or press
   **F1**. The indicator changes from **New** or **Draft** to **Saved**.
2. Click **New** or press **F3**, type `shopping` and save. Click **Files**
   or press **F4**. Click a row or use **Up**, **Down** and **Enter** to
   reopen a file. The row shows its text length in bytes.
3. Click in the text to move the caret. Drag across part of one or more
   lines, or click **Select all**. Release inside the editor. Type to replace
   the highlighted bytes or press Backspace to delete them. Left and Right
   collapse the selection to its start or end.
4. Click **Undo** and **Redo** to move through the last eight edits to the
   current file. Each replacement takes one step. Saving preserves history.
   Undo after a save changes the draft. Save again to publish that change.
   Opening a file, starting a new one or reloading clears the history.
5. Save, then close and reopen the installed app in the same Matrix to
   check the new revision.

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
available on Linux x86-64, run

```sh
omega build --target linux_x86_64 --build-dir build/tools/harness tools/boot-harness-rs/harness/build.omg
build/tools/harness/omega-program --build-cxe "$PWD" "$(command -v omega)" linux_x86_64 distribution/applications/folio/native
```

On Windows use the [Windows instructions](../../../../tools/omega-user/README.md#build-a-cathedral-executable)
with `distribution/applications/folio/native` as the source directory.
The linker takes the title and mint folder icon from
[presentation.json](native/presentation.json). See the
[manifest rules](../../../../tools/omega-user/README.md#app-title-and-icon)
to try different artwork.

Press **Insert** in [CINE](../../../../tools/native-desktop/README.md#install-a-cathedral-app)
and select `build/omega-cxe/distribution/applications/folio/native/program.cxe`.
Click the new **Folio** tile. For a
[QEMU app preview](../../../../tools/boot-harness-rs/README.md#try-an-independently-built-app),
keep any existing preview elsewhere and copy the same file to `build/preview.cxe`.

## Implementation and model check

- [Service adapter](process/service.omg) statically links the stock
  owner-aware command transport and scoped endpoint handshake from Notes.
  The [storage reader](process/disk.omg) validates every record before
  replacing the directory. A save names the selected object and revision,
  or uses the bound realm to publish a new object.
- [File model](app/files.omg) shares the NTS1 codec and editor operations
  with Notes. [Input](app/input.omg) handles pointer capture, viewport
  coordinates and edit guards. [Editing](app/editing.omg) uses Omega UI's
  [selection history](../../libraries/omega-ui/src/text_history.omg) for
  the draft. The undo ring contains no object numbers or saved revisions.
  [Presentation](process/view.omg) repaints changed strips of the centered
  240 × 144 view using the distribution [typeface](../../libraries/typography/).
- [Model check](check/main.omg) covers creation, updates, malformed records,
  stale acknowledgements, cross-line selections, replacement at capacity,
  undo across saves, history reset, and raster bounds.
- [CINE process check](../../../../tools/hosted-folio/README.md) exercises
  the built executable, including loss surveys with and without Storage.

```sh
omega build --target linux_x86_64 --build-dir build/folio-check source/distribution/applications/folio/check/build.omg
build/folio-check/omega-program
```
