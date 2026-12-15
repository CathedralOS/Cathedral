# Chooser

[Distribution guide](../index.md) · [Specification](../../../spec/README.md)

## Chooser: Omega login picker and desktop taskbar

[Source](../../../../source/distribution/applications/chooser/)

The installed chooser is a standalone Omega process. [native entry](../../../../source/distribution/applications/chooser/native/main.omg) invokes [process/main.omg](../../../../source/distribution/applications/chooser/process/main.omg), which acquires interaction and storage links, runs the app, and cleans up. Its manifest requests required imports without granting authority. The startup argument picks login-picker or taskbar mode and names the launcher's scoped object.

Click the four-square grid and press **T** to tile open apps or **S** to
return to a single view. The expanded bar also offers split and single
rectangle icons when space permits. These [layout requests](../../../history/matrix/workspace.md#stock-workspace-selection-and-windows)
are local to this bar's owner. They leave saved preferences alone.
The centered field matches a [local title](../../../../source/distribution/applications/chooser/policy/interaction/titles.omg).
Enter reviews the match and a second Enter requests the launch.

When the guest owner installs a [Files role](../workspace.md#files-and-named-documents-in-the-installed-matrix),
open the four-square grid and click the folder to its left or press **F**.
This selects the running Files instance if one already exists. In Files,
use **Right** for applications and **Left** for documents. The trusted
bar asks separately before creating a document, opening its selected
edition in Folio or saving submitted changes. Check the action and full
name. Choose **Allow** or **Cancel**. Keyboard confirmation starts on
Cancel. Opening an application from Files gives it its normal grants.

The app takes named `State` and `Exchange` values and returns a `Command`. `Exchange` holds the frame, 4,080-byte payload (one directory page or raster chunk), transport result, startup argument, and wait request; `Phase` names the active continuation. No host opcode or 4,096-word packet appears in this app API.

Start at [app/main.omg](../../../../source/distribution/applications/chooser/app/main.omg), then [session/session.omg](../../../../source/distribution/applications/chooser/app/session/session.omg): acquire services, list the realm, refresh state, poll, dispatch input, render, and wait (with an optional 100-tick idle refresh to observe task exits after surface notices). Responsibilities:

- [Catalogue](../../../../source/distribution/applications/chooser/app/catalogue/catalogue.omg) streams `ENTRIES` pages and resolves hidden roles before [reading optional titles and icons](../../../../source/distribution/applications/chooser/app/catalogue/resources.omg).
- [Input](../../../../source/distribution/applications/chooser/app/session/input.omg): tracks pointer edges per channel and routes clicks to tasks, settings, confirmations, or tiles.
- [Actions](../../../../source/distribution/applications/chooser/app/session/actions.omg): runs launch, copy, and close intents and handles replies; [Management](../../../../source/distribution/applications/chooser/app/management.omg) ties force-stop confirmation to the observed task ticket and cancels on replacement.
- [Settings](../../../../source/distribution/applications/chooser/app/settings/settings.omg): holds layout edits; [persistence](../../../../source/distribution/applications/chooser/app/settings/persistence.omg) resolves `Matrix`, reads a pinned revision, rejects concurrent edits, reads back uncertain saves before retry, applies geometry separately, and reports dirty/uncertain drafts to owner `LOSS`.
- [Rendering](../../../../source/distribution/applications/chooser/app/rendering/rendering.omg): updates retained surfaces and full images; [Images](../../../../source/distribution/applications/chooser/app/rendering/images.omg) stages chunks and [pixels](../../../../source/distribution/applications/chooser/app/rendering/pixels.omg) rasterizes tiles and panels. Epoch changes rebuild surfaces without losing app state.

The centered island has two modes. The compact bar selects a running
instance by the ticket it displayed. Its X selects that exact instance
before requesting ordinary close. Additional instances and off-page tasks
get their own overlapping-window icons. The **Apps** grid asks the local
directory for a new listing, widens the icons' hit areas, and requests
launch by object even if an instance is already running. Click the grid
again to leave that view. The
owner decides admission. [Presentation metadata](#launcher-presentation-records) has no role
in service selection, executable identity, task control or grants.

In a guest, click the centered sparkle field and type a visible app name
or `open notes`. Press Enter to review and Enter again to request launch.
Click the field again, click away or press Backspace on an empty query
to leave. [Ask](../../../../source/distribution/applications/chooser/app/session/ask.omg) only matches a unique title on the
current page. It rechecks the slot and local object before using the
normal launch path. It has no network or voice service. The field shares
one tile image with the pin to its right. On a narrow bar without space
for both sides, the pins take priority.

On [Windows](../../../../tools/native-desktop/README.md#choose-a-program)
the immediate owner supplies the prompt and utility buttons. The
reporting launcher reserves that space in the same [layout](../../../../source/distribution/applications/chooser/policy/layout.omg)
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

The [policy map](#chooser-decisions) passes named values directly without intermediate local policy packets (wire formats decode at the session boundary).

### Native boundary and ownership

The [process reading path](#chooser-process) separates app dispatch, service exchange, storage decoding, image ownership, and waiting over the [Omega user runtime](../../platform/runtime.md#omega-process-runtime). Transport handles stay in the process adapter while the app sees plain observations and emits commands; owner HEALTH/LOSS keeps answering during pending service calls.

`ENTRIES` returns up to 51 80-byte rows; the adapter checks bounds, metadata, and ascending cursors, copies those bytes, and releases the reader before resuming the app. The chooser collects up to 51 executable candidates while resolving named roles. `HEAD`/`READ` are inline, `COPY_TREE` sends a name, settings `PUBLISH` sends 104 bytes, and images stage in 4,080-byte chunks up to 64 KiB. No raw handles, PIDs, global locators, or devices reach app code. Existing grants cover settings panels with no kernel or matrix quota changes.

Fixture-only probe wrappers live under `probes/{recovery,launcher-startup-fault,picker-startup-fault}/` and select dedicated `entry::Program` providers in `process/main.omg` (`RecoveryProbeProvider`, `LauncherStartupFaultProvider`, `PickerStartupFaultProvider`) without altering the ordinary `native/` executable.

### Verification

Run [`--hosted ... chooser both`](../../../../tools/hosted-chooser/README.md)
for fast feedback on page validation, continuation and launch selection in
Psi and native Omega. The host stops at the first surface request.

Run [`omega-chooser-test`](../labs/apps.md#chooser-catalogue)
for six installed picker runs with controlled providers. The fixture checks
catalogue continuation, malformed pages, launch selection, owner replies,
image transfers, refresh and budget recovery. The [desktop tests](../../../../tools/boot-harness-rs/README.md)
exercise login, taskbar close, settings recovery, cold boot, launcher
recovery, force-stop management and nested startup failures.

## Chooser decisions

[Source](../../../../source/distribution/applications/chooser/policy/)

The installed Chooser and linked Windows workspace share these Omega
decisions. The policy takes data and returns decisions without calling
services.

- [Catalogue](../../../../source/distribution/applications/chooser/policy/catalogue/catalogue.omg) resolves the hidden template/launcher,
  excludes the background and bounds the visible entries. [Metadata](../../../../source/distribution/applications/chooser/policy/catalogue/metadata.omg)
  recognizes exact roles and executable type. [Name](../../../../source/distribution/applications/chooser/policy/catalogue/name.omg) names a new user.
- [Resources](../../../../source/distribution/applications/chooser/policy/catalogue/resource.omg) validates passive titles and artwork.
  [Assets](../../../../source/distribution/applications/chooser/policy/catalogue/assets.omg) provides stock records for packaging and the
  linked directory. See the [wire format and authority limits](#launcher-presentation-records).
- [Interaction](../../../../source/distribution/applications/chooser/policy/interaction/interaction.omg) dispatches a typed input to
  [pointer hit testing](../../../../source/distribution/applications/chooser/policy/interaction/pointer.omg) or [keyboard navigation](../../../../source/distribution/applications/chooser/policy/interaction/keyboard.omg).
  Both share the [geometry](../../../../source/distribution/applications/chooser/policy/layout.omg) used by the painter.
- [Actions](../../../../source/distribution/applications/chooser/policy/interaction/actions.omg) turns a selection into a launch, copy,
  settings, management or retry intent. [Task hits](../../../../source/distribution/applications/chooser/policy/interaction/tasks.omg)
  select an observed task ticket before any close request.
- [Outcomes](../../../../source/distribution/applications/chooser/policy/outcomes.omg) interprets actual replies, including refusal,
  lost work, launch receipts and stopped-task observations.

[The app session](../../../../source/distribution/applications/chooser/app/session/session.omg) owns service sequencing and
persistent UI state. [Its input entrance](../../../../source/distribution/applications/chooser/app/session/input.omg) decodes
Matrix events and tracks scoped pointer edges before invoking interaction policy.
[Its action entrance](../../../../source/distribution/applications/chooser/app/session/actions.omg) executes the selected intent
through supplied endpoints. A UI selection grants no authority.

The [desktop policy tests](../../../../tools/omega-user/policy-test/chooser.omg)
exercise page navigation, stale replies, icon decoding and task ticket selection.

## Chooser process

[Source](../../../../source/distribution/applications/chooser/process/)

Start at [main.omg](../../../../source/distribution/applications/chooser/process/main.omg): install service/control connections, run
[application/application.omg](../../../../source/distribution/applications/chooser/process/application/application.omg), then clean up.
[application/operations.omg](../../../../source/distribution/applications/chooser/process/application/operations.omg) dispatches the app's
named commands to services, storage and presentation. The app itself remains
in `../app/`; it does not handle kernel objects or process bootstrap.

- [services/exchange.omg](../../../../source/distribution/applications/chooser/process/services/exchange.omg) publishes once and services
  independent owner control while awaiting the selected peer.
- [services/requests.omg](../../../../source/distribution/applications/chooser/process/services/requests.omg) scopes storage requests and
  retains outgoing attachments; [replies.omg](../../../../source/distribution/applications/chooser/process/services/replies.omg) accepts only
  plain replies or bounded directory pages.
- [storage/entries.omg](../../../../source/distribution/applications/chooser/process/storage/entries.omg) uses the platform's canonical
  metadata and ordered-row validator, then releases the incoming reader.
- [memory/payload.omg](../../../../source/distribution/applications/chooser/process/memory/payload.omg) copies one bounded chunk;
  [presentation/images.omg](../../../../source/distribution/applications/chooser/process/presentation/images.omg) sequences private
  allocation, contiguous writes, sealing and transfer.
- [services/waiting.omg](../../../../source/distribution/applications/chooser/process/services/waiting.omg) preserves the refresh deadline
  while handling owner traffic. A failed owner reply retires that connection
  without wedging independent service calls.

The native package requests interaction and storage imports; its manifest
requests authority and never grants it. The platform user runtime owns syscall,
connection, deadline and attachment primitives. The native adapter is x86-64.

`tools/omega-user/chooser_test.py` boots the actual process against a controlled
Rust provider. It checks a full 51-row page and continuation, malformed metadata,
row order and extent, owner progress during a held storage call, image contents,
periodic refresh, and page/channel/notification refunds after cancellation.
The desktop and settings tests exercise the same executable against real matrix
and storage services. Exact qualification and compiler provenance live in
[TASKS_RUST.md](../../../../TASKS_RUST.md).

## Launcher presentation records

[Source](../../../../source/distribution/applications/chooser/)

These records are an optional distribution convention for today's packaged
programs. The [native executable contract](../../../spec/execution/executables.md)
owns the long-term format. The records have no connection to the target's
service imports, launch gate, or identity.

### Read path

1. [Catalogue](../../../../source/distribution/applications/chooser/app/catalogue/catalogue.omg) uses the supplied storage
   connection to enumerate executable objects. Resolve startup roles and
   remove the launcher and Background before reading presentation data.
   The login picker uses its directory labels directly.
2. [Resources](../../../../source/distribution/applications/chooser/app/catalogue/resources.omg) asks for HEAD of each visible
   object and reads its last 32 bytes at that revision. If the title is
   valid and the object is long enough, read the preceding 32 bytes too.
   Check the reply's object, revision and size before accepting either
   record. The maximum is five heads and ten inline reads per page.
3. The [decoder](../../../../source/distribution/applications/chooser/policy/catalogue/resource.omg) validates the entire record
   before accepting it. Missing, unreadable, stale or invalid records leave
   a directory label or a generic icon. There is no implied trust in a
   label, even if it matches a familiar program. The launcher never runs
   code to display an icon.
4. A launch request carries the original local object. The owner checks
   current admission and service offers. Presentation reads do not pin a
   launch version or make a trusted assertion about what will run.

### Bytes on disk

All integers are little endian. The final record is the existing
`CTHTIT01` magic followed by 1–13 printable ASCII characters without
leading or trailing spaces and zero padding to 32 bytes. Display letters
are folded to capitals for the stock font.

An optional `CTHICO01` immediately precedes it. The eight magic bytes
are followed by 24 bytes in one of two encodings.

* **Shapes** use six 32-bit words in painter's order. Each has eight
  hexadecimal digits, most significant first, `ORGBXYWH`. O selects
  1 for a filled rectangle, 2 for rounded corners or 3 for a disc. RGB
  uses four bits per channel. X and Y locate the top left on a 16 × 16
  grid. W and H store the extents minus one. Shapes must fit, discs must
  be square and unused trailing words must be zero. At least one shape
  is required.
* **Bitmap** uses a 64-bit header of `0x4RGB` with all higher bits zero,
  then 16 one-byte rows from top to bottom. Bit zero is leftmost. Each
  set bit covers two horizontal grid cells in the given color. Zero bits
  keep the underlying tile.

The [sampler](../../../../source/distribution/applications/chooser/app/rendering/art.omg) is bounded to the icon box. This
format contains no pointers, fonts, child surfaces, external references
or extension calls. The display protocol and its resource handles can
evolve independently.

The [packager](../../../../tools/elf-trim/README.md) writes stock artwork
for known distribution titles. An explicit icon overrides that default.
The linked desktop publishes the same resources through its local
[directory](../../../../tools/native-desktop/directory.omg). No global
catalogue, path or Matrix ancestry is needed.
