# Close and loss policy

For live task state and IPC follow the [Matrix process](../../../process/README.md).
The Rust integration and tests described below are historical port records.

[main.omg](main.omg) implements the stock matrix's conservative loss policy. A survey starts only when no prior survey, control call, storage/admission task, or recovery is pending. Every queried child must answer; failed sends, errors, timeouts, dirty replies, noncanonical payloads, or new recovery before completion make the aggregate uncertain (clean siblings never clear uncertainty). Only the boolean aggregate leaves the matrix.

Ordinary close waits while upstream or storage work blocks teardown. Once a fresh answer arrives, Omega decides refuse, stop, or already stopped, stopping a live child only on an exact canonical clean reply: `[0, 0, 0, 0, 0, 0, 0, 0]`. A closed connection never proves task exit. This is an advisory check (not a lock freezing app work); authorized force-stop stays separate.

The [Rust adapter](https://github.com/CathedralOS/Cathedral/blob/268912634f677b085a5c0dd3331142d3c4ccb66c/source-rs/distribution/matrix/policy/lifecycle.rs) passes plain values and keeps two policy words (pending-child bits and uncertainty—never PIDs or capabilities). The [loss orchestrator](https://github.com/CathedralOS/Cathedral/blob/268912634f677b085a5c0dd3331142d3c4ccb66c/source-rs/distribution/matrix/service/children/loss.rs) holds the requesting endpoint and sends queries; the [control loop](https://github.com/CathedralOS/Cathedral/blob/268912634f677b085a5c0dd3331142d3c4ccb66c/source-rs/distribution/matrix/service/children/control/control.rs) keeps FIFO ordering, drains stale replies before accepting new answers, and checks real kernel exits. Omega never picks children from packet metadata, reads endpoints, or tears down tasks.

The [Omega adapter](../../../bridge/policy/lifecycle.omg) translates `LossSurvey`, `LossAnswer`, `SurveyConclusion`, and `CloseDecision` across the private 128-word packet (op in word 0, facts in 1-2, survey state in 16-17, child answer in 24-31; ops 3-6 run surveys, 7 decides close, 8 gates close while busy—internal plumbing, not an IPC contract). Five child slots is the current stock distribution limit.

Compiled host tests cover all child subsets, completion orders, conflicts, send/transport errors, and malformed replies. F5 desktop tests check clean/dirty closes; `--nested-desktop --pointer-stress --interaction-delay --timeout 240` adds recursive dirty closes and late clean replies across storage stalls; `--matrix-test --release` checks malformed/stale clean replies over nested IPC; `--matrix-storage-test --release` checks control failure, close/exit races, and replacement.
