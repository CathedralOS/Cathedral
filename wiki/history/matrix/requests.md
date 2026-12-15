# Request policy and control

Historical implementation record. Use the [current architecture](../../architecture/repository_layout.md) for active paths.

## Stock matrix request routing

[Source](../../../source/distribution/matrix/service/requests/)

Start at [main.omg](../../../source/distribution/matrix/service/requests/main.omg): check the authenticated connection type, classify the request family, and return the named operation to execute. [wire.omg](../../../source/distribution/matrix/service/requests/wire.omg) parses the 8-word Matrix IPC packet; [operations.omg](../../../source/distribution/matrix/service/requests/operations.omg) defines caller facts, decoded requests, and operations; [children.omg](../../../source/distribution/matrix/service/requests/children.omg) routes child workflows. Every F5 stock matrix invokes this from the session's `Request` step. The [Rust dispatcher](https://github.com/CathedralOS/Cathedral/blob/268912634f677b085a5c0dd3331142d3c4ccb66c/source-rs/distribution/matrix/service/requests/requests.rs) derives caller facts from the accepted connection, calls Omega, and executes the returned operation with the original request; packet bytes never supply caller identity or capabilities.

Routing separates owner control, physical input source, child interaction, storage, and separate producer links (unknown callers fail closed). Service acquisition still runs normal grant checks. Storage links cannot send input or layout commands; a child with a separate producer link cannot inject input on its interaction link.

Packet shape chooses the app workflow while that workflow checks target identity, resources, geometry, and grants. Malformed app messages still go to the World validator instead of being misrouted as launches or closes. Storage routing preserves high scope bits; sealed attachments are allowed only on listed storage ops over authenticated storage links and are dropped on refusal.

[owner.omg](../../../source/distribution/matrix/service/requests/owner.omg) handles owner diagnostics, fallback after child control declines a request, and post-success updates (failures never trigger remembered storage, recovery clear, or replay). Rust applies effects in order: remember storage, notify local policy owners, clear recovery, flush/replay, invalidate, then reply. Async child control, launch, close, selection, and storage keep their pending requests; picking an operation never fabricates a reply.

Owner child control runs in [control/main.omg](../../../source/distribution/matrix/service/requests/control/main.omg): recognition, loss exclusion, routed-hop selection, or local validation, choosing forwarding deadlines, checking slot/mask/allowance bounds, and refusing to overwrite pending hops. LOSS (121) and LAUNCH_IMPORTS (139) have separate opcodes: only an all-zero LOSS packet starts a loss survey, while an empty import offer (even for slot zero) updates policy, and unrelated owner calls keep running during surveys. The [control host](https://github.com/CathedralOS/Cathedral/blob/268912634f677b085a5c0dd3331142d3c4ccb66c/source-rs/distribution/matrix/service/children/control/owner.rs) executes the decision, verifies executable grants, tracks forwarded work, and updates local records; decoded fields and masks never grant permission. The [control entrance](#owner-child-control-policy) documents `Facts`, `Request`, `Local`, `Operation`, and `Decision` plus named owner effects.

Only [native request bridge](../../../source/distribution/matrix/bridge/policy/requests/main.omg) encodes the 128-word host envelope, op numbers, and effect bits; policy and wire decoders never use its offsets. [desktop.omg](../../../source/distribution/matrix/service/requests/desktop.omg) binds distribution extensions while [the matrix reference bindings](../../../source/platform/contracts/reference/matrix.omg) supply platform wire families. Omega and Rust share one process; this is a porting boundary, not isolation against a hostile host.

[tests/requests.rs](https://github.com/CathedralOS/Cathedral/blob/268912634f677b085a5c0dd3331142d3c4ccb66c/source-rs/distribution/matrix/tests/requests.rs) and [tests/control.rs](https://github.com/CathedralOS/Cathedral/blob/268912634f677b085a5c0dd3331142d3c4ccb66c/source-rs/distribution/matrix/tests/control.rs) test caller separation, bad packets, reserved fields, owner effects, producer isolation, storage attachments, canonical control shapes, hop rules, and bounds (guest status in `TASKS_RUST.md`). Launch selection continues in [Omega launch admission](launch.md#stored-program-launch-workflow); [Realm discovery and configuration setup](startup.md#realm-startup-and-setup) and [Resource offers and profile ceilings](launch.md#stock-matrix-resource-offers) also run in Omega while local world/resource mutations stay in Rust.

## Owner child-control policy

[Source](../../../source/distribution/matrix/service/requests/control/)

Start at [main.omg](../../../source/distribution/matrix/service/requests/control/main.omg): require an authenticated owner and bounded child
count, recognize loss/unhandled work before loss exclusion, then choose routed
or local work. [operation.omg](../../../source/distribution/matrix/service/requests/control/operation.omg) names host facts, decoded requests,
local commands and decisions. A selected slot is a local position, not authority.

[wire.omg](../../../source/distribution/matrix/service/requests/control/wire.omg) decodes the actual Matrix packet: canonical loss takes
precedence over the shared imports opcode; routed requests retain their first
hop and whether they configure or launch from storage, which sets the deadline
the host waits for the child's answer. [local.omg](../../../source/distribution/matrix/service/requests/control/local.omg) checks per-operation
limits, canonical syntax and occupied/standing state. Invalid requests never gain
authority by being decoded. Pending requests block forwarding only on their own
hop; unrelated owner work can still reach its fallback during a loss survey.

The [native adapter](../../../source/distribution/matrix/bridge/policy/requests/control.omg) encodes host
operation tags and decodes the host envelope. The
[Rust owner handler](https://github.com/CathedralOS/Cathedral/blob/268912634f677b085a5c0dd3331142d3c4ccb66c/source-rs/distribution/matrix/service/children/control/owner.rs)
retains exact tasks, grants, authenticated connections and asynchronous replies.
The existing [compiled tests](https://github.com/CathedralOS/Cathedral/blob/268912634f677b085a5c0dd3331142d3c4ccb66c/source-rs/distribution/matrix/tests/control.rs)
check these decisions against the Rust protocol and resource limits.

## Close and loss policy

[Source](../../../source/distribution/matrix/service/children/control/)

[main.omg](../../../source/distribution/matrix/service/children/control/main.omg) implements the stock matrix's conservative loss policy. A survey starts only when no prior survey, control call, storage/admission task, or recovery is pending. Every queried child must answer; failed sends, errors, timeouts, dirty replies, noncanonical payloads, or new recovery before completion make the aggregate uncertain (clean siblings never clear uncertainty). Only the boolean aggregate leaves the matrix.

Ordinary close waits while upstream or storage work blocks teardown. Once a fresh answer arrives, Omega decides refuse, stop, or already stopped, stopping a live child only on an exact canonical clean reply: `[0, 0, 0, 0, 0, 0, 0, 0]`. A closed connection never proves task exit. This is an advisory check (not a lock freezing app work); authorized force-stop stays separate.

The [Rust adapter](https://github.com/CathedralOS/Cathedral/blob/268912634f677b085a5c0dd3331142d3c4ccb66c/source-rs/distribution/matrix/policy/lifecycle.rs) passes plain values and keeps two policy words (pending-child bits and uncertainty—never PIDs or capabilities). The [loss orchestrator](https://github.com/CathedralOS/Cathedral/blob/268912634f677b085a5c0dd3331142d3c4ccb66c/source-rs/distribution/matrix/service/children/loss.rs) holds the requesting endpoint and sends queries; the [control loop](https://github.com/CathedralOS/Cathedral/blob/268912634f677b085a5c0dd3331142d3c4ccb66c/source-rs/distribution/matrix/service/children/control/control.rs) keeps FIFO ordering, drains stale replies before accepting new answers, and checks real kernel exits. Omega never picks children from packet metadata, reads endpoints, or tears down tasks.

The [Omega adapter](../../../source/distribution/matrix/bridge/policy/lifecycle.omg) translates `LossSurvey`, `LossAnswer`, `SurveyConclusion`, and `CloseDecision` across the private 128-word packet (op in word 0, facts in 1-2, survey state in 16-17, child answer in 24-31; ops 3-6 run surveys, 7 decides close, 8 gates close while busy—internal plumbing, not an IPC contract). Five child slots is the current stock distribution limit.

Compiled host tests cover all child subsets, completion orders, conflicts, send/transport errors, and malformed replies. F5 desktop tests check clean/dirty closes; `--nested-desktop --pointer-stress --interaction-delay --timeout 240` adds recursive dirty closes and late clean replies across storage stalls; `--matrix-test --release` checks malformed/stale clean replies over nested IPC; `--matrix-storage-test --release` checks control failure, close/exit races, and replacement.

## Native request-policy codec

[Source](../../../source/distribution/matrix/bridge/policy/requests/)

Start at [main.omg](../../../source/distribution/matrix/bridge/policy/requests/main.omg): decode accepted-connection facts and the embedded
Matrix IPC words, call [request policy](../../../source/distribution/matrix/service/requests/main.omg), then
encode the operation or successful-owner effects. [control.omg](../../../source/distribution/matrix/bridge/policy/requests/control.omg)
adapts owner child-control facts and decisions through its separate typed policy.

These codecs own the temporary native envelope, operation numbers and effect
bitfields. Real protocol parsing lives with the service's `wire.omg` decoders.
The unchanged Rust adapters retain authenticated requests, capabilities, resource
custody and pending replies; no handle is transferred through these values.
