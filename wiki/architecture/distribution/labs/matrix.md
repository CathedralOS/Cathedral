# Matrix labs

[Distribution guide](../index.md) · [Specification](../../../spec/README.md)

For runnable commands use the [Omega test selector](../../../../tools/boot-harness-rs/README.md#choosing-a-test).

## Independent Omega matrix

[Source](../../../../source/distribution/lab/matrix-composition/)

Start at [process/main.omg](../../../../source/distribution/lab/matrix-composition/process/main.omg): a standalone Omega matrix that spawns three peers from lent launches, gives each a third of its area, offers services, and routes attenuated input. Each turn serves owner control, one slot, and the relay probe, then parks on all live handles. It needs no desktop, launcher, config object, taskbar, or filesystem—only [process runtime](../../platform/runtime.md#omega-process-runtime), [World](../../platform/hosting.md#world), and reference protocol contracts. [native consumer](../../../../source/distribution/lab/matrix-composition/native/main.omg) links it like any installed app.

Modules by responsibility:

- [startup.omg](../../../../source/distribution/lab/matrix-composition/process/startup.omg): accepts owner control first, reads its area (fixed 300x600 or a real parent's poll), spawns three peers on launches 0..2, and places them (only slot 2 gets storage; mode 0 starts ordinary peers, modes 1–2 start interrupted-handoff peers).
- [commands.omg](../../../../source/distribution/lab/matrix-composition/process/commands.omg): handles owner commands—nonzero high words relay over the peer's control link, STOP/SPAWN manage slots (replacements start unplaced so they never inherit old views), source words inject input, and all other commands go to World.
- [slots.omg](../../../../source/distribution/lab/matrix-composition/process/slots.omg): serves one child per turn—acquisition goes to runtime offers, 64-byte requests go to World under the listener's incarnation, shorter packets fail, and departed listeners reclaim their slot and drop their view.
- [probe.omg](../../../../source/distribution/lab/matrix-composition/process/probe.omg): test-only relay (one active at a time; timeout or empty slot ends the program; not a real API).
- [rollback.omg](../../../../source/distribution/lab/matrix-composition/process/rollback.omg): runs 16 admissions that must fail cleanly with unchanged channel, page, and notification counts (launch 0 is busy; after three listeners take their bells, only two channels remain and the next bell fails).
- [upstream.omg](../../../../source/distribution/lab/matrix-composition/process/upstream.omg): polls a parent synchronously before local decisions and adopts the view via World (top-level run has no parent).
- [presentation.omg](../../../../source/distribution/lab/matrix-composition/process/presentation.omg): validates surface creation locally, allocates upstream (or virtual names at top level), clips/translates updates, commits only after upstream accepts, and flushes owed erasures between turns.
- [delegation.omg](../../../../source/distribution/lab/matrix-composition/process/delegation.omg): handles MANAGEMENT_GRANT, MANAGED_TASK, TERMINATE_TASK, LAUNCH_STATUS, plus test words >906 for layout control, placement snapshots, arrangement staging, and synthetic launch receipts.
- [inspection.omg](../../../../source/distribution/lab/matrix-composition/process/inspection.omg): test-only owner commands >900 to inspect last presented packets, erasure counts, frame demand/visibility, and active cursors.

### Testing in one boot

Run the [Omega boot harness](../../../../tools/boot-harness-rs/README.md)
with `omega-matrix-test` for the top-level Matrix and `omega-matrix-upstream-test`
for the same Matrix and three peers under a parent. Both use the installed
runtime. In the nested case, the parent supplies a synthetic display and input
over the launch connector. The kernel still handles process startup, memory,
IPC and teardown.

The [supervisor](../../../../source/distribution/lab/supervision/process/scenarios/matrix.omg) starts four
successive parents with the same launch loans. Each [parent](../../../../source/distribution/lab/matrix-composition/driver/process/parent.omg) runs
either a deliberate stall or three rounds of [service checks](../../../../source/distribution/lab/matrix-composition/driver/process/behavior.omg).
In a normal run it collects each subtree and checks its budget.
It starts one last replacement,
queries its view and exits with descendants still live. The supervisor
checks that the kernel reclaims the whole tree.

| Case | Grant to the Matrix | What its peers must observe |
| --- | --- | --- |
| Standard | 240 × 450, Enter, four surfaces | Three 240 × 150 views, translated input, clipping, resize and revocation |
| Compact | 120 × 330, no keys, one surface | Three 120 × 110 views, a click in the last view, no Enter event and refusal of a second surface |
| [Stalled](../../../../source/distribution/lab/matrix-composition/driver/process/stall.omg) | Same as standard | The last peer answers a view request before the parent stops serving |
| Restored | Same as standard | The original behavior again after the restricted case |

The supervisor prints one line after each successful collection. The stalled
parent sends an eight-byte readiness message and blocks on owner control.
The supervisor must time out, cancel it and collect a cancelled outcome.
A missing readiness message or a normal return fails that case. The restored
case must still start with the same loans and serve normal input.
The [runner](tasks.md#one-boot-for-several-scenarios)
checks the supervisor's budgets independently of the parent's checks.

The [restart checks](../../../../source/distribution/lab/matrix-composition/driver/process/restart.omg) keep the old handle numbers
in the parent and try them after the next owner connection opens. A failure
prints `MC_FAIL=` and a six-digit code. Code 7009 means the original handles
failed their live checks. Codes 7010 through 7014 mean that cancellation,
owner send, mailbox writer lookup, mailbox reader lookup or notification,
respectively, returned something other than `BAD_HANDLE`. The replacement
must still serve requests. See [subtree lifetime](../../../spec/execution/components_and_matrices.md#matrix-failure-and-subtree-lifetime).

Storage checks cover endpoint ownership. The display uses virtual surfaces.
Use the desktop suites for filesystem persistence and framebuffer output.
The synchronous upstream poll can block local work behind a slow parent.

## Stock matrix construction observation

The [construction provider](../../../../source/distribution/lab/matrix-construction/process/main.omg) gives the stock
[Matrix entry](../../../../source/distribution/matrix/process/program/main.omg) a 100-tick observation window during construction.
The ordinary provider passes zero.

## Login handoff observation fixture

The [handoff provider](../../../../source/distribution/lab/matrix-handoff/process/main.omg) opens the corresponding
window during handoff. Both fixtures use the same process as the installed Matrix.

## Background startup failure

The [failure provider](../../../../source/distribution/lab/background-startup-failure/component/main.omg) exits after
Background acquires service handles. The kernel reclaims those handles. The
[owning Matrix](../../../../source/distribution/matrix/process/children/lifecycle/recovery.omg)
chooses whether to retry or fall back.

The [original observation runs](../../../history/distribution/labs/matrix.md) record the former host drivers and assertions.
