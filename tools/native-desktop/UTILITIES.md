# Workspace utilities

These four tools are windows in the active Matrix. They share the user's current workspace. Each Matrix keeps its own window selections and layout.

| Window | Try it |
| --- | --- |
| **Files** | Save a note with **F1** in Notes, then open **Documents** and click the first line to preview the saved revision. Scroll with **Up** and **Down**. **Backspace** returns to the list. **Open Notes** launches or focuses the editor, preserving its current draft and selection. |
| **Files → Applications** | Select a bundled or installed app and choose **Open app**. **Left** and **Right** change tabs, **Up** and **Down** select a row, and **Enter** activates it. An unavailable package can still have a title and icon. |
| **Settings** | Select outer margin or bar height and use **−** or **+** to adjust it. The arrow keys also work. **Defaults** requests the stock values for both settings. A compact window may temporarily use smaller margins and bar height to leave space for apps. |
| **Tasks** | Click a running app to return to it, or select it with **Up** or **Down** and press **Enter**. **Monitor** opens the counters. |
| **Monitor** | View guest steps and completed frames in this Matrix, including the staged bar and background, available storage rights and, with room, slot and saved note counts. Use **Tasks** or **Enter** to return to the list. |

Enlarge a window if the client area is smaller than 350 × 230. Below this size the controls are inactive.

## Scope and authority

[Files](file_panel.omg) reads published records from this workspace's Notes collection. It validates the Notes format before displaying text. Unsaved drafts, installed apps' private storage and host directories are outside its scope. With storage withheld, Files hides both tabs and Monitor omits the document count.

The [panel handlers](utilities.omg) return requests to the owner. A displayed title, icon or running task does not authorize an app launch. [Settings](preferences.omg) only proposes a new revision when the requested layout is valid and different. Editing is disabled when storage is withheld, the session is read-only or the bar's settings editor is in use.

[Regression checks](utility_checks.omg) exercise pointer and keyboard input, rendering inside a translated client, storage denial, layout changes and switching to an admitted app.
