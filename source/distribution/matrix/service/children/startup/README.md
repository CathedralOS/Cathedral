# Local startup recovery

For live task state and IPC follow the [Matrix process](../../../process/README.md).
The Rust integration and tests described below are historical port records.

[main.omg](main.omg) manages the stock matrix's picker and background retry state. Start with `Startup`, `ChildRole`, and `Context`, then `child_retired` for failure handling. `take_picker` and `take_background` claim queued retries; `picker_started` counts attempts and selects the display mode. Functions return named `RetirementEffect`, `PickerAction`, and `PickerMode` values without touching native packets.

The picker gets two admission attempts total; once exhausted, the matrix returns failure so its owner can report the failed nested desktop (a fresh launch starts a new matrix). If a selected user fails—or admission fails after retiring the picker—the picker budget resets and opens in error mode.

A failed background gets one retry, spent before admission so repeat crashes cannot loop; an initial background failure during workspace configuration also queues that retry. Picker and background budgets stay independent so resetting one never refills the other. Clean exits and owner stops never trigger retries. Owner-managed login pickers leave all recovery to the owner: invalid root Login code returns a refusal to the desktop's recovery screen rather than queueing a local picker.

The [Rust coordinator](https://github.com/CathedralOS/Cathedral/blob/268912634f677b085a5c0dd3331142d3c4ccb66c/source-rs/distribution/matrix/service/children/startup/startup.rs) resolves realms, reads executables, and spawns children. Its [lifetime handler](https://github.com/CathedralOS/Cathedral/blob/268912634f677b085a5c0dd3331142d3c4ccb66c/source-rs/distribution/matrix/service/children/startup/lifetime.rs) supplies verified task exits and roles, waits for child control/loss work, and runs chosen actions after teardown while Rust keeps realm IDs, task handles, and grants. Selected-user admission fails only after checking remaining slots, and ancestors never inspect inner realms to pick replacements.

The [Omega bridge](../../../bridge/policy/startup.omg) maps these types for the [Rust native adapter](https://github.com/CathedralOS/Cathedral/blob/268912634f677b085a5c0dd3331142d3c4ccb66c/source-rs/distribution/matrix/policy/startup.rs) (5 opaque words; bridge op 10, event in word 1, facts in 2-7, state in 16-20). Events cover retirement, picker start, selection failure, initial background failure, and taking pending picker or background retries (busy checks keep queued work). This is temporary internal plumbing, not an app IPC contract.

Compiled tests verify all retirement combinations, owner/local splits, retry exhaustion, busy guards, and separate budgets. `nested_failures_test.py IMAGE` injects picker, selected-user, and background faults into copies of a fresh nested-desktop disk, checking exact retry counts, subtree reclamation, working inner chrome after background failure, and an intact unsaved outer Notes draft.
