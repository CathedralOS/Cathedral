# Notes

[Distribution guide](../index.md) · [Specification](../../../spec/README.md)

## Notes in Omega

[Source](../../../../source/distribution/applications/notes/)

Normal F5, Split and nested desktops install this Notes component. The existing
editor remains deliberately small: 240 ASCII characters, eight documents per
realm, F1 save/reconcile, F2 reload, F3 duplicate, F4 next, F6 cursor preference
and an app-owned X with Save/Discard/Cancel. Optional storage can be withheld;
temporary notes retain drafts and close protection.

For the [desktop clipboard](../documents.md#desktop-clipboard), press **F8**
then **C** to copy the entire draft. Use **F8** then **V** to insert at the
caret. This first version accepts 1–40 lowercase ASCII letters, digits or
spaces. A multiline or oversize copy keeps the previous clipboard. A paste
that would overflow the draft or contains unsupported characters leaves
the draft unchanged. Review the result and use **F1** to save. See the
[editor commands](../../../../source/distribution/applications/notes/app/session/clipboard_edit.omg)
and [Interaction adapter](../../../../source/distribution/applications/notes/process/services/clipboard_wire.omg).

Press **F8** then **Z** to undo or **F8** then **Y** to redo. Each typed
character, backspace or complete paste takes one of 16 steps. An edit
after undo replaces the redo branch. Moving the caret or rejecting a
paste leaves it intact. The [history](../../../../source/distribution/applications/notes/app/document/history.omg)
belongs to the current draft. Undo restores the caret and text. F1 still
compares against the latest confirmed save. A successful reload or tab
change clears history. Closing Notes also discards it.

Press **F8** then **Q** to close. A clean draft closes immediately.
For unsaved changes or an unresolved error, the dialog starts on Cancel.
Use **Up** and **Down** to move the white underline and edge marker, then
press **Enter** to confirm. Temporary drafts skip Save. If the keyboard
loses focus or another input group presses Enter, the dialog defaults
to Cancel. A pointer click still selects its own row.

Run the draft and caret tests with `omega build --compare-tests --build-dir build/checks/history source/distribution/applications/notes/app/build.omg`.
The [Signal clipboard run](../../../tools/boot/harness.md#copy-from-signal-to-notes)
verifies the shortcuts and saved text across two boots.

Click a line to place the caret. The top row exposes the existing F1 Save,
F3 Copy and F4 Next commands. Save before copying or switching documents.
The cyan underline marks the current saved document. If storage was
withheld, this row explains that the draft is temporary. Save on an
uncertain write first checks the stored revision and keeps the draft.

Start at [app/main.omg](../../../../source/distribution/applications/notes/app/main.omg): advance completed work, retaining storage
uncertainty and optional service refusal. Then follow:

- [session/session.omg](../../../../source/distribution/applications/notes/app/session/session.omg): acquire scoped services,
  receive input, dispatch editor work, render and answer owner control.
  Initial storage binding waits for valid placement, allowing the owner to finish
  assigning the realm; the first placed input is retained across that load.
  [input.omg](../../../../source/distribution/applications/notes/app/session/input.omg) handles pointer edges.
  [confirmation.omg](../../../../source/distribution/applications/notes/app/session/confirmation.omg)
  shares the close dialog between pointer and keyboard input.
  [keys.omg](../../../../source/distribution/applications/notes/app/session/keys.omg) dispatches editor commands;
  [cursors.omg](../../../../source/distribution/applications/notes/app/session/cursors.omg) scopes preferences to the keyboard group.
- [document/document.omg](../../../../source/distribution/applications/notes/app/document/document.omg): insertion, deletion,
  caret and draft comparison. Up/Down use the same 30-column wrapping and
  line breaks as the renderer. A short row stops the caret at its end, and
  the next vertical move can return to the preferred column.
  [encoding.omg](../../../../source/distribution/applications/notes/app/document/encoding.omg) owns
  the `NTS1` schema and validates incoming bytes before replacing a document.
- [storage/storage.omg](../../../../source/distribution/applications/notes/app/storage/storage.omg): realm enumeration, revision-
  pinned bulk reads, publication, duplication and explicit reconciliation.
  A failed write may have committed; the next F1 reads confirmed state while
  retaining the draft, and another F1 deliberately publishes any difference.
  [Selection](../../../../source/distribution/applications/notes/app/storage/selection.omg)
  stages tab changes until the revision and contents check out. F1 follows
  the confirmed object ID across a reordered listing. A missing object or a
  changed realm leaves the draft and previous selection intact. After a lost
  first-create reply, the single-writer realm can contain at most one candidate.
- [rendering/rendering.omg](../../../../source/distribution/applications/notes/app/rendering/rendering.omg): retained surfaces,
  frame demand and publication. [pixels.omg](../../../../source/distribution/applications/notes/app/rendering/pixels.omg) draws
  three rows around the caret using the distribution's
  [8 × 16 typeface](../../../../source/distribution/libraries/typography/face.omg). The 240 × 48
  editor and 180 × 64 close dialog each fit the same text object. Text is
  staged in two bounded chunks. The [image writer](../../../../source/distribution/applications/notes/process/presentation/images.omg)
  can fill an aligned eight-pixel row of an empty cell at once. Text, the
  caret, partial rows and dialog choices use the ordinary pixel reader.
  Unchanged decorations stay at the compositor. Check the [interpreted
  replay](../../../tools/hosted/x64.md#local-input-in-process-checks) and
  [startup sample counts](../../../tools/hosted/diagnostics.md#profile-startup)
  when changing the drawing code.
- [state.omg](../../../../source/distribution/applications/notes/app/state.omg): app-owned state and typed continuation points.
  [operations.omg](../../../../source/distribution/applications/notes/app/operations.omg) describes requested work, completed replies,
  input, images and document bytes without native packet offsets.

The installed executable starts at [native/main.omg](../../../../source/distribution/applications/notes/native/main.omg), which
selects the [process entrance](../../../../source/distribution/applications/notes/process/main.omg). That entrance establishes
installed authority, runs the editor, and releases local custody. Descend into:

- [application/application.omg](../../../../source/distribution/applications/notes/process/application/application.omg): one editor
  state and reusable command/result workspace. [operations.omg](../../../../source/distribution/applications/notes/process/application/operations.omg)
  dispatches real editor requests to their owners. Borrowing this workspace avoids
  retaining large sum-type return buffers at every process dispatch step in the
  current compiler; the process still uses the kernel's unchanged 32 KiB stack.
- [services/services.omg](../../../../source/distribution/applications/notes/process/services/services.omg): obtain the supplied
  interaction and optional storage endpoints. [exchange.omg](../../../../source/distribution/applications/notes/process/services/exchange.omg)
  publishes once and multiplexes owner control with the selected service wait;
  [control.omg](../../../../source/distribution/applications/notes/process/services/control.omg) answers HEALTH/LOSS from editor state.
  [waiting.omg](../../../../source/distribution/applications/notes/process/services/waiting.omg) parks until actual input or owner
  work, retaining MORE across bounded input batches.
- [storage/requests.omg](../../../../source/distribution/applications/notes/process/storage/requests.omg): bind the scoped store and
  encode requests. [records.omg](../../../../source/distribution/applications/notes/process/storage/records.omg) reads immutable
  document attachments, checks transport extents, and releases reader custody.
  Schema/revision validation stays in the editor's storage and document modules.
- [presentation/presentation.omg](../../../../source/distribution/applications/notes/process/presentation/presentation.omg): encode
  geometry and presentation requests. [images.omg](../../../../source/distribution/applications/notes/process/presentation/images.omg)
  constructs the 46,080-byte text image in private pages with at most 8 KiB of
  pixel scratch per chunk, then seals and unmaps it. No pixel array spans an IPC
  wait. Accepted compositor readers have independent lifetimes.

The installed process uses the native x86-64 adapter, the common Omega
runtime and a launch-established Matrix connector.

Disposable fault, admission, producer, control-delay,
receiver, management, and render-gate probes live under `probes/` as thin
pure-Omega wrappers over [process/main.omg](../../../../source/distribution/applications/notes/process/main.omg); harness fixture
setup selects them explicitly via `probe_programs.notes`.

Run the [hosted Notes check](../../../tools/hosted/notes.md)
for a lost create reply and a stale readback. Run
[`omega-apps-test`](../labs/apps.md#notes-readback)
for a failed acknowledgement after updating a sealed record, including
the 240-byte draft limit. It checks owner replies, display changes,
idle waits, wakes and collection. The desktop harness checks exact pixels, independent
drafts, successful saves, duplication, close protection and cold reopen. See
[the current handoff](../../../../TASKS_RUST.md) for qualification scope and
remaining work.

## Jot

[Source](../../../../source/distribution/applications/notes/editor-native/)

Jot is an optional second editor for Files. Try editing the same document
first in [Folio](folio.md#folio), then in Jot. Jot shows a
three-line writing area, a live word count and the caret's visual line
and column. Opening it from its app icon starts a temporary scratchpad.
Closing the scratchpad discards its contents.

### Install on Windows

Build this target from the Cathedral root with Omega and LLVM installed.
See the [CXE build guide](../../../tools/packaging/programs.md#build-a-cathedral-executable)
for tool locations.

```powershell
omega build --target windows_x86_64 --build-dir build/host/harness tools/boot/harness/build.omg
.\build\host\harness\omega-program.exe --build-cxe "$PWD" (Get-Command omega.exe).Source windows_x86_64 distribution/applications/notes/editor-native
```

1. Enter a Matrix with Files, Folio and one free installation slot.
   Press **Insert** and choose
   `build/omega-cxe/distribution/applications/notes/editor-native/program.cxe`.
2. Close both editors. Press **Ctrl+E**, choose **Documents** and open a
   text document. To create one, use **F2**, type a name, press **Enter**
   and approve the creation.
3. In **Open with**, choose the row showing **Jot**. Check the
   recipient before granting access. Cancel to keep the document private.
4. Type in the editor. Click **Save**, press **Ctrl+S** or press **F1**.
   Approve the replacement, close Jot, then reopen the document in Folio
   to verify the saved text.

Click in the text to move the caret. Arrow keys navigate and **Ctrl+Left**
or **Ctrl+Right** skips words. **Ctrl+Z** and **Ctrl+Y** undo and redo.
The editor accepts up to 240 bytes of Notes text. **Revert** or **F2**
twice restores the last confirmed text and clears the undo history.

### Access and lifetime

The [manifest](../../../../source/distribution/applications/notes/editor-native/process.json) requires only Interaction. The app does not
request a private volume, directory or host file handle. An edit launch
must supply both a valid Notes record and an active revision grant.
Each replacement needs an owner decision. A refusal leaves a draft that
can be resubmitted. A conflict or revoked grant prevents further saves.
While waiting for a decision, new edits remain distinct from the bytes
already submitted.

[The app](../../../../source/distribution/applications/notes/editor-native/main.omg) uses the stock Notes text layout and loss reporting,
[its own controls](../../../../source/distribution/applications/notes/editor-native/controls.omg) and the same checked
[document client](../../../../source/distribution/applications/folio/process/incoming.omg) as Folio.
An **Open copy** launch is a scratchpad containing the received text
and has no write-back grant. There are no changes to the stock Notes
image or its private storage workflow.

See the [CINE process test](../../../tools/hosted/folio.md#jot)
to exercise the standalone CXE without a Windows desktop.
