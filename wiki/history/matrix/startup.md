# Startup and recovery

Historical implementation record. Use the [current architecture](../../architecture/repository_layout.md) for active paths.

## Local startup recovery

[Source](../../../source/distribution/matrix/service/children/startup/)

[main.omg](../../../source/distribution/matrix/service/children/startup/main.omg) manages the stock matrix's picker and background retry state. Start with `Startup`, `ChildRole`, and `Context`, then `child_retired` for failure handling. `take_picker` and `take_background` claim queued retries; `picker_started` counts attempts and selects the display mode. Functions return named `RetirementEffect`, `PickerAction`, and `PickerMode` values without touching native packets.

The picker gets two admission attempts total; once exhausted, the matrix returns failure so its owner can report the failed nested desktop (a fresh launch starts a new matrix). If a selected user fails—or admission fails after retiring the picker—the picker budget resets and opens in error mode.

A failed background gets one retry, spent before admission so repeat crashes cannot loop; an initial background failure during workspace configuration also queues that retry. Picker and background budgets stay independent so resetting one never refills the other. Clean exits and owner stops never trigger retries. Owner-managed login pickers leave all recovery to the owner: invalid root Login code returns a refusal to the desktop's recovery screen rather than queueing a local picker.

The [Rust coordinator](https://github.com/CathedralOS/Cathedral/blob/268912634f677b085a5c0dd3331142d3c4ccb66c/source-rs/distribution/matrix/service/children/startup/startup.rs) resolves realms, reads executables, and spawns children. Its [lifetime handler](https://github.com/CathedralOS/Cathedral/blob/268912634f677b085a5c0dd3331142d3c4ccb66c/source-rs/distribution/matrix/service/children/startup/lifetime.rs) supplies verified task exits and roles, waits for child control/loss work, and runs chosen actions after teardown while Rust keeps realm IDs, task handles, and grants. Selected-user admission fails only after checking remaining slots, and ancestors never inspect inner realms to pick replacements.

The [Omega bridge](../../../source/distribution/matrix/bridge/policy/startup.omg) maps these types for the [Rust native adapter](https://github.com/CathedralOS/Cathedral/blob/268912634f677b085a5c0dd3331142d3c4ccb66c/source-rs/distribution/matrix/policy/startup.rs) (5 opaque words; bridge op 10, event in word 1, facts in 2-7, state in 16-20). Events cover retirement, picker start, selection failure, initial background failure, and taking pending picker or background retries (busy checks keep queued work). This is temporary internal plumbing, not an app IPC contract.

Compiled tests verify all retirement combinations, owner/local splits, retry exhaustion, busy guards, and separate budgets. `nested_failures_test.py IMAGE` injects picker, selected-user, and background faults into copies of a fresh nested-desktop disk, checking exact retry counts, subtree reclamation, working inner chrome after background failure, and an intact unsaved outer Notes draft.

## Realm startup and setup

[Source](../../../source/distribution/matrix/service/children/startup/realm/)

Start at [main.omg](../../../source/distribution/matrix/service/children/startup/realm/main.omg): initialize one job, emit one host command, accept its matching completion once, and step into the matching workflow:

- [discovery.omg](../../../source/distribution/matrix/service/children/startup/realm/discovery.omg): refresh the inherited view, list the scoped realm, configure a workspace or start a picker, then enter startup recovery. A `Matrix` config beats `Login`/`Users` (both picker entries are required). An unplaced matrix exits the turn without marking startup done or spending recovery; missing realm rights leave setup to the owner, while other read failures propagate.
- [configuration.omg](../../../source/distribution/matrix/service/children/startup/realm/configuration.omg): read and check saved settings, admit the launcher, bind storage, set app policy, and place chrome before starting the optional background, publishing the scene, and granting chrome rights. Already-configured workspaces are idempotent even with running children; other occupied or storing states return BUSY.
- [picker.omg](../../../source/distribution/matrix/service/children/startup/realm/picker.omg): arm bounded recovery before reading the picker, admit it over Users, place it, set the selected user's saved grant, and notify (failures propagate to the enclosing matrix).
- [background.omg](../../../source/distribution/matrix/service/children/startup/realm/background.omg): read, admit, place, and record the background, stopping it on failed placement before returning the error.

A launcher that fails to acquire or bind storage is stopped. Failed launcher placement clears workspace/saved policy before stopping and resets the app surface range; neither cleanup grants chrome rights or reports success. Background failure during configuration is nonfatal: it arms the one-retry policy and lets configuration finish while keeping the refusal available for host diagnostics.

F5 stock matrices (including nested instances and local retries) run these sequences. [operations.omg](../../../source/distribution/matrix/service/children/startup/realm/operations.omg) defines `Setup`, jobs, ready/waiting phases, commands, outcomes, context, and completion facts (using named Matrix/Login/Users facts, not bitfields—internal host types, not a service API). State holds only sequencing, outcomes, and whether to reset surfaces; images, IDs, grants, and child records stay in Rust. Duplicate issues or mismatched completions cannot advance state. Only [native realm adapter](../../../source/distribution/matrix/bridge/policy/realm/main.omg) knows packet offsets, tags, status codes, and bitfields (same process as Rust, not an isolation boundary). Failed cleanup replaces any prior outcome with its own error.

In Rust, start at [startup/startup.rs](https://github.com/CathedralOS/Cathedral/blob/268912634f677b085a5c0dd3331142d3c4ccb66c/source-rs/distribution/matrix/service/children/startup/startup.rs) for discovery and [configuration/configuration.rs](https://github.com/CathedralOS/Cathedral/blob/268912634f677b085a5c0dd3331142d3c4ccb66c/source-rs/distribution/matrix/service/children/configuration/configuration.rs) for configuration, then `workspace.rs`, `background.rs`, `startup/picker.rs`, `configuration/objects.rs` (immutable reads and remembered bindings), and `layout.rs` (live layout); `mod.rs` is wiring only.

Host mechanism errors still abort the call as before, while known protocol refusals and local placement results route through Omega's cleanup steps. Startup remains synchronous, unrecoverable transport/kernel faults are not cleaned up here, and images stay host-owned through rollback.

[tests/realm.rs](https://github.com/CathedralOS/Cathedral/blob/268912634f677b085a5c0dd3331142d3c4ccb66c/source-rs/distribution/matrix/tests/realm.rs) tests ordering, canonical completion, realm-entry subsets, deferred startup, rollback, nonfatal background refusal, and fatal errors (guest status in `TASKS_RUST.md`). [Stock resource offers and profile ceilings](launch.md#stock-matrix-resource-offers), service matching, and live-layout planning also run in Omega; image decoding, grants, allocation, transport funding, and layout publication stay in Rust.

## Asynchronous launcher recovery

[Source](../../../source/distribution/matrix/service/children/recovery/)

[main.omg](../../../source/distribution/matrix/service/children/recovery/main.omg) manages `Recovery` state and `Phase`. Start at `next_work` for authority/vacancy checks and command selection, then follow `read_started`, `read_completed`, and `admission_finished`. `Command::Admit` carries its correlation ticket in its payload. Policy functions never touch native packet slots.

This policy decides whether the stock matrix waits, reads the launcher's stored executable, admits the image, or launches owner-supplied fallback code. A crashed initial launcher gets one automatic restart; a second crash switches to fallback. An authenticated fallback request grants one explicit retry without refilling the automatic budget. Clean exits, owner stops, and fallback crashes never restart.

Pending recovery waits behind upstream/storage and child-control work, and cancels if the parent grant or storage binding changes or the launcher slot fills. An explicit retry may retire its own fallback before reading. Replacing or revoking fallback code cancels saved recovery state (including queued retries); supplying initial fallback keeps the budget only while the launcher runs.

The [Rust adapter](https://github.com/CathedralOS/Cathedral/blob/268912634f677b085a5c0dd3331142d3c4ccb66c/source-rs/distribution/matrix/policy/recovery.rs) stores two opaque state words. Omega emits each read or admit command once and waits for its matching completion. Rust allocates a nonzero process-local monotonic ticket per read (shared across replacement launchers so old replies cannot match new work; exhaustion refuses new reads; tickets correlate work only and grant no access). The [recovery orchestrator](https://github.com/CathedralOS/Cathedral/blob/268912634f677b085a5c0dd3331142d3c4ccb66c/source-rs/distribution/matrix/service/children/recovery/recovery.rs) keeps the exact task, endpoint incarnation, saved placement, storage ID, and pending image; storage exchanges carry a typed caller-or-recovery origin so completions never land on the wrong launcher. The [completion handler](https://github.com/CathedralOS/Cathedral/blob/268912634f677b085a5c0dd3331142d3c4ccb66c/source-rs/distribution/matrix/service/children/recovery/completion.rs) passes read outcomes to Omega, retaining the sealed image only if accepted and freeing stale, duplicate, or cancelled attachments. Admission must match the held ticket and reports completion separately. Rust authenticates requests, runs async reads, restores only captured rights, and reclaims failed spawns while siblings keep running (restarting the launcher never restarts its matrix or recovers unsaved state).

Only [Omega bridge](../../../source/distribution/matrix/bridge/policy/recovery.omg) encodes host words (op 9: event in word 1, facts in 2-4, phase/ticket in 16-17, admit ticket in 24; events 0-3 init/retire/ready/step, 4-5 ticket/read done, 6-9 fallback done/retry/change fallback/retire done, 10 read unavailable, 11 admit done). No PID, endpoint, or capability crosses the bridge, and it is not a public IPC contract.

Cancellation keeps owner-command order: owner requests needing a busy storage stream wait ahead of recovery admission. Owner stop clears recovery even on `PEER_CLOSED`, and revocation clears saved state and images; Rust still drains the storage stream under normal timeouts so late replies cannot answer future calls. Input and drawing continue during async reads; admission and fallback still run synchronously.

Compiled tests check repeated retries, cancellation, authentication, stale/duplicate completions, wrong tickets, and ticket exhaustion. `python tools/boot-harness-rs/launcher_recovery_test.py IMAGE` runs seven live modes on copies of a one-user disk (recovery, clean exit, startup fault, owner stop, owner revoke, fallback clean exit, fallback fault), verifying intact sibling Notes drafts, exact retry caps, explicit retry, and cold boot. `python tools/boot-harness-rs/desktop_test.py --launcher-async recover --timeout 240` holds a real recovery read for 3 seconds (checking Notes input, draft save, and cold reopen) while `revoke` and `stop` variants send routed owner commands during the hold to block admission/fallback; these test hooks are absent from F5.

## Native realm-setup codec

[Source](../../../source/distribution/matrix/bridge/policy/realm/)

Start at [main.omg](../../../source/distribution/matrix/bridge/policy/realm/main.omg): decode opaque host state, dispatch begin/next/
completion to [realm policy](../../../source/distribution/matrix/service/children/startup/realm/main.omg),
then encode the updated state. [encoding.omg](../../../source/distribution/matrix/bridge/policy/realm/encoding.omg) owns native job and
command tags, ready/waiting representation and existing host status codes.

The adapter translates discovery details into named placement and realm-entry
facts. It does not decide whether to configure, start a picker or defer startup.
The service's setup state owns those choices and cleanup ordering; Rust retains
images, accepted connections, exact tasks, grants and the existing error paths.
