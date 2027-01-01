# Installed Matrix

[Distribution guide](index.md) · [Specification](../../spec/README.md)

## Matrix process

[Source](../../../source/distribution/matrix/process/)

Start at [program/main.omg](../../../source/distribution/matrix/process/program/main.omg). The [session build](session.md#user-session)
hosts sign-in and one selected user. The [ordinary build](../../../source/distribution/matrix/native/main.omg)
hosts installed user and nested matrices. Each uses the same [process runtime](../platform/runtime.md#omega-process-runtime),
[World](../platform/hosting.md#world) and [stock policy](policy.md#matrix-policy).
The [Boot Matrix](session.md#boot-matrix) supervises the session from outside this process.

The native binary links `program`. On each tick, [the turn loop](../../../source/distribution/matrix/process/program/turn.omg)
advances four phases in order. A failure in one phase still lets the others
run before the process decides whether to park or clean up.

1. Receive parent updates, retire children and advance recovery.
2. Serve owner commands, realm setup, child handshakes and physical input.
3. Serve child requests, storage, funding and launches.
4. Restore input capacity, notify children, advance presentation and settle reservations.

Start in `connections` for traffic with the parent, display and storage.
Follow `children` for slot policy and `realm` for configuration jobs.
All four packages use `shared` for process state.

### [program/](../../../source/distribution/matrix/process/program/build.omg)

[Seat policy](../../../source/distribution/matrix/process/program/seat.omg) assigns the session’s only user slot during BIND. The session rejects direct desktop configuration and placement overrides. Commands routed to the selected user still reach that user’s own Matrix.

- [startup.omg](../../../source/distribution/matrix/process/program/startup.omg): inspects the environment. Four endpoints, plus an optional fifth for playback setup, mean a display root (opening owner control first since the supervisor connects immediately after spawn, then display, then input source). Two endpoints mean a parent matrix's broker pair (owner control first, then parent interaction, storage pair, and the first view snapshot). Any other shape is refused.
- [commands.omg](../../../source/distribution/matrix/process/program/commands.omg): handles owner commands on the kernel-installed control pair—HEALTH, BIND at the root (turning display extent and keys into the World grant with the full tile allowance and source streams; under a parent, the parent grants the view), LAUNCH_IMAGES, LAUNCH_POLICY, and LAUNCH_PLACE per slot, child/storage/stored-launch commands, routed child commands, LOSS (the bare word, distinct from LAUNCH_IMPORTS), CONFIGURE, supervisor recovery commands (nested launcher fallback, slot save-recovery grant, recovery poll, RESTORE_STORAGE after provider replacement), RESOLVE_PATH in this realm, and World placement commands. Unknown commands are rejected.
- [stopping.omg](../../../source/distribution/matrix/process/program/stopping.omg): checks owner STOP, requests retirement once, and keeps the owner ticket until collection and bookkeeping finish. A full reply mailbox retains the ticket for a later turn. This runs with or without a pending scene while other connections stay active.

### Workspace windows

Each installed Matrix starts in Single mode. Open Apps and choose the two
panes icon or press **T** to tile the live apps. Click a pane to work in it.
Choose the single rectangle or press **S** in Apps to keep that pane visible
and hide the rest. This works in each nested desktop independently. Narrow
desktops keep the keyboard actions even when the icons do not fit.

[Window policy](../../history/matrix/workspace.md#stock-workspace-selection-and-windows) computes the partition.
[Arrangement](../../../source/distribution/matrix/process/children/arrangement/windows.omg) maps it into the granted
workspace. [Focus](../../../source/distribution/matrix/process/connections/view/window_focus.omg) follows a fresh press routed
by World, which owns per-group key delivery and pointer capture. On a direct
size change from the parent, [resize](../../../source/distribution/matrix/process/connections/view/window_resize.omg) reissues
previously bound child views after World retires the old epoch. This requires
uninterrupted authority with the same keys and surface allowance.

### [connections/](../../../source/distribution/matrix/process/connections/build.omg)

Storage, parent, and display connections.

- [upstream.omg](../../../source/distribution/matrix/process/connections/parent/upstream.omg): talks to the parent matrix. Polls the parent interaction link for this matrix's view and one queued input event per snapshot (adopted and routed by World under parent names) whenever the parent rings the bell, the last snapshot had more data, or an owner command needs a view not yet granted. The same link sends surface, image, and batch updates upward. Regular polling submits once and yields to the turn loop; completed snapshots wait until input retirement allows adoption, and wakeups during a pending poll trigger the next request.
  [parent/connection.omg](../../../source/distribution/matrix/process/connections/parent/connection.omg) owns poll, visual, and funding requests and dispatches replies using the runtime's two-request window; backpressure yields without resubmitting accepted requests. Setup requests the v4 pipeline handshake, and child listeners opt in before accepting a hello. Each turn makes at most three receive attempts and adds the broker's wait handles and partial-transfer deadline. [parent/calls.omg](../../../source/distribution/matrix/process/connections/parent/calls.omg) routes remaining synchronous callers through that same dispatcher so they cannot consume a poll reply as a visual result. Startup and explicit refreshes still block; regular polls, presentation, and launch funding yield. A pending parent poll leaves owner HEALTH and queued input live.
- A workspace can offer playback import 32 to an installed program. Each Matrix checks the actual grant and stamps the admitted child slot onto stream requests. Opening a stream carries a read-only view of the application's shared PCM ring. Nested hosts forward that view through their broker. The shell supplies a private setup channel. At first use the root moves the mixer-facing halves of three dynamic channels over it. The service receives stream opens, ordinary commands and scoped policy on distinct channels. The physical mute key sets policy on the focused root child and its descendants. Retirement revokes that subtree before the slot can serve another program. See [audio forwarding](../../../source/distribution/matrix/process/connections/audio/audio.omg) and the [wire contract](../../../source/platform/contracts/audio/protocol.omg).
- A playback client calls `exclusive(stream, requested)` over the same connection.
  Each Matrix stamps the stream scope. Stream status word 7 reports the
  preference. The stock host admits requests while continuing to mix all
  streams, including system sounds. A Matrix owner may send
  `MATRIX_AUDIO_WITHDRAW` with a slot and zero remaining arguments to clear
  requests in that subtree through the policy channel. Gain, mute and stream
  custody stay intact. Retirement clears the preference with the stream.
- [listing.omg](../../../source/distribution/matrix/process/connections/parent/listing.omg): resolves realm names one ENTRIES page at a time against the wanted 32-byte name, supporting discovery, configuration, and RESOLVE_PATH without keeping a local attachment. [realm_names.omg](../../../source/distribution/matrix/process/realm/realm_names.omg) holds startup names.
- [Surfaces](../../../source/distribution/matrix/process/connections/presentation/surfaces.omg) map to display tiles at the root and to parent surfaces when nested. World clips and translates updates. The Matrix commits only after the display or parent accepts them.
- [Batches](../../../source/distribution/matrix/process/connections/presentation/batches.omg) publish staged updates as one transaction. [Compact rectangles](../../../source/distribution/matrix/process/connections/view/rects.omg) group one or two paints. Each backing retains one image until overwritten or erased.
- [Replay](../../../source/distribution/matrix/process/connections/presentation/replay.omg) queues owed erasures during a turn. A caller that needs to reuse a surface waits for the flush to complete. Selection and layout changes share this transport and scene barrier.
- [arrangement.omg](../../../source/distribution/matrix/process/children/arrangement/arrangement.omg): runs stock layout policy to propose placements, then captures live World bindings. Existing geometry and content remain active while waiting on the parent; refusal preserves them, and late cancellation restores the prior scene. Completion installs accepted geometry and default launch policy, then runs owed erasures before reusing ranks. Changed extents invalidate surface names so apps redraw.
- [storage/storage.omg](../../../source/distribution/matrix/process/connections/storage/storage.omg): manages storage. Root provider links connect on first grant or request; nested instances use the broker's single storage pair, which reports binding revision and realm. STORAGE_GRANT binds a child's storage link to a source and scope; STORAGE_REVOKE and STORAGE_BINDING clear and query it; STORAGE_STATUS lists failed root sources. Each child request is authenticated, stamped, checked for containment when both scope words are used, relayed with its sealed attachment (plus this matrix's revision upstream), and answered with the reply and attachment. Local reads (such as program images) share the first source. A lost or late link retires that source's bindings until regranted; if a parent rejects this matrix's revision, it refreshes the binding once.
  [children.omg](../../../source/distribution/matrix/process/connections/storage/children.omg) keeps each child's listener ticket, grant, and sealed input. Each provider link shares one [exchange.omg](../../../source/distribution/matrix/process/connections/storage/exchange.omg) receiver across child relays and local reads; containment checks, binding queries, and replies resume across turns. A retiring child drains its accepted exchange before releasing input so a replacement listener cannot inherit its reply. Grants are rechecked before sending queued work, including after upstream binding updates. Switching provider channels revokes old grants before the new handshake, even if that handshake fails. Startup, owner binding, and listing still use [synchronous.omg](../../../source/distribution/matrix/process/connections/storage/synchronous.omg) without bypassing the exchange receiver. Child launches use retained reads and install prepared bindings locally after rechecking permission.
- [source.omg](../../../source/distribution/matrix/process/connections/source.omg): handles the physical input endpoint. POINTER_SOURCE moves the compositor cursor and routes pointer events through World; KEY_SOURCE routes keys; RESET cancels both. The driver verifies owner commands are refused on this endpoint before trusting it.
- [scene.omg](../../../source/distribution/matrix/process/connections/scene.omg): compositor client sending six-word frames over sized requests, with sealed images behind image updates.
- [cursors.omg](../../../source/distribution/matrix/process/connections/view/cursors.omg): resolves pointer cursor preferences from the child under each pointer, sending changes upstream when nested or setting the compositor cursor at the root.

### [children/](../../../source/distribution/matrix/process/children/build.omg)

Admitting, funding, presenting, and retiring children.

- [construction/construction.omg](../../../source/distribution/matrix/process/children/construction/construction.omg): configures a reserved launch, submits construction, and opens control and storage listeners. Child LAUNCH and owner RUN_OBJECT use asynchronous receipts and keep refusals through retirement; boot recovery and setup still block. [configuration.omg](../../../source/distribution/matrix/process/children/construction/configuration.omg) sets bounded CPU and catalogue grants. Lifecycle collects cancelled submissions and returns reservations even when publication beats cancellation.
- [Spawn](../../../source/distribution/matrix/process/children/lifecycle/spawn.omg) handles RUN_PAGES and RUN_MEMORY for the next launch. The shell uses the root-only SEAT_RECOVERY command to select the starting, failed or locked offline UI. Only the boot-supplied program gets slot zero, with interaction, two channels and no descendant slots.
- [Control handshakes](../../../source/distribution/matrix/process/children/lifecycle/controls.omg) let a nested host set up its broker before accepting control. The Matrix sends hello and keeps serving, returning BUSY to routed commands until the reply arrives. Short probes check kernel readiness against a fixed deadline. Expiry tears down the child.
- [Retirement](../../../source/distribution/matrix/process/children/lifecycle/retirement.omg) collects children after STOP, close or listener loss. The slot keeps its task ID through reporting, release and workspace updates. Each visit rechecks the scene barrier because a fallback may have started. Recording outcomes before scene completion prevents double collection. Setup and shutdown explicitly drain outstanding retirements and fallback scenes. Final memory release still blocks.
- [Reservations](../../../source/distribution/matrix/process/children/lifecycle/reservations.omg) become releasable when child frames reach zero. The Matrix retries refused releases each turn and before funding. It also releases returned descendant reservations unless a local slot or deferred cleanup still owns them.
- [forward.omg](../../../source/distribution/matrix/process/children/forward/forward.omg): tracks one pending owner-control request per child. For routed owner commands, stock control policy decodes the first hop into a slot and deadline, strips the hop, forwards the command, and returns the child's reply. Owner LOSS queries all children at once and returns only whether anything might be lost. Sibling close queries its target and stops it only on a clean answer—missing, malformed, busy, or late answers never authorize stopping. Late replies are drained unanswered before the slot accepts another request. Accepted clean close answers stay held until collection finishes; a full requester outbox retries on a local wakeup without needing new input, and replacement listeners never receive an old incarnation's reply.
- [slots.omg](../../../source/distribution/matrix/process/children/requests/slots.omg): serves one child listener per turn, dispatching acquisition to the runtime offer, surface/batch commands to presentation (sealed attachments allowed only behind image commands), LAUNCH/LAUNCH_STATUS to stored launches, FUND to funding, workspace commands/CLOSE to workspace, and everything else to World under the connection's incarnation. [responses.omg](../../../source/distribution/matrix/process/connections/responses.omg) holds a computed plain reply when the child's mailbox is full and retries delivery on later turns without re-running the operation, rechecking the ticket and clearing on reclaim. A child may keep two requests in flight: [responses.omg](../../../source/distribution/matrix/process/connections/responses.omg) keeps the first deferred and the second current so independent funding and rendering hit backpressure instead of failing the connection.
- [funding.omg](../../../source/distribution/matrix/process/children/launch/funding.omg): runs stock funding policy. Before launching from the realm, the matrix checks its own limits and sends FUND to its owner for any shortfall (the root has no owner). A child with descendant capacity can ask in turn up to its grant ceiling; the matrix covers it (asking its owner first if needed) and grows the child's launch in place, requesting extra slots if a retired sibling left slots out of reach. Each child request holds its ticket and reservation; local launches have a separate work item. Retired requesters cannot grow replacements. Accepted parent replies drain even after cancellation, keeping the upstream grant on this matrix without authorizing the cancelled launch. Setup and boot recovery still run synchronously.
- [stored.omg](../../../source/distribution/matrix/process/children/launch/stored.omg): resolves declarations, fits capacity, reserves, admits, and binds storage for owner RUN_OBJECT, startup jobs, and child launches, unwinding on failure. Setup keeps a synchronous wrapper. The owner can also issue RUN_OBJECT_UNBOUND to read the executable through its current source and publish the child with no storage binding. The fourth packet word must be zero. A later STORAGE_GRANT selects the child’s provider and scope. Both stored forms check the source incarnation before publication and use the same staged funding and cleanup.
- [owner_launch/owner_launch.omg](../../../source/distribution/matrix/process/children/owner_launch/owner_launch.omg): captures RUN_OBJECT's control ticket and staged limits once, reads with this matrix's storage rights, yields through funding and construction, and installs the storage binding locally without borrowing child identity or layout rights. Child launches and setup cannot take its work; other traffic continues. Full reply mailboxes keep the result without replaying construction, and failed construction holds the request through collection. Final resource releases still need review for blocking waits.
- [launch/launch.omg](../../../source/distribution/matrix/process/children/launch/launch.omg): captures a child LAUNCH's reply ticket, caller/storage incarnations, grant revision, target, and saved policy before yielding to read the executable via [reads.omg](../../../source/distribution/matrix/process/connections/storage/reads.omg) over the shared source exchange. Reads can finish during a synchronous drain while ownership stays with the launch continuation. [authority.omg](../../../source/distribution/matrix/process/children/launch/authority.omg) rechecks caller, grant, and unchanged policy before admission and frees late reader rights on cancel. [placement.omg](../../../source/distribution/matrix/process/children/launch/placement.omg) assigns ranks, places, and activates the child (or reclaims it on error); receipt queries see only the requester's launch. [resources.omg](../../../source/distribution/matrix/process/children/launch/resources.omg) builds the admission plan, retaining the sealed image while funding waits and rechecking permission before installing it. Construction yields with the binding snapshot and resource plan retained, rechecking caller and policy before observation and after publication, and binding/placing before dispatching the child. The login picker stays alive while loading and retires only after its replacement exists. [launch/handoff.omg](../../../source/distribution/matrix/process/children/launch/handoff.omg) manages that handoff across turns, keeping the replacement unserved until binding and placement finish; intentional picker retirement does not cancel the selection (target STOP or owner policy changes still do), and post-retirement failure queues bounded picker recovery. The [handoff lab](labs/matrix.md#login-handoff-observation-fixture) holds completion to verify owner progress, withheld services, and cancel recovery. Revoked construction polls shared retirement across turns while holding the bundle and reservation; a child that beat cancellation stays unserved while draining, and a rejected observation ends the matrix instead of faking cleanup. An independent retirement owns collection until done. Final bundle release and setup teardown still do synchronous work. [launch/completion.omg](../../../source/distribution/matrix/process/children/launch/completion.omg) handles final recovery and replies, holding placement/activation refusals through retirement and outbox backpressure without replying to a replacement listener; startup handshake failures also queue retirement and block publication. Any accepted owner change to target launch imports, images, ceilings, or placement permanently cancels the captured request (even if revoked and re-granted), while other targets stay unaffected. The [construction lab](labs/matrix.md#stock-matrix-construction-observation) holds observation to test owner/input progress, STOP, and import revoke/restore; normal startup passes a zero window to the same code.
- [workspace.omg](../../../source/distribution/matrix/process/children/arrangement/workspace.omg) owns the app catalogue and handles APP_ENTRY, SELECT_APP, APPLY_LAYOUT and CLOSE from placed chrome. Launch and retirement reflow the live panes when tiled. Single mode shows only the selected app. CLOSE consults the active app about loss before retirement. Outside a workspace, either of the first two children can ask to close the other.
- [browser](#files-and-named-documents-in-the-installed-matrix) handles the owner's Files binding, scoped program and document listing, sibling launch and approvals in the installed Matrix. Files and its editor receive separate grants bound to live instances.

### [realm/](../../../source/distribution/matrix/process/realm/build.omg)

Configuring the matrix from its realm.

- [jobs.omg](../../../source/distribution/matrix/process/realm/jobs.omg): runs realm setup jobs on a small State stack, one command per turn, so the matrix keeps answering owner and children between steps. Commands that start subjobs wait for their result. Setup yields while a new child's owner or broker handshake runs so a later blocking command cannot burn its deadline; the turn loop serves those connections and retires failures. Once placed by its parent, a nested matrix inspects its realm: a Matrix record configures a workspace, Login plus Users starts a picker, and anything else leaves setup to the owner. Owner CONFIGURE runs the config job (holding its reply, idempotent once configured). Later turns retry a failed picker or background within the policy budget armed by [recovery.omg](../../../source/distribution/matrix/process/children/lifecycle/recovery.omg).
- [configuration.omg](../../../source/distribution/matrix/process/realm/configuration.omg): decodes the saved record with the stock codec, resolves the launcher and optional Background, validates geometry and keys against this view, admits the launcher bound to the whole realm, sets workspace standing policy on app slots, places the launcher as the bottom bar on the top ranks, starts the background, flushes the scene, and grants layout, management, and recovery rights to the launcher. [background.omg](../../../source/distribution/matrix/process/realm/background.omg) and [picker.omg](../../../source/distribution/matrix/process/realm/picker.omg) run the same way: background gets presentation over the full view; picker gets Users and opens slot two for the selected user.

### [shared/](../../../source/distribution/matrix/process/shared/build.omg)

Shared state and console log lines.

- [state.omg](../../../source/distribution/matrix/process/shared/state.omg): the single `State` struct holding slot admissions, policies, funding, batches, storage, workspace instances, and realm setup progress.
- [report.omg](../../../source/distribution/matrix/process/shared/probes/report.omg): prints startup markers expected by the boot harness, retired child slots/exits, failed launch stages/codes, funding requests, child refusals, retired storage links, post-launch page/channel use, and post-reclaim charged pages, frames, and free launch slots in hex.

Run the [desktop and live recovery workloads](../../tools/boot/harness.md)
to test the boot session, user handoff, presentation and failure policy.

### Work that spans turns

Forwarded images and presentation batches resume across turns via [transfers/transfer.omg](../../../source/distribution/matrix/process/connections/transfers/transfer.omg). Images hold one sealed backing; [transaction.omg](../../../source/distribution/matrix/process/connections/transfers/transaction.omg) steps BEGIN, translated updates, and COMMIT (or ABORT on refusal). On commit, local scene state updates without kernel calls and replaced backings move to [retirement.omg](../../../source/distribution/matrix/process/connections/transfers/retirement.omg), releasing at most one handle per step while keeping the ticket and scene barrier held. Compact or stale rejections use the same cleanup, and shutdown drains any leftover backings. Individual memory-release syscalls and some release paths still block. Child ticket, child view, parent epoch, and transaction revision persist across waits. Input polling, service acquisition, storage, and owner HEALTH stay independent; scene mutations and child retirement wait behind publication, and failed handshakes keep their cleanup request. Layout, selection, retirement fallback, and child/owner launches all run as retained continuations; setup/shutdown and some final releases still wait. See TASKS_RUST.md for verified scope.

The root display uses [scene.omg](../../../source/distribution/matrix/process/connections/scene.omg) as its sole receiver. [The backing selector](../../../source/distribution/matrix/process/connections/transfers/backing.omg) translates child updates to the display or parent across turns; [Maintenance](../../../source/distribution/matrix/process/connections/transfers/maintenance.omg) keeps cursor updates and owed erasures inside the same scene barrier while hardware input queues independently. Layout changes enter [arrangement.omg](../../../source/distribution/matrix/process/children/arrangement/arrangement.omg) to preview, publish, and commit local grants while old geometry stays active; refused or invalidated proposals never grant new authority.

App selection starts at [workspace commands](../../../source/distribution/matrix/process/children/arrangement/workspace.omg) and resumes in [selection](../../../source/distribution/matrix/process/children/arrangement/selection.omg). It previews retained surfaces without changing visibility or input, publishes one transaction over the backing receiver, and then commits demand and focus. Requester ticket and both app bindings survive waits. Refusal aborts the staged scene; invalidation after commit restores the prior scene before dropping the barrier. Launch activation and retirement fallback share this transaction (fallback carries the collected task's internal origin without borrowing a chrome ticket, releasing the retirement barrier and close/STOP waiter on completion). Recovery must handle refusal, target STOP and slot reuse while the scene is held. Explicit configuration/refresh drains still block.

Owner control enters [program/commands.omg](../../../source/distribution/matrix/process/program/commands.omg). Valid STOP enters [program/stopping.omg](../../../source/distribution/matrix/process/program/stopping.omg), requests retirement, and replies after pending scenes finish and the child is reclaimed, keeping its ticket across collection and outbox backpressure. LOSS returns BUSY during selection, launch, and realm setup, but ordinary image and cursor draws do not block a read-only loss survey: [the loss survey](../../../source/distribution/matrix/process/children/forward/survey.omg) queries current children and verifies the task set did not change before reporting clean. Routed owner commands also run during drawing; actual close/reclaim waits behind the scene barrier. Expired questions settle before reading queued replies so a late clean reply never authorizes closing.

A forwarded timeout reports an unknown outcome rather than cancelling accepted work, and the control link keeps the pending exchange until its late reply drains. Nested selection with a held commit can time out STOP. Recovery requires eventual cancellation, scene restoration, reclamation, and a separate storage-binding reply on the same route.

Sparse control timing pairs each `Matrix control:` entry with a `Matrix t:` sample of monotonic and account-CPU microseconds. The leading stamp correlates one instance within a boot (not a process ID or permission token). Events 8 and 9 record SELECT_APP/CLOSE dispatch and scene queueing. Run `omega run --psi-work-budget 100000000 tools/boot/timing/serial/build.omg -- control SERIAL_LOG` to inspect question and queue intervals; logging perturbs execution, spans include other work by this matrix, and off-CPU time alone cannot show what it waited on.

## Files and named documents in the installed Matrix

[Source](../../../source/distribution/matrix/process/children/browser/)

The [Files role](../../spec/human_surface/compositor_and_seat.md#files-role)
belongs to one running app in this desktop. The owner provides
`Browser/Files` and `Browser/Folio` separately from the visible
program list in the installed template. Each nested Matrix resolves
its own objects. There is no in-session guest picker for replacements yet.

* Open **Apps** and click the folder or press **F**. The
  [broker](../../../source/distribution/matrix/process/children/browser/dispatch.omg) checks the placed chrome and its layout epoch.
  A repeat request selects the live instance. An ordinary launch of
  the same program gets no role.
* In **Applications**, select a program and press **Enter**. For example,
  type **folio** in the outer desktop to start an ordinary copy with its
  own private collection. The [launch workflow](../../../source/distribution/matrix/process/children/launch/launch.omg)
  reads the selected edition through the existing scoped binding, checks
  the requesting instance through placement and starts a sibling with
  its own grants. Files receives a result ticket. It cannot select or
  close other tasks, control layout or acquire their storage.
* In **Documents**, press **F3** for a folder or **F2** for a document.
  Type a name and press **Enter**. Check the relative path and approve
  creation in the bar. Use lowercase letters, digits and internal spaces.
  Press **Enter** on a folder to browse it. **Backspace** goes up when
  the filter is empty. The owner stores a named NTS1 record for a document.
* Select the document and press **Enter**. Review its name and **Edit in
  Folio** in the bar. Approving offers one copy of that edition to a fresh
  editor. Type and press **F1**, then review **Save** in the bar. The owner
  checks the path, storage binding, object and expected edition before publishing. A declined
  save keeps the draft in Folio. Close the shared editor before opening
  another document.

You can type immediately after opening Files or answering a document
prompt. The [bar](../../../source/distribution/applications/chooser/app/session/approval.omg)
returns its local input channel and layout epoch. The Matrix
[restores keyboard focus](../../../source/distribution/matrix/process/children/browser/focus.omg) only for the group still focused
on that bar and only to the active, visible Files or shared editor
instance. The bar supplies no target. A stale handoff leaves focus alone
and never repeats a document operation.

[Review](../../../source/distribution/matrix/process/children/browser/review.omg) binds each new question to the live requester and
its exact [request serial](documents.md#one-use-requests).
The bar alone may answer. The client can withdraw its own outstanding
question before redemption. An old answer cannot approve a retry. A new
request cannot replace the bytes awaiting approval. The editor receives only
Interaction with its [one-document session](../../../source/distribution/desktop/documents/edit.omg).
[Storage](../../../source/distribution/matrix/process/children/browser/storage.omg) keeps the backing handles in the owner. Closing
the editor clears that session. Closing Files revokes its listing and
launch grant. No later occupant of the slot gets a pending approval or
the prior process's grants.

### Where programs come from

The [directory](../../../source/distribution/matrix/process/children/browser/catalogue.omg) reads ordinary storage entries on each
list and again before accepting a request. It lists executable children
of the local realm followed by executable children of its optional
`Applications` folder. The [outer template](../../../source/distribution/profile.json)
seeds `Applications/Folio`. Its bytes match the editor at `Browser/Folio`
but its object and launch grants are independent. Add an executable
beside it with media type `application/x-executable` and a printable
name of up to 24 ASCII bytes. Refresh Files with **F1**. No edit to
the launcher or to a separate list of installed apps is required.

The [discovery policy](../../../source/distribution/matrix/service/requests/discovery.omg) follows
only a unique direct `Applications` or `Documents` folder with empty
media type. It skips private descendants of executables, including
programs named after these folders. Each Matrix uses its own realm.
An entry's name and media type make it a candidate. Launch uses the
listed object and revision through the owner's scoped storage connection.
A changed listing invalidates the selection. The selected image still
passes through normal admission.

Below `Documents` only entries with media type `inode/directory` are
traversed. An untyped child could contain private data. The owner scans
breadth first and returns each storage sheet before opening another.
Applications come first in the 48-entry limit. The guest allows one
shared editor at a time. An installation without the Files role binding
keeps the regular Apps grid.

The [review policy](../../../source/distribution/matrix/service/requests/documents.omg)
requires the complete relative path to fit the bar's 24 bytes, including
separators, and the resolver's eight components. Longer paths are skipped
in listings and refused on creation. The owner constructs these paths
from the listing. Each client supplies only a leaf and a selection from
the current snapshot. Changing the parent invalidates the selection.
Saving after closing Files uses the path recorded with the editor.
