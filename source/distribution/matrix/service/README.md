# Stock matrix service session

Start at [main.omg](main.omg). Its completion handler drives one service turn: upstream interaction and storage, child workflows and reclamation, ready work, waiting, cancellation, then deferral or event dispatch. Admission waits for the upstream interaction owner while keeping completed reads; retained snapshots apply after publication finishes and before parking.

Every F5 stock matrix runs this loop. The [Rust entrance](../../../../source-rs/distribution/matrix/service/service.rs) initializes the host, asks Omega for the next command, runs it, and reports completion, reading only the host facts needed for that step without scanning deferred requests during normal progress. [operations.omg](operations.omg) defines commands, event kinds, and facts; [progress.omg](progress.omg) picks the next step after each completion. The [temporary native adapter](../bridge/policy/session.omg) and [its encoding](../bridge/policy/session_wire.omg) map packet slots, commands, and needed observations (internal plumbing, not a kernel ABI or generic matrix requirement).

Turn order enforces these rules:

- Advance input and storage independently so blocked admission never steals an interaction reply or stalls a separate storage link.
- Finish child work before starting another launch or recovery; ready deferred requests run ahead of launches, recovery, and extra input polls.
- Allow read-only loss queries while interaction waits, except while a completed read awaits admission.
- Record selection/launch cancellations before deferring owner mutations, keeping scene ownership until commit, abort, or restoration ends.
- Poll notification-driven input at the start of a turn (not again ahead of a chosen request); positional fixtures without wakes keep on-demand refreshes.
- Restart progress on an empty wake; consume each loss query, deferred event, or dispatched event once.

The [host](../../../../source-rs/distribution/matrix/service/host/host.rs) owns all capabilities and state: requests, connection IDs, child handles, storage replies, and images. The bridge passes observation bits and authenticated event types only—never app PIDs or kernel handles. Only the active command may complete; the host rejects overwriting retained events or variant mismatches and verifies connection incarnations on disconnect. Because Omega and Rust share one process, this is a porting boundary, not isolation.

Host modules: `initialization.rs` (supplied links and arenas), `progress.rs` (retained storage completions), `wait.rs` (wait handles and deadlines), and `events.rs` (event routing). Large server and child structs live in process arenas so returning them never overflows the guarded stack. Brokered nested matrices finish their owner-control handshake before opening parent services so ancestor waits cannot expire control setup; positional lab owners still negotiate on their first request.

`Request` continues into [Omega request routing](requests/README.md). Owner child-control, launch target/role selection, [Realm discovery and setup](children/startup/realm/README.md), [Resource offers and profile ceilings](children/launch/resources/README.md), and [Live-layout planning](children/configuration/main.omg) all run in Omega while world mutations and transport stay in Rust.

Verify with `cargo test --locked -p cathedral-stock-matrix --lib` (compiled Omega tests covering ordering, bad/duplicate completions, restarts, event handling, input fairness, and all fact-bit combinations) and `desktop_test.py` (F5/cold reopen, four nested desktops with `--interaction-delay`, launcher recovery, delayed launch reads/binding, late-stop restoration; see `TASKS_RUST.md`).
