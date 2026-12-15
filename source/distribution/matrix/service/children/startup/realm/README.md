# Realm startup and setup

For live task state and IPC follow the [Matrix process](../../../../process/README.md).
The Rust integration and tests described below are historical port records.

Start at [main.omg](main.omg): initialize one job, emit one host command, accept its matching completion once, and step into the matching workflow:

- [discovery.omg](discovery.omg): refresh the inherited view, list the scoped realm, configure a workspace or start a picker, then enter startup recovery. A `Matrix` config beats `Login`/`Users` (both picker entries are required). An unplaced matrix exits the turn without marking startup done or spending recovery; missing realm rights leave setup to the owner, while other read failures propagate.
- [configuration.omg](configuration.omg): read and check saved settings, admit the launcher, bind storage, set app policy, and place chrome before starting the optional background, publishing the scene, and granting chrome rights. Already-configured workspaces are idempotent even with running children; other occupied or storing states return BUSY.
- [picker.omg](picker.omg): arm bounded recovery before reading the picker, admit it over Users, place it, set the selected user's saved grant, and notify (failures propagate to the enclosing matrix).
- [background.omg](background.omg): read, admit, place, and record the background, stopping it on failed placement before returning the error.

A launcher that fails to acquire or bind storage is stopped. Failed launcher placement clears workspace/saved policy before stopping and resets the app surface range; neither cleanup grants chrome rights or reports success. Background failure during configuration is nonfatal: it arms the one-retry policy and lets configuration finish while keeping the refusal available for host diagnostics.

F5 stock matrices (including nested instances and local retries) run these sequences. [operations.omg](operations.omg) defines `Setup`, jobs, ready/waiting phases, commands, outcomes, context, and completion facts (using named Matrix/Login/Users facts, not bitfields—internal host types, not a service API). State holds only sequencing, outcomes, and whether to reset surfaces; images, IDs, grants, and child records stay in Rust. Duplicate issues or mismatched completions cannot advance state. Only [native realm adapter](../../../../bridge/policy/realm/main.omg) knows packet offsets, tags, status codes, and bitfields (same process as Rust, not an isolation boundary). Failed cleanup replaces any prior outcome with its own error.

In Rust, start at [startup/startup.rs](https://github.com/CathedralOS/Cathedral/blob/268912634f677b085a5c0dd3331142d3c4ccb66c/source-rs/distribution/matrix/service/children/startup/startup.rs) for discovery and [configuration/configuration.rs](https://github.com/CathedralOS/Cathedral/blob/268912634f677b085a5c0dd3331142d3c4ccb66c/source-rs/distribution/matrix/service/children/configuration/configuration.rs) for configuration, then `workspace.rs`, `background.rs`, `startup/picker.rs`, `configuration/objects.rs` (immutable reads and remembered bindings), and `layout.rs` (live layout); `mod.rs` is wiring only.

Host mechanism errors still abort the call as before, while known protocol refusals and local placement results route through Omega's cleanup steps. Startup remains synchronous, unrecoverable transport/kernel faults are not cleaned up here, and images stay host-owned through rollback.

[tests/realm.rs](https://github.com/CathedralOS/Cathedral/blob/268912634f677b085a5c0dd3331142d3c4ccb66c/source-rs/distribution/matrix/tests/realm.rs) tests ordering, canonical completion, realm-entry subsets, deferred startup, rollback, nonfatal background refusal, and fatal errors (guest status in `TASKS_RUST.md`). [Stock resource offers and profile ceilings](../../launch/resources/README.md), service matching, and live-layout planning also run in Omega; image decoding, grants, allocation, transport funding, and layout publication stay in Rust.
