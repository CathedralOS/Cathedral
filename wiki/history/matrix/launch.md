# Launch and funding

Historical implementation record. Use the [current architecture](../../architecture/repository_layout.md) for active paths.

## Stored-program launch workflow

[Source](../../../source/distribution/matrix/service/children/launch/)

Start at [main.omg](../../../source/distribution/matrix/service/children/launch/main.omg): begin a launch, emit each command once, validate completions, or cancel. [operation.omg](../../../source/distribution/matrix/service/children/launch/operation.omg) defines the plan, ready/waiting state, and cleanup rules; [progress.omg](../../../source/distribution/matrix/service/children/launch/progress.omg) defines the success and rollback sequences. Ordinary F5 launches of Notes, Colors, user workspaces, and nested matrices run this workflow. Omega issues read, retire-picker, admit, bind-storage, place, activate, publish, and finish commands, skipping steps that do not apply (owner/headless launches skip placement, storage-free apps skip binding, desktop activation runs only in the stock desktop role). Failures reclaim any admitted task and schedule picker recovery if the old picker was retired.

Before the workflow runs, [admission.omg](../../../source/distribution/matrix/service/children/launch/admission.omg) picks the target
slot and refusal order from authenticated facts. An installed desktop
accepts a direct launch from its chrome or a broker-validated program
selection from its [Files instance](../../architecture/distribution/workspace.md#files-and-named-documents-in-the-installed-matrix).
The latter uses the [holder grant](../../../source/distribution/matrix/service/children/launch/files.omg) and a current directory
snapshot. A normal child cannot assert either privilege on the wire.
The desktop picks the first empty app slot (1..3). An owner-driven pair
picks the requester's other slot. Admission checks busy work, connection,
receipt and ticket capacity, arguments and saved storage rights in order.
A free slot with an active connection stays BUSY. [roles.omg](../../../source/distribution/matrix/service/children/launch/roles.omg)
distinguishes picker selection, placement and activation.

[imports.omg](../../../source/distribution/matrix/service/children/launch/imports.omg) picks the stock offer and legacy declaration, then calls the shared [Omega service matcher](../../architecture/platform/hosting.md#declared-services). Brokered programs may receive offered input production; positional programs receive only interaction and storage. Stock admission always requires interaction and never grants capture. [declaration codec](../../../source/distribution/matrix/bridge/policy/launch/declaration.omg) adapts raw bytes to the shared Omega decoder and publishes metadata only after full syntax checks. [image codec](../../../source/distribution/matrix/bridge/policy/launch/image.omg) adapts the Omega ELF scanner's bounded reads; the [Rust host](https://github.com/CathedralOS/Cathedral/blob/268912634f677b085a5c0dd3331142d3c4ccb66c/source-rs/distribution/matrix/policy/imports/imports.rs) supplies spans from the sealed image and owns mapping/unmapping without parsing ELF fields. Decoded profile/resource metadata feeds stock funding policy without granting resources by itself.

[The Rust entrance](https://github.com/CathedralOS/Cathedral/blob/268912634f677b085a5c0dd3331142d3c4ccb66c/source-rs/distribution/matrix/service/children/launch/launch.rs) executes these commands. Its siblings supply authenticated facts and hold saved grants/bindings (`request.rs`), resource steps (`steps.rs`), identity/cancellation/reply ownership (`custody.rs`), async storage binding (`binding.rs`), and visual completion/restoration (`scene.rs`); `mod.rs` is wiring only. The [Omega native codec](../../../source/distribution/matrix/bridge/policy/launch/main.omg) and its siblings encode routing, commands, waiting offsets, role flags, admission facts, imports, raw bytes, and image scans outside the service policy tree. Rust calls it through [policy/launch.rs](https://github.com/CathedralOS/Cathedral/blob/268912634f677b085a5c0dd3331142d3c4ccb66c/source-rs/distribution/matrix/policy/launch.rs) and [policy/admission.rs](https://github.com/CathedralOS/Cathedral/blob/268912634f677b085a5c0dd3331142d3c4ccb66c/source-rs/distribution/matrix/policy/admission.rs).

Each matrix assigns a non-reused operation ticket shared with launcher recovery. Every command runs once and completes only with matching ticket and command—duplicate, wrong-stage, or stale completions never advance state. Rust holds the authenticated request, exact caller task/connection identity, launch plan, and sealed image (never turned into Omega-granted authority). Cancellation drops the image; rollback reclaims only the task admitted by this launch. Completion never replies to, disconnects, or records a receipt for a replacement caller connection.

The host rechecks caller liveness, storage scope, and known parent storage identity before key steps. Intentional login-picker retirement is the exception: its accepted selection continues under matrix ownership. Any processed owner change to caller or target authority cancels pending work, including STOP on an already-empty target, while any in-flight storage exchange drains normally. Deferred owner requests run before admitting a ready image; during a visual transaction, observing an owner request marks cancellation before deferring its mutation (neither guarantees instant cancellation upon arrival). Task teardown failure is fatal to the matrix rather than reported clean; kernel subtree ownership is the final cleanup boundary. Recoverable refusals leave siblings running.

The private bridge uses operation 11 (events 0..3 init, emit, complete, cancel; state words 16..21 hold phase, ticket, roles, error, and task/picker cleanup flags; facts 2..5 hold ticket/command/status and storage flag). Admission/role events 5..8 pass local names and observations only—never endpoints, task IDs, objects, or grants. This bridge is internal plumbing, not an app ABI.

Program reads and storage binding now yield to the service loop. The [storage binding exchange](https://github.com/CathedralOS/Cathedral/blob/268912634f677b085a5c0dd3331142d3c4ccb66c/source-rs/distribution/matrix/service/parent/storage/binding.rs) owns the storage reply stream until completion or retirement, holding refresh results without granting authority until queued owner updates run and the launch rechecks task, caller, and scope. Completions stay held only while Omega expects that ticket and command (event 4).

Requests from the newly admitted child wait until publication or rollback so its startup broker never sees a half-built environment. Loss surveys return BUSY throughout the pending launch (including between reply arrival and grant commit). Other apps keep receiving input and drawing on the interaction stream during storage waits; during staged visual transactions, input keeps running while visual commits serialize. Ready owner updates still run ahead of held launch work. Stale queued requests, attachments, and replacement disconnects are discarded rather than applied to reused slots. Revoking local storage or reclaiming a task no longer triggers an upstream refresh; later forwarded operations still verify their stamped binding.

The binding deadline stays 100 ticks. Malformed replies, channel errors, or timeouts retire the untagged storage stream so late replies cannot answer future calls. Separate storage failure keeps input and running processes alive while marking storage unavailable (unsaved drafts are not persisted); legacy single-stream fixtures still treat failure as fatal. Manual owner grants, recovery, and startup helpers still use the synchronous path.

Activation yields via [scene/scene.rs](https://github.com/CathedralOS/Cathedral/blob/268912634f677b085a5c0dd3331142d3c4ccb66c/source-rs/distribution/matrix/service/parent/scene/scene.rs), building bounded clipped packets without altering live visibility, demand, input routes, or child content. Cached image readers stay owned by the matrix while the transaction holds scene control. Begin, updates, commit, and abort each yield using the shared tagged reply dispatcher. The launch rechecks ownership before COMMIT, and only an accepted commit updates local selection, visibility, and management target. Unknown transport results or failed aborts fail closed; late replies keep the exchange open.

Observed owner mutations cancel pending scenes while waiting for scene ownership. Before COMMIT, cancellation aborts the staged scene. After COMMIT is sent, rollback restores the prior scene (if that exact previous task still sits in its slot and the owner did not switch elsewhere) before reclaiming the admitted task—handling an owner-stopped task without touching a replacement. Cancellation noticed at completion never updates local selection or input routes first. Restoration failure is fatal; compensation can briefly display the accepted scene before restoring.

Publication is now local: because child requests stay held until Finish, the child has no drawn surfaces to flush. Publication notifies siblings and updates login state; Finish unblocks startup and returns the launch receipt. Kernel admission, task retirement/reclamation, lifecycle fallback selection, launch compensation, and some startup/recovery helpers still run synchronously. Chrome switching and restoration follow the [Omega workspace workflow](workspace.md#stock-workspace-selection-and-windows) via [selection.rs](https://github.com/CathedralOS/Cathedral/blob/268912634f677b085a5c0dd3331142d3c4ccb66c/source-rs/distribution/matrix/service/children/workspace/selection.rs). This does not claim concurrent pixel commits or a fully nonblocking matrix.

### Verification

Rust host tests run compiled Omega across all role/storage combinations, wrong/duplicate completions, replacement tickets, cancellation, and per-stage failures, checking rollback and picker recovery. Admission tests cover occupied app subsets, owner pairs, refusal order, withheld imports, roles, and root-picker detection.

`python tools/boot-harness-rs/desktop_test.py --launch-async MODE --timeout 240` runs the full F5 nested desktop in modes `complete`, `revoke`, `stop`, `bind`, and `place`. A 3-second read gate confirms sibling Notes still accepts input; routed owner revoke or launcher stop blocks admission; `bind` and `place` inject post-spawn failures and require clean reclaim before same-slot retry. Every mode protects, saves, cold-reopens the draft, and tears down the nested tree. These test hooks are absent from normal F5.

`python tools/boot-harness-rs/desktop_test.py --binding-async MODE --timeout 240` tests `complete`, `revoke`, `stop`, and `timeout` on fresh and cold nested desktops. Notes must visibly take a key before the gate releases; owner cancellation blocks grant commit and publication, reclaims the task, and keeps the draft (allowing retry after revoke). `timeout` drops one real reply to exercise the empty-channel deadline and stream retirement, keeps the draft and close check, discards for cleanup, and verifies cold reopen stays empty (no automatic reconnect or save after retirement).

`python tools/boot-harness-rs/desktop_test.py --scene-async MODE --timeout 120` tests `complete`, `revoke`, `stop`, `failure`, `late-revoke`, and `late-stop-target` on fresh and cold nested desktops. A 3-second post-staging gate proves input reaches the matrix (Notes keeps it even if its synchronous paint waits). Cancellation/failure aborts without publishing, reclaims the task, keeps the draft, and permits same-slot retry when the launcher survives; LOSS returns BUSY promptly. The two late modes hold an accepted commit reply to verify restoration after revocation or owner stop of the admitted task. All modes check close protection, save/cold reopen, and subtree cleanup; none of these hooks exist in normal F5.

## Stock matrix resource offers

[Source](../../../source/distribution/matrix/service/children/launch/resources/)

Start at [main.omg](../../../source/distribution/matrix/service/children/launch/resources/main.omg) to fit a program's declaration to its owner's offer. Policy functions take named capacities, optional declarations, and admission outcomes—never raw native packets. Ordinary F5 matrices (including nested copies) run this policy as distribution defaults, not a platform-wide rule or authority to exceed kernel caps.

[recipes.omg](../../../source/distribution/matrix/service/children/launch/resources/recipes.omg) defines stock offers for the launcher, picker, background, workspace apps, and selected user. Configuration sets launcher/app page caps and app surfaces. The picker gets host-sized backing and reserves six surfaces for itself before offering the rest to the chosen user. The background gets interaction only, with no storage offer. CPU zero keeps the inherited ceiling.

[funding.omg](../../../source/distribution/matrix/service/children/launch/resources/funding.omg) computes stock funding: what admitting a child costs the funder (child limits and slots plus owner-control, interaction, storage, and producer links), the shortfall to request from the parent (keeping 512 reader pages whenever lending any, enough for a max-size object), and the growth ceiling for a child with descendant capacity—up to 7680 private pages, 15360 reader pages, 1664 channels, 192 slots, and 51200 frames, or its initial grant if larger. Because grants count cumulative funding, the ceiling caps a session of nested launches while kernel per-account caps bound active holdings. The standalone Omega matrix calls this directly; the Rust host still runs its own copy.

[main.omg](../../../source/distribution/matrix/service/children/launch/resources/main.omg) bounds realm program requests:

- An explicit profile must fit private pages, reader pages, channels, and descendants; excess is refused rather than silently shrunk. Surface requests stay separate.
- Unprofiled desktop apps receive bounded defaults (more pages if declaring descendants), always capped by the owner's offer. Other roles keep offered pages, and omitted resource fields keep offered channels and descendants.
- [Surface admission](../../../source/distribution/matrix/service/children/launch/resources/surfaces.omg) rejects requests above the cap. A descendant host prefers spare surfaces left after chrome and background (unprofiled hosts cap that preference at 16); leaves request only their minimum. A preference below minimum yields an empty range rather than exceeding backing.

The Rust [resource adapter](https://github.com/CathedralOS/Cathedral/blob/268912634f677b085a5c0dd3331142d3c4ccb66c/source-rs/distribution/matrix/policy/resources.rs) calls Omega through the [private native codec](../../../source/distribution/matrix/bridge/policy/resources.omg), which alone owns operation codes, packet offsets, and error numbers. [Realm setup](startup.md#realm-startup-and-setup) applies role offers, and [children/admission.rs](https://github.com/CathedralOS/Cathedral/blob/268912634f677b085a5c0dd3331142d3c4ccb66c/source-rs/distribution/matrix/service/children/admission.rs) feeds decoded profile facts while still handling one-shot funding, transport overhead, arithmetic checks, preferred-to-minimum surface allocation, kernel reservations, and rollback. Failed Omega decisions return before any kernel step; images, slots, reservations, and capabilities stay in Rust.

Legacy catalogue launches and image/transport funding remain in Rust. This packet is temporary plumbing, not an app manifest or IPC contract.

[Service matching](../../../source/distribution/matrix/service/children/launch/imports.omg), [live-layout planning](../../../source/distribution/matrix/service/children/configuration/main.omg), bounded image scanning, and declaration decoding also run in Omega; byte mapping and layout publication remain in Rust.

[Compiled tests](https://github.com/CathedralOS/Cathedral/blob/268912634f677b085a5c0dd3331142d3c4ccb66c/source-rs/distribution/matrix/tests/resources.rs) verify role limits, picker capacity, strict profile refusals, defaults, owner ceilings, and surface bounds. See `TASKS_RUST.md` for full host and guest test status.

## Native launch codec

[Source](../../../source/distribution/matrix/bridge/policy/launch/)

Start at [main.omg](../../../source/distribution/matrix/bridge/policy/launch/main.omg). It routes the Rust host's private operations to
[the launch workflow](../../../source/distribution/matrix/service/children/launch/main.omg), role selection,
[admission encoding](../../../source/distribution/matrix/bridge/policy/launch/admission.omg) and [import encoding](../../../source/distribution/matrix/bridge/policy/launch/imports.omg).
It translates opaque workflow storage, command numbers and role flags; the
service policy uses named state and outcomes.

[declaration.omg](../../../source/distribution/matrix/bridge/policy/launch/declaration.omg) unpacks native words for the platform record
decoder and publishes only a fully validated declaration. [image.omg](../../../source/distribution/matrix/bridge/policy/launch/image.omg)
encodes the common scanner's state and bounded read requests. Both call
[platform contracts](../../architecture/platform/hosting.md#declared-services)
directly. The bridge imports that package explicitly; protocols never import the
stock matrix or this bridge.

The service owns target/refusal order and stock service offers. Rust owns exact
caller, task and grant identity, the sealed mapping, requested byte spans,
pending replies and resource allocation. This packet is temporary same-process
plumbing for that host, not a public service protocol or an authorization boundary.

The compiled matrix tests exercise this route through the unchanged Rust adapters.
See [launch verification](#verification)
for the ordinary desktop, cancellation and rollback fixtures.
