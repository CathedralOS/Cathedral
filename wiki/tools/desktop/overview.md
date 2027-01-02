# CINE on Windows and Linux

[Tools](../index.md) · [Source](../../../tools/desktop/)

Select **CINE** in VS Code's **Run and Debug** menu and press **F5**.
Choose **Fresh install** for a temporary session or **Saved install** to
keep users, apps and files between runs. Both choices build the native
desktop and open the user picker. With LLVM available, F5 also
[stages Chooser, Background, Notes, Colors, Files and Folio](stock.md) and verifies the
six Cathedral executables before startup. Without LLVM or with the direct
launch below, the desktop uses linked versions of these apps. This choice does not change the
interpreter used for independent installs.

### Linux x86-64

Run from the Cathedral root with Omega on PATH and a local X11 or XWayland display.

```sh
omega build --target linux_x86_64 --build-dir build/host/desktop tools/desktop/build.omg
build/host/desktop/cathedral --saved
```

The [Linux adapter](../../../tools/desktop/host/linux/surface.omg) uses
[core X11](../../../tools/desktop/host/x11/) on the local Unix socket.
It reads `DISPLAY` (`:N` or `:N.0`) and looks for the display cookie in
`XAUTHORITY` or `~/.Xauthority`. Use a 24-bit display with little-endian
32-bit pixels. A Wayland session needs XWayland. Remote displays and
native Wayland are unsupported. The window manager handles outer placement.

For a local file prompt, type a path relative to the working directory
or an absolute path, then press **Enter**. This field accepts printable
ASCII. **Backspace** deletes and **Esc** cancels. Confirm host prompts
with **Y** or decline with **N** or **Esc**. A missing display exits with
a diagnostic. The [regression checks](#regression-check) run headlessly.

### Windows x86-64

Run these commands from the Cathedral root with Omega on PATH.

```powershell
omega build --target windows_x86_64 --build-dir build/host/desktop tools/desktop/build.omg
.\build\host\desktop\cathedral.exe --saved
```

For a fast restart, repeat the second command. Omit `--saved` for
a temporary session. Rebuild after editing sources.
No QEMU, firmware or guest disk is involved.

### Try the two Chat panes

Run the desktop executable with `--chat` on either host.
This opens a temporary workspace with Alice on the left and Bob on the right.
Type up to 34 printable ASCII characters and press **Enter**. Click the other
pane or press **Tab** to reply. Each pane keeps a draft and eight recent
messages. Your own bubble means the broker accepted a send. A route change
can still discard a message waiting for delivery.

| Key | Parent policy |
| --- | --- |
| F1 | Connect sibling Matrices locally. |
| F2 | Route through three Matrix levels on Bob's side with a 750 ms delay each way. |
| F3 | Withdraw both branches, including queued traffic. Drafts remain editable. |
| F4 | Give Alice a separate conversation with a simulated echo service. Bob stays offline. |

This [hosted exercise](../../../tools/desktop/apps/chat.omg) uses separate app state and delegated
[broker grants](../../../source/distribution/lab/network/room/routes.omg)
in one host process. Closing the window discards both conversations.
The workspace requires no sockets or saved install. For the automated
checks see [Chat routing](../network/lab.md#chat-routing).

### Work with several windows

Open a user, start **Notes**, then choose **Files**. Click a visible part
of either window to bring it forward. Drag its title to move it or its
bottom right corner to resize it. Release the title at the left or right
edge for a half-width window or at the top to maximize it. Side snapping
needs at least 708 pixels across the work area. The three buttons on the
right minimize, maximize or restore, and close. Choose a minimized app
on the bar to bring it back. The same shortcut or button reopens a tool.

To arrange open apps side by side, click the four-square grid and press
**T** or choose the split rectangle. Press **S** with the grid open or
choose the single rectangle to maximize the apps again. The controls appear
when there's room in the expanded bar. Click a pane to focus it. The layout
belongs to the active Matrix. [Saved workspaces](cabinet.md) remember explicit layout changes. Owner tools such as
Files float above the apps. On QEMU a nested desktop can occupy a pane.

For larger text and controls in an installed app, click **1x** in its title
bar. Click **2x** to switch back. This also works for staged Notes and
Colors. The app sees half the client dimensions, rounded up, and each
logical pixel occupies a 2 × 2 block. The upper-left corner stays fixed.
Only the window's content changes scale. The title, launcher and other
windows keep their original size.

A client smaller than 520 × 288 temporarily returns to 1x. Widen or
maximize the window to restore 2x. The choice stays with the running
instance through minimize and restore. A new independent launch opens
at 1x. The Files browser and a document opened for editing request 2x
whenever the window is large enough.

Each Matrix keeps its own stacking order. **Nested** opens in a window
above the parent's apps, with its own bar. Drag the title to move it or
the right or bottom edge to resize it. The window follows the pointer
and its desktop rearranges as you resize it.
The title buttons minimize, maximize and close the subtree. The title
stays visible when maximized. Click the overlapping rectangles between
minimize and close to restore the previous size and position. **Ctrl+F11**
also switches between maximized and windowed.

Click outside the child or press **F7** to return. **F11** reopens
the child in the same place. Its frame position lasts for this session.
The child renders at the exact width and height of its client area.
Resizing the window rearranges the desktop instead of scaling it.
On a small desktop the parent can omit the frame or cover its own
dock to give the child its whole display. **F7** still returns to the
parent. Neither option uses space outside the parent's lease.

| Shortcut | What opens |
| --- | --- |
| Ctrl+E | [Files](utilities.md#edit-a-workspace-document) and the local app catalogue |
| Ctrl+D | Published Notes, including [Open copy](utilities.md#open-a-copy) |
| Ctrl+, | Settings for this Matrix |
| Ctrl+T | Tasks, with the current catalogue of running apps |
| Ctrl+M | Monitor, with interpreter and storage counters |
| Ctrl+Space | Ask, with local commands and a confirmation step |
| Ctrl+grave | Terminal, with short commands such as `ps` and `ls` |

More [utility instructions](utilities.md) and [command examples](operations.md)
cover storage restrictions, approvals and history. Try **Ctrl+Space**,
type **open files**, press **Enter** to review and **Enter** to approve.
**Esc** cancels. The **>_** button opens Terminal. Neither panel has
access to a host shell or a network service. On narrow desktops some
buttons disappear. The shortcuts still work when the keyboard is granted.
The mouse wheel moves the selection in a focused owner panel or command
list. It does not generate keyboard events for a guest app.

### Resize the desktop

Drag an edge or maximize the window. Each visible Matrix gets a new
view of the available space, keeping its bar, open apps and drafts.
A parked child gets the new bounds when it returns. On Windows the first window
occupies 85% of the monitor's work area in each dimension. Ordinary
launches remember the window position, normal size and maximized state
in `build/window-placement.bin`, even in temporary mode. To reset
[window placement](../../../tools/desktop/host/windows/placement.omg), close the window and move that
file aside. It is independent of your user data.

For reproducible tests, pin the Matrix view with `--size=WIDTHxHEIGHT`
alone or after `--saved` or `--resume`. For example, run

```powershell
.\build\host\desktop\cathedral.exe --saved --size=1920x1080
```

At that size, open a profile and click **Nested** twice using the
default layout. The innermost app gets 1872 × 768 pixels. Each Matrix
reserves 8 pixels on either side and 104 vertically for the bar, gap
and margins. An ordinary adaptive run at the same client size gives
the app exactly the same view.

The [viewport](../../../tools/desktop/windows/viewport.omg) uses the host client dimensions in
logical pixels. The supported range starts at 800 × 600, with up to
4096 pixels per axis and 9,437,184 pixels total. This includes landscape
and portrait 4K. An unsupported preset falls back to adaptive sizing.
Outside these limits or in fixed mode, the host fits the desktop into
the window. The inspector and standalone preview use 800 × 640. Clicks
in black margins have no effect. A button released over a margin or
outside the window still reaches the app that captured the press.
Windows handles display scaling. Apps keep their own icon and font sizes.

### Return directly to an app

After a saved run, you can reopen the last user and Matrix from the
Cathedral root using the existing executable.

```powershell
.\build\host\desktop\cathedral.exe --resume
```

For example, launch Notes two levels down, save with F1, then close the
window with X. Resume selects that profile and takes the same route
through Chooser and the Nested tiles. F7 returns to the app you had open
in the parent. Each launch starts fresh instances of the selected apps.
Notes opens its usual saved document. Drafts, parked children, open
Settings panels and temporary access restrictions stay out of the file.
This shortcut is for local developer profiles without authentication.

The [destination](../../../tools/desktop/workspace/resume.omg) updates with each checkpoint and on normal
exit. F12 clears it. A missing destination, an unavailable profile or a
recovered checkpoint opens the picker. Use **Saved install** in VS Code to start
at the picker regardless of the last destination.

## Try a nested desktop

1. Click **New User** in Chooser, then select **User 1**. Create up to
   three local profiles. These are development workspaces with separate
   data. They have no passwords or host account integration.
2. The new desktop shows Dusk and an icon bar. Click the three colored
   circles or press F9 for Colors, then press Enter to toggle its background.
   Click the white page for Notes or press
   F10. Type letters, digits, spaces and Enter. Backspace edits, F1 saves,
   F2 reloads, F3 copies and F4 cycles through notes. Each level has eight
   note slots. Switch to Colors with F9.
3. Click **Nested**, the blue frame with a purple inset, or press
   **F11**. Click **Nested on the new bar** to go deeper. Continue as
   memory permits. Each desktop sees its own resolution and a local
   origin of (0, 0).
4. Return to a parent and click Notes on its bar. Click its Nested
   icon again to return to the same subtree. Drafts, Settings and
   restrictions stay in memory. **F7** moves up one level. **F11**
   reopens the child. The X on the Nested icon closes its subtree if
   every affected level can close safely.
5. **F8 Close** retires the current level and all its children. Reopen the
   same child to check that its saved note survived. Only the first
   three levels have persistent stores. Deeper branches are temporary:
   park them with F7 to keep their data; closing them discards it.
   **F12 Users** returns
   to the user picker. Both check for unsaved Notes and Settings in every
   affected level, including hidden children. Resume the relevant level
   and save through the editor before retrying. To discard all unsaved
   changes in the current subtree, press **F8** a second time after a
   refusal. The host asks for confirmation. Dismissing the prompt cancels the action.
6. The X on an app window closes that app. The X in the outer host
   title bar closes the workspace and asks before discarding an unsaved draft.
7. Restart the saved workspace. Select the same user, open Nested and press
   F10. The saved child note is available again. A temporary launch starts
   with an empty picker and leaves the saved file alone.

## Choose a program

Each Chooser receives just its local directory. The directory exposes
read-only [presentation records](../../architecture/distribution/apps/chooser.md#launcher-presentation-records)
for the programs it offers. F9, F10 and F11 hit the same displayed cells as
the mouse. Starting an idle desktop acquires no Colors or Notes endpoints.

The sparkle field at the center opens [Ask](operations.md). To its right
are Files, Tasks, Terminal, Monitor and Settings, in that order. To see
program names, open the folder and select Applications. The sliders on
the left open Chooser's layout editor.

A light line marks a live task. Select its icon to bring it forward or its
X to request ordinary close. The **Apps** grid refreshes the directory and widens
the cells. Choosing there asks the owner for a launch. Selecting a pin switches to its existing instance. For another window,
open a workspace executable through Files and approve a fresh launch.
Click **Apps** again to return to task switching.

The desktop samples [Dusk](../../../source/distribution/applications/background/app/dusk.omg)
inside the empty app pane after Background's paint succeeds. The installed
Background uses its existing solid paint. Both use the distribution's Chooser.

## Install a Cathedral app

1. Download or build a **trusted Cathedral x86-64 executable**. For a local
   example, [build Notes](../packaging/programs.md#build-a-cathedral-executable)
   and choose `program.cxe`.
   Windows executables and ordinary Linux programs use
   different ABIs. This development interpreter implements a subset of the
   Cathedral ABI and has no security audit for untrusted binaries.
2. Enter a user or child Matrix. Open the **Apps** grid and click **+** to the
   left of the island, or press **Insert** directly. Narrow bars may only
   have room for the keyboard shortcut. Choose a file in the host picker.
   If you already inspected it with F6 and F8, press **Insert** in the
   inspector to install the exact snapshot you reviewed.
3. **Insert** fills an empty pin first. With both pins occupied, a CXE
   goes into Files instead. **Ctrl+Insert** imports a CXE directly into
   Files even with a vacant pin. Select **Applications** in Files (Right
   arrow), select the file, press Enter and confirm. For a pin, click
   its tile. The [guest adapter](../../../tools/desktop/programs/guest.omg) starts the saved
   bytes with a private x86-64 interpreter, a fresh view, a local instance
   ticket and the services available here. Press **Ctrl+T** to switch
   to a running instance. A nested Matrix has its own files and pins.
4. Close using the X on the task. After input, the owner checks for
   unsaved work. A saved, responsive guest can close immediately. If it
   reports changes, is still processing input or cannot answer, the
   desktop asks before discarding the instance. Cancel is the default.
   To delete a program and its private files, close all its windows.
   For a pin, right-click and choose **Remove**. For a file, select
   **Documents** in Files, find it in its folder and press Delete.

New profiles created with the [staged desktop](stock.md) have [Folio](../../architecture/distribution/apps/folio.md#folio) in the first install slot. Existing profiles can install `build/apps/Folio.cxe` with **Insert**. Launch it from the bar for a small
file editor that runs as an independent CXE. Save two files and press F4
to browse them. Each Matrix has its own copy and private volume. Removing
the app deletes that volume.

The host picker only supplies bytes on explicit host input. No app
gets a host path, network authority or file handle. The
[installer](../../../tools/desktop/programs/install.omg) requires a writable Matrix outside Settings.
Each image may use up to 2 MiB. Two pinned snapshots retain the older
profile layout, support legacy images and are eligible for Files role
selection and Open with. **Insert** checks for identical bytes first.
The [file importer](../../../tools/desktop/files/import_file.omg) places validated CXE bytes under
a local name in Home, resolving name collisions with numbered suffixes.
**Ctrl+Insert** can explicitly create a separate copy. The
[workspace](cabinet.md) charges actual bytes against a 4 MiB allowance
and shares 32 directory entries between documents, folders and programs.
No app starts during import, catalogue refresh or session restore.

Each approved **Open** of an executable file creates a fresh instance.
Multiple windows of that file see the same private records. Copying a
file gives the copy its own empty private volume. Moving or renaming a
file preserves the volume. The owner rechecks the object and edition
at launch. Titles, icons and filenames grant no rights. Only an explicit
role launch receives a listing. See [running-app budgets](admission.md)
for interpreter, surface and instruction charges. Use **Ctrl+M** to see
the current reservations and **Ctrl+T** to select a minimized task.

The [import resolver](../../../tools/desktop/programs/requirements.omg) requires an Interaction binding.
Storage may be required, optional or absent. A missing required contract
refuses admission. Each granted volume holds up to eight records of 244
bytes each. The host enforces inherited write restrictions on create,
publish and copy. The keyboard follows the same focus and key grants as
the linked apps. A guest sees local coordinates inside its own view.
Each runnable interpreter in the visible Matrix gets a bounded slice,
including while another app covers it. A save can finish in the background.
A parked Matrix waits until selected again. Unsupported
instructions, traps and exhausted budgets stop that task. The host
never executes guest code natively and never forwards an unknown call
to the host OS. These are in-process development checks. Use the guest
kernel for full syscall coverage and hardware tests.

### Choose a Files app

Right-click a closed installed CXE and choose **Use as Files**. Check
the app number and approve access to this Matrix's catalogue. The new
browser opens immediately. Opening the same CXE from an ordinary app
icon still gives it an ordinary app session. Close the browser and
right-click its installed icon to **Reset Files**. Removing it restores
the default too. Each nested Matrix has its own choice.

For a test replacement, install `build/apps/Files.cxe` with **Insert**.
Use the same role menu as any independent provider. [The browser
protocol](../../../source/distribution/desktop/documents/browser.omg)
requires Interaction and runs without Storage. An unrelated app can
run in this slot but may have no interface for browsing. Use the
owner's menu to reset it.

### Update an installed CXE

Close the app, right-click its icon in the current Matrix and choose
**Update**. The number identifies the same installation slot as in Ask
and Files. Pick a trusted, compatible CXE in the host prompt.
Check the confirmation before approving. For an app with Storage, approval
lets the selected code read and change **all of this installation’s private
files** on launch. Cancel is the default. Press Escape or click outside the
menu to dismiss it before choosing a file.

The host reviews the selected snapshot and uses the same bytes on approval.
It checks both CXE images, the unchanged service and resource declaration,
the current Matrix’s write and app storage permissions, and that the target
is still closed. A refused update leaves the old build and files in place.
An accepted update works even when both slots are full. Click the icon to
launch it. In a saved workspace, the next checkpoint pairs the new bytes
with the existing records. A save warning means the disk write remains
unconfirmed.

No publisher signature or file-format migration is available. A name or
icon match proves nothing about compatibility. To try a different app or
changed service declaration with its own empty storage, install it separately.
Back up important data before granting a replacement access to it.

## Adjust a workspace

For immediate changes open **Settings** with Ctrl+comma. To preview edits
before saving, click the sliders beside the app icons. Change **Bar height** and **Spacing**
with the minus and plus buttons, or use the arrow keys and Enter.
**Save** applies the change immediately. **Cancel** returns to the
launcher and discards any changes since the last save. App shortcuts
are paused while the launcher is editing. Each profile and nested
level has its own layout. If the saved bar and spacing would leave
fewer than 64 rows for the app, that level uses the default compact
layout until there is enough room again. Its saved values stay intact.

The [settings adapter](../../../tools/desktop/workspace/appearance/settings.omg) serves the Chooser's revisioned
Matrix configuration and checks the live request with the stock
[layout policy](../../../source/distribution/matrix/service/children/configuration/main.omg).
The same placement controls the app's view, clipped drawing and input.

## Inspect a running workspace or a local program

Press **F6**. The desktop keeps its current view
and drafts while you inspect the user, nesting depth, IPC replies, memory
objects sent and kernel turns. These counters cover all linked roles since
window startup. Try F1 on an edited note and F2 to read it back. Each
transferred record increases **Objects sent**, even if the provider
later refuses to store it. The count includes Chooser directory listings,
profile names and Settings data. An empty user picker has already
received a listing containing its hidden template.
Press **Escape** or **F6** to return.

**Current services** shows what the running clients at this level
actually acquired. Each client with storage receives two endpoints.
**Endpoints sent** counts all such transfers since startup, including
those for apps that have since closed. **Wakes** counts successful
notification waits when linked clients resume. Compare **Chooser** and
**Background**. Only the launcher of these two gets storage. Open Notes,
then compare its storage row with a temporary child using the steps below.
Turning off writes leaves the existing endpoints in place. After loading
a file, cycle F2 to **Live apps** to see this table again.

### Try a restricted subtree

To start a child without app storage, press **F6**, then **F1**. The
inspector shows **Next child app storage off**. Return with Escape and
press F11 to create a new child. A running child keeps its original
offer. If the parent already has a **Nested** task, save any drafts
in that branch and close it with the X on that task before relaunching.

The linked launch checks the stock Matrix import policy. **Notes** can
start without storage. It opens in temporary mode and sees no saved
notes. **Colors** requires storage and cannot launch here. Further
descendants inherit the omission. Chooser retains its own directory and
Settings service. Return to the parent, restore the offer and launch a
fresh child to work with the saved data again.

### Change access while a Matrix runs

Open a user or nested Matrix, then press **F6**. The two switches
apply immediately to this level and any children you open below it.
The host keeps its own shortcuts and controls so you can always return.

* **F3 Writes** toggles write access for Notes, Colors, installs, their private
  files and the Settings object. Try saving an edited note under the restriction. The service
  refuses publication and the draft stays open. Restore access in the
  inspector. In Notes press F1 once to check the last saved revision
  and again to publish the still-pending draft.
* **F4 Keys** toggles the keyboard grant from the parent. Mouse input
  still works. Open a nested Matrix, choose Notes and try typing.
  A child cannot widen the grant. Its inspector shows **Denied by parent**.

Changing either switch cancels any Files or shared editor request
awaiting approval in this Matrix and its descendants. Restoring the
switch does not approve an old operation. The draft survives and a
fresh Save makes a [new request](../../architecture/distribution/documents.md#one-use-requests).

Close the restricted level to retire its switches or toggle them back
at the level that set them. The switches are temporary, including in
a saved workspace. These tests exercise Cathedral's local input grants
and service replies in a trusted process. They provide no host OS
security boundary.

### Check a program

Open the inspector with **F6**, then press **F8** or click **F8 Open**.
Choose a local Cathedral x86-64 file in the host prompt. This loads
the image for inspection. Check the status and press F2 to see the
requested services before choosing F5 or F9. Cancel leaves the previous
selection intact. Use Escape to stop a preview before opening another
file. F8 on the desktop still closes the current subtree.

**F7** in the inspector reads the selected file again. With no selection
it reads `build/preview.cxe`. Outside the inspector and preview F7 goes
to the parent. Ordinary workspace startup does not read the file.
You can rebuild in place and press F7 again without restarting the host.
The last successful load remains visible if the new file cannot be read
or fails validation. An existing guest build supplies a sample at
`build/omega-user/distribution/applications/notes/native/program.elf`.

The [reader](../../../tools/desktop/apps/preview.omg) reads a bounded snapshot through one handle.
Windows excludes writers. Linux checks for a regular file and rejects a final symlink.
Finish writing an executable before opening it.
The [image loader](../../../tools/desktop/programs/image.omg) uses the kernel's
[shared decoder](../../../source/kernel/core/user_tasks/admission/program.omg), copies the
initialized bytes, zero-fills the remaining memory and reports the entry,
stack size and access rights. The loaded image is data in the host. It is
never entered, granted a service, persisted or installed by this action.
To run that file with the installed kernel and its isolation, use the
[QEMU preview commands](../boot/harness.md#try-an-independently-built-app).

### Run an independent program

**F6 → F7 → F5** loads and runs the selected file while the linked
desktop is paused. Try a known Cathedral Notes build. Type a sentence,
press Backspace and click the app's close button. The app itself generates
its text and decorations. **Escape** stops the preview and returns to
the inspector. **F6** returns to the desktop. In the running preview,
**F5** starts again from the same snapshot and **F7** reads a replacement
from disk and starts it. Both discard the temporary session. A failed
reload goes to the inspector without running the previous image.

To go straight to the file, build the native window once and run
`& .\build\host\desktop\cathedral.exe --preview`.

Both `--preview` and `--scratch` accept a path after the switch, including
a quoted Windows path with spaces. For example, from the Cathedral root

```powershell
.\build\host\desktop\cathedral.exe --scratch .\build\omega-user\distribution\applications\colors\native\program.elf
```

F7 follows that path until you select another file. A missing or
unreadable selection leaves the preview stopped. It never falls back
to a different file. Paths stay in the host and are forgotten on exit.

This runs one standalone x86-64 Cathedral program in the
[Omega interpreter](../hosted/x64.md). It has a 320 × 200 view
at 2× scale and its own control channel and Interaction connection.
There is no app storage in this mode, even from a saved desktop.
Notes reports temporary mode, Background paints one solid color, and
Colors is refused before startup because it requires storage.
The linked workspace remains the fast path for everyday editing,
saved documents and nested Matrices. Interpreted pixel generation is
slower. Use known development builds. This experimental instruction
subset and broker have not been audited for untrusted downloads.

### Run with private storage in memory

Pass `--scratch` to the same executable. From the linked workspace use
**F6 → F7 → F9**. F9 in the inspector offers Storage alongside Interaction.
The same stock import selection limits the offer to the program's
declaration. Background still receives only Interaction.

* In standalone Notes, type a short line and press **F1**. Wait for
  the app to return to **Ready for input**. Press **F5** to start a
  new instance against the same private records. It should load the line.
* With standalone Colors press **Enter** and wait for the color to change.
  Press **F5** to verify the next instance loads the same color.
* **F7** discards the records before loading a replacement. **Escape**
  and **F6** end this preview. Returning to the inspector and starting
  another program always starts with empty records.

The store holds eight records, each up to 244 bytes. No guest receives
the saved workspace file or a host path. F5 keeps successful writes
from this snapshot only. Exiting CINE discards everything
in this store.

### Check a program's service requirements

With an image loaded, click **F2 Show Services** or press F2 inside
the inspector. The first page offers interaction and storage. Press F2
again to remove storage from this hypothetical offer. The next page
shows the actual linked clients. Press F2 again to return to the region
list. This leaves your active Matrix untouched.
The F3 and F4 controls still affect the running linked workspace.

The [scanner](../../../tools/desktop/programs/requirements.omg) reads Cathedral service metadata from
the exact file snapshot used by the image loader. The stock Matrix
[selection policy](../../../source/distribution/matrix/service/children/launch/imports.omg)
checks the declared requirements against these two offers. Colors requires
both. Notes can run without storage. Tone requests audio playback,
which neither offer includes. A successful match covers import versions
only. Checking requirements never starts the program. An absent declaration
is shown explicitly and cannot start in the preview.
A malformed declaration rejects the replacement.

## What survives a restart

The [checkpoint service](../../../tools/desktop/programs/services/storage.omg)
uses a [host file adapter](../../../tools/desktop/host/files.omg) for
exact transfers and flushes. Windows uses exclusive sharing and Linux uses
a nonblocking advisory lock. Both keep the saved session in
`build/native-workspace.bin` relative to the working directory. Start
from the repository root after building. Close an existing saved window
before opening another. The [checkpoint](../../../tools/desktop/files/archive/snapshot.omg) keeps profiles,
Colors, settings, published Notes, installed programs and their committed
private files. It also saves [Files documents, the Files handler and window
positions](cabinet.md) separately for each user and Matrix level.
Drafts and running tasks stay in memory. The file contains plaintext developer data.
It is independent of the QEMU disk. Keep a copy outside `build/` before
cleaning build products if you want to keep the data.

After a change the host writes the pinned programs, [private records](../../../tools/desktop/files/archive/archive.omg),
[executable objects](../../../tools/desktop/files/archive/object_archive.omg), directories and placement preferences into the alternate bank, then
publishes and flushes the corresponding 20 KiB checkpoint. The two original
checkpoint slots are still at the beginning of the file. Both generations
fit in 153,657,344 bytes (about 147 MiB). Older workspaces keep their existing
records and start with defaults for any missing features.
Back up before switching versions, since
older builds cannot open the extended file. Removal is logical and
earlier generations may retain the old bytes. If writing fails, a warning appears below the desktop. Press F5 in the window
to retry. At startup the host checks both generations and reports recovery
when a damaged slot leaves a usable one. If neither slot is usable the host
refuses to open a nonempty file. Move it aside to start fresh. The checksum
detects accidental corruption and provides no authentication.

## What happens on close

[The owner](../../../tools/desktop/programs/services/loss.omg) checks the requested ticket before closing a client.
A Matrix close also checks the descendants it would retire, including
inactive windows and parked children. A linked draft or unsaved layout
still protects the workspace. A guest can answer only for itself.

For an interpreted task at an eligible wait, [CINE](../../../tools/hosted/x64/core/services/loss.omg)
copies its execution state and issues Cathedral's LOSS request through
the owner channel. This bounded inquiry cannot publish files, access the
desktop or consume input. The copy is discarded after the answer. The
live task continues where it stopped if the user cancels. Missing,
malformed or late replies never count as a clean answer. A clean reply
is valid only for that decision. It gives no authority to any other app.

These checks protect drafts. Removing a closed install still deletes its
private volume. A temporary workspace still loses its data on exit.

## Execution boundary

[CINE](../../../tools/desktop/main.omg) is one native executable per host.
[The build](../../../tools/desktop/build.omg) selects the Windows or Linux
providers for the [window and event loop](../../../tools/desktop/host/surface.omg),
[workspace files](../../../tools/desktop/host/files.omg), [program selection](../../../tools/desktop/workspace/selection.omg)
and [private page stacks](../../../tools/desktop/host/pages.omg). The workspace,
compositor, interpreter and checkpoint format are shared. CINE links
the distribution's [Chooser](../../../source/distribution/applications/chooser/app/main.omg),
[Background](../../../source/distribution/applications/background/app/main.omg),
[Colors](../../../source/distribution/applications/colors/app/main.omg) and
[Notes](../../../source/distribution/applications/notes/app/main.omg) packages for direct launches.
With staged applications CINE interprets those four CXEs.
[Files and Folio](utilities.md#edit-a-workspace-document) also run as
independent CXEs when the launcher supplies their digests.
The [Chooser provider](../../../tools/desktop/workspace/launcher/hosted_chooser.omg) receives only the requests
needed to serve the local directory, display, placement and app catalogue.
[Workspace](../../../tools/desktop/workspace/workspace.omg) runs a separate instance of the launcher for
each level, routes input to the foreground and retains the parent's app
state. [Input routing](../../../tools/desktop/workspace/routing.omg) delegates the view and keyboard grant
through the picker and each visible level using Cathedral's
[World library](../../../source/platform/libraries/matrix/world/level.omg).
World assigns local group and channel names and captures a press for the
original child. Windows capture and X11 pointer grabs keep releases outside the window visible.
Each owner delegates a local monitor through World with the inherited
input restrictions. The [host compositor](../../../tools/desktop/windows/projection.omg) clips the
[frame](../../../tools/desktop/windows/nesting.omg) to the parent grant and copies matching rows at
one pixel per client pixel. Pointer coordinates translate by the same
offset. Moving a window changes that offset; changing its client extent
issues a new grant. A host resize rebuilds the visible chain from the
outermost owner inward, including parked ancestors.
[Task management](../../../tools/desktop/programs/services/tasks.omg)
uses the stock Matrix [instance catalogue](../../../source/distribution/matrix/service/children/workspace/catalogue.omg)
and [close decisions](../../../source/distribution/matrix/service/children/control/main.omg).
[Directory replies](../../../tools/desktop/files/directory.omg) supply linked entries, installed app cards
and user templates. [Note objects](../../../tools/desktop/files/documents.omg) have local IDs and revisions.

[Window geometry](../../../tools/desktop/windows/panes.omg) and [owner controls](../../../tools/desktop/windows/chrome.omg) operate in
local coordinates. [Interaction](../../../tools/desktop/programs/services/interaction.omg) resolves title controls,
panel hits and commands before [routing](../../../tools/desktop/workspace/routing.omg) delegates input to
the selected app's client rectangle. [Compositing](../../../tools/desktop/workspace/desk.omg) replays
published content back to front without ticking covered apps. Files,
Settings, Tasks, Monitor and the command panels currently run as local
owner tools. They occupy no application tickets and have no host file picker.

The [guest interpreter](../../../tools/hosted/x64/core/process.omg) has its own
process-local [syscall adapter](../../../tools/hosted/x64/core/bridge.omg) and
[service broker](../../../tools/hosted/x64/core/services/mail.omg). The linked apps use the
following transport separately.

CINE [parks a view](../../../tools/desktop/workspace/branches.omg) between input turns.
Two private stacks hold ancestors and parked descendants.
[Windows](../../../tools/desktop/host/windows/pages.omg) compresses each page.
[Linux](../../../tools/desktop/host/linux/pages.omg) uses sparse anonymous
memory files. Each record spans one whole session. CINE writes nonzero
4 KiB blocks and any partial tail. The kernel supplies zeros for the
holes on restore. Reusing a slot discards its previous contents first.
Deep stacks with dense data can still consume substantial memory.
Only the active view runs. Opening a fresh view copies the verified
executables, inherits restrictions and starts a separate bus. Returning
restores the parked owners, not a new launch. These process-local pages
never enter the workspace file.

The [transport](../../../tools/desktop/transport/bus.omg) creates a Cathedral kernel session per view.
The picker has one client and provider pair. Each level has four more
pairs for Chooser, Background, Colors and Notes. These adapters live for the
session and the kernel schedules their turns. The Matrix catalogue still
issues and retires the app instance tickets. For a request the client sends
an eight-word frame on its own endpoint and blocks. The provider receives
that frame and responds on the reverse endpoint. The client resumes, reads
the reply and eventually parks when the application waits for input.

- [Startup](../../../tools/desktop/programs/acquisition.omg) sends ACQUIRE frames through each pair.
  The provider uses the [service selector](../../../source/platform/contracts/reference/services.omg)
  to check the version, grant and requested part.
- Interaction uses the original connection. The provider creates a
  [kernel notification](../../../tools/desktop/transport/bells.omg), sends the wait right through that
  connection and drops its own wait handle. The client receives only
  the wait right. On subsequent turns the host schedules the provider
  to signal before the client consumes the notification. The host still
  decides when to wake each role. This exercises immediate waits, with
  no independent client threads or timer-driven background polling.
- A storage provider [creates two kernel channels](../../../tools/desktop/transport/endpoints.omg).
  It moves one end of each through IPC_SEND_CAP. The client takes
  the new names with IPC_RECEIVE_CAP and uses them for storage,
  including transfers carrying frozen memory. App and subtree retirement
  close both sides. Parking a child keeps its channels alive.
- [Background](../../../tools/desktop/workspace/appearance/backdrop.omg) probes storage, confirms its refusal and
  paints the workspace whenever it receives a new view. It has no input.
  Background and Notes send base paint frames through the scheduled
  provider, which checks the view, base layer and dimensions.
- Chooser binds storage to its own scheduled provider. Its
  [catalogue adapter](../../../tools/desktop/workspace/launcher/catalogue.omg) sends new profile names, Settings
  lookups and configuration writes through memory IPC. Directory pages
  travel back the same way. Chooser checks the requested byte limit,
  ordered 80-byte rows, metadata and cursor before using a listing.
  Image staging still uses a linked buffer.
- Colors and Notes send [view, poll and surface creation](../../../tools/desktop/programs/services/presentation.omg)
  frames and [scoped storage requests](../../../tools/desktop/programs/binding.omg). The installed
  encoders and decoders handle storage frames. The provider checks the
  binding, deadline, object and revision before changing a record.
- Each publish and successful Notes bulk read carries a [frozen memory
  object](../../../tools/desktop/transport/loan.omg) through the kernel's memory IPC operations. The host
  supplies one page for the duration of the transfer. The receiver uses
  its own read grant, then releases it. Colors reads fit inside the reply.
  The provider stores the records locally. Raster images, Colors
  rectangles and owner queries still use local calls.
- The host completes each turn synchronously. An IPC failure stops the
  session and displays a warning. Restart the window to recover.

These scheduler slots share one trusted process. The installed Matrix
process, native trap entry, independent address spaces, hardware drivers,
background services and cursor policy still require
the guest. For the full startup path or an app needing other services
use the [interactive guest](../boot/harness.md#try-an-independently-built-app).
An isolated runtime must enforce the
[virtual kernel contract](../../spec/execution/components_and_matrices.md#native-gate-issuance-and-hosted-execution)
even for direct instructions outside the supplied gate.

## Regression check

On either host pass `--check-nesting` first, followed by the same staged
app arguments as the GUI. The [native check](../../../tools/desktop/checks/branch_checks.omg) opens
ten levels, resizes the host, parks and reopens a branch under a narrower grant and
returns through the parked parents. Exit zero means success.

On Linux x86-64, `--check` tests X11 event translation and
[sparse page allocation and reuse](../../../tools/desktop/checks/page_checks.omg)
without opening a display. It then runs a [workspace check](../../../tools/desktop/check.omg) with the same
picker, task catalogue, editor, presentation and close logic. Mouse
checks sample the three launchers, switch at an ancestor, protect a
draft, reopen the branch and close it from the parent. The suite also
installs an independent x86-64 process with its own declaration and
presentation records, launches it through Chooser and checks real exit,
corruption refusal, slot reuse, scoped imports and nested visibility. It checks
per-task IPC counters, scoped reads and writes, malformed
catalogue rows and short receive limits, released page
charges and the effect of closing a launcher endpoint on nested launch.
With the [staging arguments](stock.md), it also drives the interpreted
picker and launcher, checks nested app launches and applies layout changes.
The regular suite checks floating nested desktops, parent focus, live
drag and resize before release, small-screen fallback and draft retention. Test
window creation, key dispatch and title-bar close separately with the GUI.

```sh
omega build --target linux_x86_64 --build-dir build/host/desktop-check tools/desktop/build.omg
build/host/desktop-check/cathedral --check
build/host/desktop-check/cathedral --check-nesting
```

### macOS x86-64

Run from the Cathedral root with Omega on PATH on an Intel Mac. Sign the
executable ad-hoc with the hypervisor entitlement to run hosted `.cxe` apps
natively on Intel VT-x via Apple's `Hypervisor.framework` (without signing,
execution falls back cleanly to the pure-Omega interpreter):

```sh
omega build --target macos_x86_64 --build-dir build/host/desktop tools/desktop/build.omg
codesign --force --sign - --entitlements tools/desktop/host/macos/entitlements.plist \
  build/host/desktop/cathedral.app/Contents/MacOS/cathedral
build/host/desktop/cathedral.app/Contents/MacOS/cathedral --saved
```

The [macOS adapter](../../../tools/desktop/host/macos/surface.omg) opens a
native Cocoa/AppKit window, presents BGRX32 frames through CoreGraphics
(`CGImage` + `NSImageView`), translates `NSEvent` keyboard, modifier, pointer
and scroll input, locks `build/native-workspace.bin` with `flock` and parks
nested Matrix sessions in an unlinked sparse temporary file. The
[macOS Hypervisor backend](../../../tools/hosted/x64/macos/hypervisor.omg)
executes Cathedral `.cxe` user binaries directly in 64-bit Ring-3 on Intel
VT-x with hardware W^X page tables, `INT 0x80` gate trapping and deadline-based
preemption. Run the headless macOS regression checks with `--check` and
`--check-nesting`:

```sh
build/host/desktop/cathedral.app/Contents/MacOS/cathedral --check
build/host/desktop/cathedral.app/Contents/MacOS/cathedral --check-nesting
```

### Portable workspace checks on macOS and Linux

Build the shared workspace checks on Apple silicon with the following
commands. Use `macos_x86_64` on an Intel Mac or `linux_x86_64` on Linux.

```sh
omega build --profile portable --target macos_arm64 --build-dir build/host/cine-check tools/desktop/build.omg
build/host/cine-check/cine_workspace_check && echo "CINE workspace checks passed"
```

The checker takes no arguments and runs silently. A failed assertion traps.
The [linked fixtures](../../../tools/desktop/checks/fixtures.omg) exercise
the same workspace, app, IPC and interpreter assertions as the linked
Linux suite. The [Linux entry point](../../../tools/desktop/host/linux/start.omg)
and [macOS entry point](../../../tools/desktop/host/macos/start.omg) own
platform event and sparse storage checks. Use the normal platform build for
those checks, the six staged apps or the ten-level parking exercise.
