# Interactive Windows workspace

Select **Desktop · Native Windows · Chooser, Colors and Notes · Temporary workspace**
in VS Code and press F5. On Windows x86-64 with Omega on PATH you can
also run these commands from the Cathedral root.

```powershell
omega build --target windows_x86_64 --build-dir build/native-desktop tools/native-desktop/build.omg
.\build\native-desktop\omega-program.exe
```

For a fast restart select **Desktop · Native Windows · Run last build**
or run the second command. Rebuild after editing sources. No QEMU, firmware
or guest disk is involved. Closing this temporary window discards its data.

## Try a nested desktop

1. Click **New User** in Chooser, then select **User 1**. Create up to
   three local profiles. These are development workspaces with separate
   data. They have no passwords or Windows account integration.
2. In Colors press Enter to toggle the background. Click Notes or press
   F10. Type letters, digits, spaces and Enter. Backspace edits, F1 saves,
   F2 reloads, F3 copies and F4 cycles through notes. Each level has eight
   note slots. Switch to Colors with F9.
3. Select **Nested** or press F11. The child gets its own launcher, Colors
   and Notes. Save a different note here. Nest again to reach level three.
4. F8 closes the current level and restores its parent. Reopen the same
   child to check that its saved note survived. F12 returns to the user
   picker. Both actions check for unsaved Notes in every affected level.
   Save or discard through the editor before retrying.
5. The X inside an app closes just that app. The title-bar X closes the
   Windows workspace and asks before discarding an unsaved draft.

## Execution boundary

[The window](main.omg) is one ahead-of-time Windows executable. It links
the distribution's [Chooser](../../source/distribution/applications/chooser/app/main.omg),
[Colors](../../source/distribution/applications/colors/app/main.omg) and
[Notes](../../source/distribution/applications/notes/app/main.omg) packages.
[Workspace](workspace.omg) runs a separate instance of the launcher for
each level, routes input to the foreground and retains the parent's app
state. The bottom strip belongs to the host. [Task management](tasks.omg)
uses the stock Matrix [instance catalogue](../../source/distribution/matrix/service/children/workspace/catalogue.omg)
and [close decisions](../../source/distribution/matrix/service/children/control/main.omg).
[Directory replies](directory.omg) supply the linked entries and user
templates. [Note objects](documents.omg) have local IDs and revisions.

This trusted host completes app requests synchronously. The installed Matrix
process, native syscall path, independent address spaces, hardware drivers,
background services, cursor policy and settings persistence still require
the guest. For the full startup path or an independently built Cathedral ELF
use the [interactive guest](../boot-harness-rs/README.md#try-an-independently-built-app).
An isolated runtime must enforce the
[virtual kernel contract](../../wiki/spec/execution/components_and_matrices.md#native-gate-issuance-and-hosted-execution)
even for direct instructions outside the supplied gate.

## Regression check

The Linux x86-64 target runs a [workspace check](check.omg) with the same
picker, task catalogue, editor, presentation and close logic. Test window
creation, key dispatch and title-bar close separately with the GUI.

```sh
omega build --target linux_x86_64 --build-dir build/native-desktop-check tools/native-desktop/build.omg
build/native-desktop-check/omega-program
```
