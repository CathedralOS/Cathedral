# Chooser: Omega login picker and desktop taskbar

The installed chooser is a standalone Omega process. [native entry](native/main.omg) invokes [process/main.omg](process/main.omg), which acquires interaction and storage links, runs the app, and cleans up. Its manifest requests required imports without granting authority. The startup argument picks login-picker or taskbar mode and names the launcher's scoped object.

Click the four-square grid and press **T** to tile open apps or **S** to
return to a single view. The expanded bar also offers split and single
rectangle icons when space permits. These [layout requests](../../matrix/service/children/workspace/README.md)
are local to this bar's owner. They leave saved preferences alone.
The centered field matches a [local title](policy/interaction/titles.omg).
Enter reviews the match and a second Enter requests the launch.

When the guest owner installs a [Files role](../../matrix/process/children/browser/README.md),
open the four-square grid and click the folder to its left or press **F**.
This selects the running Files instance if one already exists. In Files,
use **Right** for applications and **Left** for documents. The trusted
bar asks separately before creating a document, opening its selected
edition in Folio or saving submitted changes. Check the action and full
name. Choose **Allow** or **Cancel**. Keyboard confirmation starts on
Cancel. Opening an application from Files gives it its normal grants.

The app takes named `State` and `Exchange` values and returns a `Command`. `Exchange` holds the frame, 4,080-byte payload (one directory page or raster chunk), transport result, startup argument, and wait request; `Phase` names the active continuation. No host opcode or 4,096-word packet appears in this app API.

Start at [app/main.omg](app/main.omg), then [session/session.omg](app/session/session.omg): acquire services, list the realm, refresh state, poll, dispatch input, render, and wait (with an optional 100-tick idle refresh to observe task exits after surface notices). Responsibilities:

- [Catalogue](app/catalogue/catalogue.omg) streams `ENTRIES` pages and resolves hidden roles before [reading optional titles and icons](app/catalogue/resources.omg).
- [Input](app/session/input.omg): tracks pointer edges per channel and routes clicks to tasks, settings, confirmations, or tiles.
- [Actions](app/session/actions.omg): runs launch, copy, and close intents and handles replies; [Management](app/management.omg) ties force-stop confirmation to the observed task ticket and cancels on replacement.
- [Settings](app/settings/settings.omg): holds layout edits; [persistence](app/settings/persistence.omg) resolves `Matrix`, reads a pinned revision, rejects concurrent edits, reads back uncertain saves before retry, applies geometry separately, and reports dirty/uncertain drafts to owner `LOSS`.
- [Rendering](app/rendering/rendering.omg): updates retained surfaces and full images; [Images](app/rendering/images.omg) stages chunks and [pixels](app/rendering/pixels.omg) rasterizes tiles and panels. Epoch changes rebuild surfaces without losing app state.

The centered island has two modes. The compact bar selects a running
instance by the ticket it displayed. Its X selects that exact instance
before requesting ordinary close. Additional instances and off-page tasks
get their own overlapping-window icons. The **Apps** grid asks the local
directory for a new listing, widens the icons' hit areas, and requests
launch by object even if an instance is already running. Click the grid
again to leave that view. The
owner decides admission. [Presentation metadata](RESOURCES.md) has no role
in service selection, executable identity, task control or grants.

In a guest, click the centered sparkle field and type a visible app name
or `open notes`. Press Enter to review and Enter again to request launch.
Click the field again, click away or press Backspace on an empty query
to leave. [Ask](app/session/ask.omg) only matches a unique title on the
current page. It rechecks the slot and local object before using the
normal launch path. It has no network or voice service. The field shares
one tile image with the pin to its right. On a narrow bar without space
for both sides, the pins take priority.

On [Windows](../../../../tools/native-desktop/README.md#choose-a-program)
the immediate owner supplies the prompt and utility buttons. The
reporting launcher reserves that space in the same [layout](policy/layout.omg)
used for input. No launcher needs to know how deeply it is nested.

When the owner offers task management, open **Apps** to see **End App**
or press F3 with Chooser focused. The same action can appear beside an
actual warning. The confirmation starts on Cancel and is bound to the
observed ticket. Ordinary launches leave Settings in place.

Each page holds up to five apps. When more apps are installed,
click the arrow at the right edge of the final tile or press Right with that tile
selected. Left from the first tile selects the final app on the preceding page.
Both directions wrap around the full installed list. Press Enter to launch the
selected app. The keyboard and mouse use the same scoped catalogue.

The [policy map](policy/README.md) passes named values directly without intermediate local policy packets (wire formats decode at the session boundary).

## Native boundary and ownership

The [process reading path](process/README.md) separates app dispatch, service exchange, storage decoding, image ownership, and waiting over the [Omega user runtime](../../../platform/libraries/user-runtime/README.md). Transport handles stay in the process adapter while the app sees plain observations and emits commands; owner HEALTH/LOSS keeps answering during pending service calls.

`ENTRIES` returns up to 51 80-byte rows; the adapter checks bounds, metadata, and ascending cursors, copies those bytes, and releases the reader before resuming the app. The chooser collects up to 51 executable candidates while resolving named roles. `HEAD`/`READ` are inline, `COPY_TREE` sends a name, settings `PUBLISH` sends 104 bytes, and images stage in 4,080-byte chunks up to 64 KiB. No raw handles, PIDs, global locators, or devices reach app code. Existing grants cover settings panels with no kernel or matrix quota changes.

Fixture-only probe wrappers live under `probes/{recovery,launcher-startup-fault,picker-startup-fault}/` and select dedicated `entry::Program` providers in `process/main.omg` (`RecoveryProbeProvider`, `LauncherStartupFaultProvider`, `PickerStartupFaultProvider`) without altering the ordinary `native/` executable.

## Verification

Run [`--hosted ... chooser both`](../../../../tools/hosted-chooser/README.md)
for fast feedback on page validation, continuation and launch selection in
Psi and native Omega. The host stops at the first surface request.

Run [`omega-chooser-test`](../../lab/omega-harnesses/README.md#chooser-catalogue)
for six installed picker runs with controlled providers. The fixture checks
catalogue continuation, malformed pages, launch selection, owner replies,
image transfers, refresh and budget recovery. The [desktop tests](../../../../tools/boot-harness-rs/README.md)
exercise login, taskbar close, settings recovery, cold boot, launcher
recovery, force-stop management and nested startup failures.
