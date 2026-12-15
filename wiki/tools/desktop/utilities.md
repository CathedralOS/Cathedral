# Workspace utilities

[Tools](../index.md) · [Source](../../../tools/desktop/)

These tools are windows in the active Matrix. They share the user's current workspace. Each Matrix keeps its own window selections and layout.

| Window | Try it |
| --- | --- |
| **Files** | With the [staged apps](stock.md), open **Documents** and create or select a file. Each folder and document belongs to the current Matrix. |
| **Published Notes** | Press **Ctrl+D**. Save a note with **F1** in Notes, then open **Documents** and click the first line to preview the saved revision. Scroll with **Up** and **Down**. **Backspace** returns to the list. **Open Notes** launches or focuses the editor, preserving its current draft and selection. |
| **Files → Applications** | Select a bundled or installed app and choose **Open**. **Left** and **Right** change tabs, **Up** and **Down** select a row, and **Enter** activates it. An unavailable package can still have a title and icon. |
| **Settings** | Select outer margin or bar height and use **−** or **+** to adjust it. The arrow keys also work. **Defaults** requests the stock values for both settings. A compact window may temporarily use smaller margins and bar height to leave space for apps. |
| **Tasks** | Click a running app to return to it, or select it with **Up** or **Down** and press **Enter**. Use the page arrows when the list is taller than its window. **Monitor** opens the counters. |
| **Monitor** | View guest steps and completed frames in this Matrix, including the staged bar and background, available storage rights and, with room, [reserved app memory](admission.md) and saved note count. Use **Tasks** or **Enter** to return to the list. |

Enlarge a window if the client area is smaller than 350 × 230. Below this size the controls are inactive.

## Edit a workspace document

1. With the [staged desktop](stock.md), enter a new profile. Press
   **Ctrl+E** or click the folder. Select **Documents** with **Left**. **F3** creates a folder. Type a name,
   press Enter and approve the request in the Windows dialog.
2. Select the folder and press **Enter**. Use **F2** to create a document
   there. Press **Enter** on the document and check the app number
   and title before sharing its current contents. A closed Folio is ready
   in new profiles. Install `build/apps/Folio.cxe` with **Insert** in an
   older profile. If both slots are available, click an app in **Open
   with** or use **Up**, **Down** and **Enter**. The number keys 1 and 2
   select by slot. Check the recipient in the separate approval dialog.
   **Esc**, clicking outside, switching away or resizing cancels the
   picker. No app receives contents before approval.
3. Type in Folio. **Ctrl+S** or **F1** proposes a replacement. Cancel
   preserves the draft. Approval applies only to that revision. Close
   Folio and reopen the document from Files to check the saved text.
   A concurrent change requires a fresh open.
4. Try **F4** for rename, **F5** for copy, **Shift+F6** for move or click **Delete**
   to request removal. **Backspace** goes up one folder after clearing
   search. [The app guide](../../architecture/distribution/apps/files.md#files)
   covers keyboard and pointer input.

For a second editor, install [Jot](../../architecture/distribution/apps/notes.md#jot).
Close Folio, open the document with Jot, save a change and reopen it
with Folio. Opening Jot directly starts a scratchpad.

The [owner](../../../tools/desktop/programs/broker.omg) sends the [selected browser](../../../tools/desktop/files/explorer.omg)
metadata only. The editor receives one document and a way to propose
changes. It receives no Storage endpoint in this mode. The browser can
also request a sibling launch. The owner's dialog rechecks the current
caller, listing and target. [Workspace storage](cabinet.md) is separate
from private app storage. The Windows host is a development environment.

## Open a copy

Install [Folio](../../architecture/distribution/apps/folio.md#folio)
if needed and leave it closed. Save a note, press **Ctrl+D**,
and open the published revision. Choose **Open copy** or press **Right**.
Select the receiving app by slot with the mouse or **Up** or **Down**.
Check the slot and title and choose **Allow once** or press **Enter**.
**Backspace** cancels. Folio opens a new draft. **F1** creates a separate
file in its private storage. Neither editing nor saving it changes Notes.

Only approve an app you trust with the displayed text. The receiver can
keep the copy. The owner checks the current revision, installation,
permissions and closed task again. The [launch offer](../../architecture/distribution/documents.md#files-and-shared-documents)
expires at the first ordinary view or poll. An app that ignores the offer
opens normally. Opening a copy is disabled for a read-only workspace,
withheld storage or an invalid document. This workflow is specific to the
Windows owner. A guest launch currently supplies no document.

## Scope and authority

The [published Notes reader](../../../tools/desktop/files/file_panel.omg) reads published records from this workspace's Notes collection. It validates the Notes format before displaying text. Unsaved drafts, installed apps' private storage and host directories are outside its scope. Without staged apps this reader also opens from **Ctrl+E**. With storage withheld, the reader hides both tabs and Monitor omits the document count.

The [panel handlers](../../../tools/desktop/apps/utilities.omg) return requests to the owner. A displayed title, icon or running task does not authorize an app launch. [Settings](../../../tools/desktop/workspace/appearance/preferences.omg) only proposes a new revision when the requested layout is valid and different. Editing is disabled when storage is withheld, the session is read-only or the bar's settings editor is in use.

[Regression checks](../../../tools/desktop/checks/utility_checks.omg) exercise pointer and keyboard input, rendering inside a translated client, storage denial, layout changes and switching to an admitted app.
