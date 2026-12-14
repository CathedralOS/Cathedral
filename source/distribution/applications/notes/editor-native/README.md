# Jot

Jot is an optional second editor for Files. Try editing the same document
first in [Folio](../../folio/README.md), then in Jot. Jot shows a
three-line writing area, a live word count and the caret's visual line
and column. Opening it from its app icon starts a temporary scratchpad.
Closing the scratchpad discards its contents.

## Install on Windows

Build this target from the Cathedral root with Omega and LLVM installed.
See the [CXE build guide](../../../../../tools/omega-user/README.md#build-a-cathedral-executable)
for tool locations.

```powershell
omega build --target windows_x86_64 --build-dir build/tools/harness tools/boot-harness-rs/harness/build.omg
.\build\tools\harness\omega-program.exe --build-cxe "$PWD" (Get-Command omega.exe).Source windows_x86_64 distribution/applications/notes/editor-native
```

1. Enter a Matrix with Files, Folio and one free installation slot.
   Press **Insert** and choose
   `build/omega-cxe/distribution/applications/notes/editor-native/program.cxe`.
2. Close both editors. Press **Ctrl+E**, choose **Documents** and open a
   text document. To create one, use **F2**, type a name, press **Enter**
   and approve the creation.
3. In the owner's dialog, choose the slot showing **Jot**. Check the
   recipient before granting access. Cancel to keep the document private.
4. Type in the editor. Click **Save**, press **Ctrl+S** or press **F1**.
   Approve the replacement, close Jot, then reopen the document in Folio
   to verify the saved text.

Click in the text to move the caret. Arrow keys navigate and **Ctrl+Left**
or **Ctrl+Right** skips words. **Ctrl+Z** and **Ctrl+Y** undo and redo.
The editor accepts up to 240 bytes of Notes text. **Revert** or **F2**
twice restores the last confirmed text and clears the undo history.

## Access and lifetime

The [manifest](process.json) requires only Interaction. The app does not
request a private volume, directory or host file handle. An edit launch
must supply both a valid Notes record and an active revision grant.
Each replacement needs an owner decision. A refusal leaves a draft that
can be resubmitted. A conflict or revoked grant prevents further saves.
While waiting for a decision, new edits remain distinct from the bytes
already submitted.

[The app](main.omg) uses the stock Notes text layout and loss reporting,
[its own controls](controls.omg) and the same checked
[document client](../../folio/process/incoming.omg) as Folio.
An **Open copy** launch is a scratchpad containing the received text
and has no write-back grant. There are no changes to the stock Notes
image or its private storage workflow.

See the [CINE process test](../../../../../tools/hosted-folio/README.md#jot)
to exercise the standalone CXE without a Windows desktop.
