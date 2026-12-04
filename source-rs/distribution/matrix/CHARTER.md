# Cathedral's stock matrix program

This binary belongs to the replaceable distribution. Its child control router, saved
`Matrix` desktop layout, launcher/app roles, and recovery rules are not required on
other matrix programs. The [desktop extension contract](contracts/matrix.rs) defines
those wire messages and config bytes without changing existing packets or saved data.

The [platform matrix library](../../platform/libraries/matrix/README.md) provides
reusable narrowing, input routing, surface budgets, storage scopes, and task-management
tables. Callers choose child capacity and layout; the library never loads desktop config
or picks launchers. This binary instantiates it with five children (chrome, three apps,
background) and keeps its IPC service loop and forwarding adapters here (there is not yet
a separate general-purpose matrix server runtime).

A matrix receives an environment grant and hands narrower environments to its children.
The same [world](../../platform/libraries/matrix/world/world.rs) runs at every level
without branching on depth or global task IDs; the distribution supplies layout and
supervision policy.

Start at [main.rs](main.rs) (startup mode), then [service entrance](service/service.rs):
consume parent invalidations, wake affected children, track disconnects, dispatch owner
or child requests, and reply. [parent entrance](service/parent/parent.rs) adapts either a
root grant or an upstream matrix stream into one `Grant`.
[requests entrance](service/requests/requests.rs) verifies owner, source, and child
requests; [owner.rs](service/requests/owner.rs) updates local layout;
[source.rs](service/requests/source.rs) splits a source stream into keyboard and pointer
channels in one focus group. [children entrance](service/children/children.rs) handles
admission, pending control replies, and teardown.
[control.rs](service/children/control/control.rs) sequences owner requests, loss surveys,
timeouts, and late replies; [link.rs](service/children/control/link.rs) handles yielding
shared setup and transport ownership (brokered children use shared control; positional
lab children keep the copied adapter). [lifecycle.rs](service/children/lifecycle.rs)
collects exit outcomes; [recovery.rs](service/children/recovery/recovery.rs) reloads crashed
launchers; [fallback.rs](service/children/recovery/fallback.rs) launches supplied
recovery code. [world entrance](../../platform/libraries/matrix/world/world.rs) handles
grant changes and child dispatch, descending into
[children.rs](../../platform/libraries/matrix/world/children/children.rs) for views,
epochs, and queues and [input.rs](../../platform/libraries/matrix/world/input/input.rs)
for focus, capture, and key masks.

## Child boundary

The [matrix lifetime contract](../../../wiki/spec/execution/components_and_matrices.md#matrix-failure-and-subtree-lifetime)
tears down the entire owned subtree whenever a matrix exits or crashes. Recovery starts
fresh instances rather than adopting orphans; this holds beyond stock policy.

The [shared protocol](../../platform/contracts/matrix.rs) accepts `VIEW`, `NEXT`, and
clipped `PAINT`/`ERASE` on child endpoints, verified strictly by the accepted IPC
endpoint. Children pass no task, world, ancestor, or sibling IDs and learn only their own
size, allowed keys, local revision, and input—never parent offset, ancestor size, depth,
sibling count, global cursor, or owner APIs. Unknown/owner calls and extra fields get the
same empty `DENIED` reply.

Each child has its own revision counter unaffected by parent moves or sibling changes.
Capture keeps delivering with coordinates clamped to the child's viewport (cancel sends
zeros). Keys intersect the upstream mask. Changing group selection cancels queued keys
and drops held-key transfer while keeping pointer capture intact. Each child has four
16-event queues plus a reserved keyboard-cancel slot, preserving cross-channel order
within one group and draining groups fairly. Overflow cancels only that stream across its
recipients, leaving other streams and uninvolved children alone. Channel and group IDs
are local to the child's binding and grant no injection rights.

[Registration](../../platform/libraries/matrix/world/input/registration.rs) is
owner-only. Local and inherited channels have separate namespaces; retiring channel slots
stay reserved until every recipient drains the boundary or loses its binding, while
groups retire separately so channel replacement keeps selection. The
[recursive fixture](../desktop/scenario/registration.rs) tests repeated lifetimes and
denies registration to ordinary children.
[Producer grants](../../platform/libraries/matrix/world/input/producer.rs) reserve a
channel quota for an authenticated child with separate click-to-focus rights and
disconnect retirement, using grant-local ordinals and revealing only the authorized input
extent. The stock root reserves its fixed source channels first; nested hosts use
[parent input adapter](service/parent/input.rs) to negotiate a lower incoming ceiling
before reserving local producers (retained names can refuse shrinking; retirement
restores upstream headroom). The
[recursive fixture](../desktop/scenario/input_capacity.rs) tests local and inherited
producers together, overflow refusal, and restored capacity; manifest acquisition and a
visible producer app are separate work. Stock and Split pause upstream polling while
descendant retirement drains while serving local requests, which can delay upstream input
behind a slow recipient rather than isolating latency.

Children get coalesced wake hints on a separate handle. The service starts at most one
tagged upstream snapshot per turn via [polling.rs](service/parent/polling.rs) and keeps
serving local work. `POLL_TAGGED` binds each reply to a non-reused connection-local ID so
unmatched replies never mutate views or input. Polling and publication each hold the
interaction stream until replied; other children read the cached snapshot while dependent
mutations queue in bounded per-stream slots. Storage uses its own stream, and completed
code reads wait for interaction ownership before admission (older two-endpoint fixtures
refresh synchronously). Hints reveal no state, parent disconnect stops the service, and
parent loss or rebinding clears child layout until explicitly regranted. Old revisions
cannot read events from a new binding—revisions are connection-scoped, not transferable
rights, and clients drop them on restart.

Interaction deadlines flag lateness without proving process death. Late snapshots keep
the prior view, focus, and input order while awaiting that reply (lateness alone never
drops input, unlike upstream cancel or overflow). Late
[publication](service/parent/presentation.rs) keeps its transaction and readers without
retrying, and expired diagnostic deadlines leave the wait set to avoid timer spin. Other
interaction calls (uploads, startup) still use the runtime's
[serialized exchange](../../platform/libraries/user-runtime/matrix/upstream/upstream.rs),
so a silent provider can block those synchronous calls; this is neither general async RPC
nor auto-reconnect. Bad replies and transport closure fail closed, and storage keeps its
own deadlines and uncertain-write rules.

Local HEALTH answers during async waits. Read-only LOSS surveys run over child control
links during upstream polls, deferring only behind publication or pending admission, and
clean close replies wait until teardown can publish erasures so polling never implies
unsaved work or eats snapshot replies. Owner requests sent to children run FIFO: an
unanswered call is counted and its late reply skipped so a slow child costs a timeout
rather than its life; at the limit, probes pause until late replies drain. A broken
control link never proves exit or authorizes data loss—owners can explicitly stop it.

## Delegated task management

Owners can grant a live child management over the other local slot via `MANAGEMENT_GRANT`
(bound to the caller's connection instance in
[management.rs](../../platform/libraries/matrix/world/management.rs)). `MANAGED_TASK`
reports only whether that slot holds a task and returns an endpoint-local ticket for that
exact task; `TERMINATE_TASK` checks the ticket against the private kernel child handle
before [collecting it](service/children/management.rs), skipping LOSS because the manager
already holds discard authority. Managers cannot self-grant, pick other slots, learn
PIDs, or reuse old confirmations on replacements. Revocation, regrant, disconnect, target
exit, and owner REVOKE/BIND invalidate grants and tickets.

Stock `CONFIGURE` grants its launcher both app-slot management and layout control; local
launcher recovery grants fresh authority to the replacement (even over an existing app)
unless an explicit owner change canceled auto-recovery. No config schema or kernel ABI
changes. [Confirmation controls](../applications/chooser/session/management/management.rs)
show the loss warning and default to Cancel; the platform does not verify human clicks or
provide a protected escape screen. Active storage, publication, and loss surveys finish
before a stop runs (BUSY asks for a retry). Ordinary CLOSE still requires a clean LOSS,
and a launch receipt grants no management rights. While storage is busy, sibling close
replies wait unpolled with their deadline paused so only the sibling's own silence trips
timeout.

## Configured launcher recovery

Successful stock `CONFIGURE` arms one automatic restart for its launcher on crash or
nonzero exit (clean exit and owner STOP do not restart). The matrix collects the task,
frees surfaces and funding, re-reads the binary asynchronously from its existing realm
object ID, and launches a replacement with fresh endpoints, storage, layout, and
management rights (no old launch receipt transfers).

Recovery snapshots current layout instead of re-reading config, keeping the sibling app's
task, surfaces, epoch, focus, and draft intact. Ancestor display/storage changes, owner
policy edits, or another slot occupant cancel recovery. Deferred events drain before
restart, and the retry is consumed even if load fails. An owner's first nonzero
`LAUNCHER_FALLBACK` (before or after CONFIGURE) keeps existing retries; changing,
revoking, or installing during pending recovery cancels saved state. Once retries run
out, the supplied fallback binary runs in the launcher's view and budget with local
interaction, a control link, and a single-use `RETRY_LAUNCHER` request bound to its
exact task/connection—no storage, layout, management, extra images, or child slots (and
its boot-template code grant cannot reserve if zero child slots remain). The fallback
chooses when to send the request; the provider authenticates its endpoint, not a human
click.

Fallback requests acknowledge before teardown and trigger one async reload using the
saved realm and layout (never adding another automatic retry). Another failure can show a
fresh fallback; fallback exit/crash and owner STOP/revocation never trigger retries, and
ancestor changes clear saved state. Recovery still depends on a live matrix, input, and
storage—not the platform's future protected global escape screen.

`LAUNCH_IMAGES` explicitly authorizes an owner's existing code grants for future
store-based launches in one slot (default none). F5 lends the user matrix the boot
recovery binary and selects it as fallback; neither ordinary apps nor the fallback
inherit the matrix's code catalogue, and the platform never picks binaries or UI text.
[launcher_recovery_test.py](../../../tools/boot-harness-rs/launcher_recovery_test.py)
tests faults, manual retries, fallback failure/exit, clean exit, owner STOP, and storage
revocation while checking drafts, layout, input, saves, and cold reboot.

## Limits of this milestone

[Storage delegation](../../platform/libraries/matrix/world/storage/README.md) passes
private object roots through the matrix chain independently of display grants, forwarding
sealed attachments both ways with exclusive whole-source assignment and revision checks.
Follow the
[demand-driven storage rule](../../../wiki/spec/execution/components_and_matrices.md#storage-access-is-demand-driven):
never issue parent HEADs through a child's binding at launch/grant time just to warm
proofs—proofs follow real child calls, and parents use their own binding.

The visible desktop launches children with separate interaction and catalog pairs plus a
wake right via [shared admission](../../platform/libraries/user-runtime/matrix/admission/admission.rs).
Brokered apps get a wait-only wake through [Services](../../platform/libraries/user-runtime/services/services.rs);
stock matrices use a two-call window on the same broker before moving it into their
input/presentation dispatcher; positional fixtures keep the
[runtime bundle](../../platform/libraries/user-runtime/matrix/matrix.rs) with a copied
wake. Child storage forwarding yields without tying up interaction, and the matrix yields
right after forwarding or replying so the woken next hop runs promptly instead of waiting
out the scheduler turn. Root provider loss retires affected storage bindings; separate
parent catalog loss retires only catalog rights, while legacy shared parent loss stops
the matrix. Revocation or exit aborts staged work and requires fresh grants.

Presentation follows [the bounded batch policy](../../platform/libraries/matrix/world/presentation/presentation.rs),
[authenticated requests](service/requests/presentation.rs), and
[upstream publication](service/parent/presentation.rs). `PRESENT_BEGIN` stages up to 40
distinct existing surfaces (including sealed images) and `PRESENT_COMMIT` publishes the
clipped batch recursively. Any stage error poisons the batch until abort; abort, binding
loss, or exit drops staged readers; the last successful revision can retry within the
same connection and view epoch. `PRESENT_RECTS` sends one or two rectangle updates in one
atomic packet per hop using the same revision history. Publication yields to the service
loop while holding one deferred slot per stream and keeping geometry fixed until done
(see [publication scheduling](../../platform/libraries/matrix/world/surface/README.md#publication-scheduling)).
Surface creation stays outside transactions, owner placement still replays individually,
and completion means logical scene commit (not vblank or tear-free scanout). Transport
timeouts exit the matrix and retries never cross provider exit.

The headless fixture uses two child slots and five navigation keys; stock desktop uses
five slots and a broader key set, with bounded queues and extents up to 4096. The
[distribution fixture](../desktop/README.md) runs two identical matrix binaries with
separate state using launch loans and dynamic parent endpoints; owner commands stay
private. Idle clients wake via hints. Upstream refresh, owner storage grant/revoke, and
non-transactional surface calls remain synchronous; quiet servers keep a maintenance wake
for legacy links with no latency guarantee.

The visible matrix desktop uses this provider for lifecycle, clipping, pointer routing,
and focus, with root adapters wired to the compositor and physical input. It retains
rectangles and sealed bitmaps in bounded stacking ranges, persists colors via delegated
catalogs, and replays scenes across moves without app repaints (revocation and reconnect
clear state). Rich scenes, audio, and trusted-path UI remain unintegrated, with the older
visual session kept as a separate regression test.

Locality tests compare protocol observations—they do not prove full noninterference. IPC,
task, clock, link, and region handles resolve locally and map in local slots, but global
clocks and shared CPUs remain. IPC storage uses backed launch-account reservations with
conserving idle subdivision (no active transfer yet). CPU turns follow the launch tree
and measured burst/refill caps gate every ancestor across restarts (owner caps with
periodic-timer overrun, not priority, capacity reservations, or deadline guarantees).
Remaining timing paths still need a confinement audit.

Text setups grant letters, digits, Space, Backspace, and function keys via the same
intersection/focus rules. `POLL` reserves bits 56+ for surface budgets outside the key
mask. `RUN_PAGES` accepts the kernel page cap while requiring conserved funding.
Root-only `STORAGE_STATUS` reports retired provider streams without reconnecting them so
distribution supervision can react.

## Desktop roles and instances

[Configuration](service/children/configuration/configuration.rs) loads chrome from
`Matrix.launcher` and background from realm-local `Background`—both replaceable
installed binaries. Background gets one bottom surface and no keys, storage, channel
budget, or descendants, seeing pointer events only in uncovered background area. Chrome
gets top surfaces, layout control, and app management. Upgrades keep customized binaries;
the UI does not yet let users pick roles.

[Workspace](service/children/workspace/workspace.rs) verifies chrome before listing or
selecting instances with monotonic local tickets retired on exit (ordinary apps cannot
list siblings). [Launch](service/children/launch/launch.rs) picks a free app slot and
reads code through the caller's realm. [Lifecycle](service/children/lifecycle.rs) checks
LOSS before chrome-requested close, cleans up the exact subtree, and picks a surviving
app.

Switching hides sibling surfaces and input without altering local geometry, process
state, or grants—hidden updates clip to zero upstream and selecting replays the retained
scene. This is distribution tab-switching over owner visibility, not process suspension,
storage cloning, or a universal window manager. Multiple instances of one app share its
realm with independent drafts and revision checks.

The [multiple-instance contract](../../../wiki/spec/execution/components_and_matrices.md#multiple-instances-over-one-realm)
allows this for matrices too (exclusive claims are not yet built, and launch never clones
realms implicitly). The [accepted coordination service](../../../wiki/spec/communication/ipc.md)
defines app-controlled introductions with executable, path, and secret checks—required
for the shipped default matrix, not yet built here alongside protocol-controlled shared
buffers.

[Selection](service/children/workspace/selection.rs) holds the chrome request and exact
task IDs while yielding through begin/update/commit, keeping old visibility and input
live until commit succeeds and rechecking caller and task IDs before commit and on
completion. Owner mutations or disconnects cancel selection, aborting staged batches or
running a yielding restore transaction if commit already won (failed restore is fatal;
neither stops an app itself). Owner mutations wait until visual ownership ends, LOSS
returns BUSY throughout, and lifecycle fallback still uses the synchronous helper.

`desktop_test.py --selection-async MODE --timeout 120` tests `complete`, `failure`,
`stop`, and `late-stop` on nested desktops (fresh and cold) with a 3-second visual gate
requiring new input to arrive and save before release, checking preserved drafts,
restoration, repeated switches, dirty close, and subtree cleanup (absent from normal F5).
Apps blocked in draw calls still consume queued input only afterward.

Desktop policy fits three apps subject to subtree funding (Split uses more task/channel
slots than a leaf). Owner control routes use three bits per hop (five children), so
recompile control clients together; the unconfigured two-child lab remains.

Hosted matrices inspect their realm in [startup](service/children/startup/startup.rs):
`Matrix` starts a workspace, `Login` beside `Users` starts a desktop picker, and neither
waits for owner commands. Picking a user retires the picker and widens the user's surface
budget before its first paint so that user runs normal `CONFIGURE` (the root adapter
orders slot-0 pickers the same way while keeping picker recovery). Explicit owner
CONFIGURE works whether or not the matrix already self-configured. Adapter choice depends
strictly on endpoints (realm selects policy, never rights), and launched binaries get
their object ID above a role byte as a non-authoritative launch argument.

Desktop apps can request required funding via `CTHIMP05`; insufficient offers fail before
spawn and release tentative geometry. App switching batches old and new surfaces via
[scene publication](service/parent/scene/scene.rs) without making startup, layout edits,
or teardown single atomic scene transactions.

## Owner-mediated funding

[Admission](service/children/admission.rs) checks imports, placement, and local budgets
before creating a code grant. [Funding](service/children/funding.rs) requests only the
shortfall over the parent's interaction stream; the parent authenticates the child,
checks its cap, asks its own parent if needed, and calls the kernel's atomic
five-resource growth syscall without exposing ancestor or sibling budgets (leaves with no
growth policy fail).

Stock policy lets descendant-capable apps grow to at least 960 private pages, 3584 reader
pages, 168 channels, 24 descendants, and 6400 physical frames (or their initial grant)—
finite distro defaults that never grow the global pool. Growth stays with the child until
subtree close; if a downstream refusal occurs after an ancestor transfer, that capacity
stays reusable at the intermediate owner rather than rolling back across hops. Transport
failure retires the upstream stream to avoid stale acks.

Nested declares at least 32 surfaces, and admission lends up to 24 extra spare ranks
within the ceiling (leaving eight for chrome and background); surfaces stay disjoint and
outside live funding. Forwarding owners keep 256 reader pages of headroom for code reads.
The picker retires before workspace reservation so the workspace reuses its process
account and gets full viewport allowance before its first view; admission failure
restarts the picker. This supports three Nested desktops beneath the outer desktop with a
leaf at the bottom (use a fresh outer user for current code at every depth).

Failed user startup restores the picker with CANNOT OPEN. Picker startup gets one
automatic retry before exiting Nested so the outer taskbar can relaunch; failed
background gets one local retry then stays absent while chrome and apps keep working.
This same logic runs at every depth without ancestors inspecting local realms.

`--trace-storage` logs five-tuple `funding-shortfall`, `funding-granted`, and
`funding-policy-refused` samples (private/readers/channels/slots/frames), with separate
tags for surface and app-slot refusals and the same NO ROOM UI. This is not a resource
UI, live withdrawal, CPU renegotiation, or surface relocation.

## Lifecycle transport

Control setup never stalls the matrix while a child may need upstream service. One owner
request can wait unpublished during setup (expiring cleanly), while a published request
keeps its ID and blocks new probes until its late reply drains so old replies never
answer new loss surveys (copied fixtures keep their eight-entry FIFO bound). Setup or
stream errors never authorize discarding work—only a kernel exit outcome proves death.

Close replies wait while upstream teardown is busy with bounded grace on resume, while
setup keeps progressing. Wait sets include reply notifications and attachment deadlines,
and control resources free before returning admission reservations. Authorized stops
cancel and wait for the exact task before removing bindings or pausing for upstream
erasures so children never run against half-removed services (retained visual readers
stay charged until released). Stock receivers accept shared owner control too; boot root
control and provider supervision still use copied packets.

Stock keeps 40-channel desktop and 24-channel workspace starting grants, growing on
demand instead of reserving every descendant upfront. Chrome gets three notifications and
four reader pages; Background gets two notifications and five private / two reader pages.
Admission reserves another writer, reader, and notification for each brokered child's
owner control before lending its grant—explicit budgets, not manifest exemptions.

Four-level desktops also need a larger finite global pool: 256 channel/notification
objects (up from 192) with a 252 per-account ceiling (up from 188). F5 funds root with
224 (was 180) and the outer user with 208 (was 168), matching the descendant growth cap;
kernel overcommit checks remain the source of truth, and host tests fill the full arena
without making latency claims.

Remaining receiver gap: generic multi-client Server still bubbles owner-link failure to
stock/Split's main loop, which can exit the matrix and its subtree. Outgoing correlation
and leaf OwnerControl isolation do not prove matrix survival here—explicit inbound control
retirement while keeping other services alive is the next fault-isolation step.
