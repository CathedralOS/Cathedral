# Interactive Windows workspace

Select **Desktop · Native Windows · Chooser, Colors and Notes · Temporary workspace**
in VS Code and press F5. On Windows x86-64 you can also run these commands
from the Cathedral repository with Omega on PATH.

```powershell
omega build --target windows_x86_64 --build-dir build/native-desktop tools/native-desktop/build.omg
.\build\native-desktop\omega-program.exe
```

For a fast restart select **Desktop · Native Windows · Run last build**
or run the second command. Both skip compilation and source checks.
Rebuild after editing sources.
No QEMU, firmware or guest disk is involved. Closing the window discards
all changes, including saved notes.

## Try it

- Colors opens first. Press Enter to toggle the background. Use the close
  control in the top right to retire the app.
- Select an icon on the bottom bar or use F9 for Colors and F10 for Notes.
  Switching preserves the editor's draft. Relaunching after an app closes
  starts a fresh instance with its saved records.
- In Notes type letters, digits, spaces and Enter. Use Backspace to edit.
  F1 saves the draft. F2 reloads the saved version. F3 duplicates a saved
  note and F4 advances through the notes. This workspace has eight slots.

## Execution boundary

[The window](main.omg) is one ahead-of-time Windows executable. It links the
distribution's [Chooser](../../source/distribution/applications/chooser/app/main.omg),
[Colors](../../source/distribution/applications/colors/app/main.omg) and
[Notes](../../source/distribution/applications/notes/app/main.omg) packages.
Each runs its own application state machine. The host resumes it on input,
completes requests synchronously and stops at a wait or exit. The window
displays the resulting pixels with Win32. [Chooser](launcher.omg) reads its
app directory and draws the launcher using its own image commands.
[Colors](swatches.omg) and [Notes](editor.omg) each get a private temporary
store. [Note objects](documents.omg) have local IDs and revisions.

This is a trusted development executable for desktop interaction. The three
apps share one Windows process. Service acquisition here is local to the
adapters. There is no native syscall trap, independent process protection,
hardware driver stack, user login or support for arbitrary downloaded code.
The workspace supports one foreground app. System management, task history,
cursor preferences and settings persistence need their installed services.

For the full startup path or an independently built Cathedral ELF use the
[interactive guest](../boot-harness-rs/README.md#try-an-independently-built-app).
A future runtime could launch the same
[Cathedral executable](../../wiki/spec/execution/executables.md) as the guest
on a compatible CPU. It must isolate each independent program and enforce the
[virtual kernel contract](../../wiki/spec/execution/components_and_matrices.md#native-gate-issuance-and-hosted-execution)
even for direct instructions outside the supplied gate.
