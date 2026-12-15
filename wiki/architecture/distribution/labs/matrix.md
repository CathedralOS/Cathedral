# Matrix labs

[Distribution guide](../index.md) · [Specification](../../../spec/README.md)

For runnable commands use the [Omega test selector](../../../../tools/boot-harness-rs/README.md#choosing-a-test).
The Python commands and Rust comparisons below record earlier runs and are retired.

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

[Source](../../../../source/distribution/lab/matrix-construction/)

The linked Rust or Python fixtures below are historical. See the
[current harness](../../../../tools/boot-harness-rs/README.md) for runnable checks.

This native test runs the real stock matrix with a 1-second delay before observing a child's construction result (the normal build uses zero; neither changes the kernel admission worker). Because the child may publish during that window, cancelling must collect the live child rather than merely discarding its receipt (pre-commit cancel is covered by the generic admission test).

The Rust test parent sends HEALTH, STOP, or a LAUNCH_IMPORTS revoke/restore on its owner link, verifying replies arrive before the delay ends and then checking refusal/activation, slot reuse, saved data, and cold boot. Timeouts or missed overlaps fail the test.

Run from the repository root:

```text
python tools/boot-harness-rs/omega_construction_test.py --mode health
python tools/boot-harness-rs/omega_construction_test.py --mode stop
python tools/boot-harness-rs/omega_construction_test.py --mode regrant
python tools/boot-harness-rs/omega_construction_test.py --mode requester
```

Every mode injects real input and requires two consecutive parent polls during the delay so the child must consume the first poll and ask for more (proving input-loop progress, not input delivery to the unlaunched app). `regrant` sets an import policy, then revokes and restores the exact same policy during construction; the pending launch must fail and a fresh launch must succeed in that slot.

The fixture [process entry](../../../../source/distribution/lab/matrix-construction/process/main.omg) calls the stock matrix [entry](../../../../source/distribution/matrix/process/program/main.omg) with the delay window via [Construction observation](../../../../source/distribution/matrix/process/children/construction/observation.omg). Passing zero skips reading the probe clock and waiting, adding no kernel hooks, capabilities, or entry-contract changes.

`requester` stops slot zero (the launcher) while its child construction is held, then resolves `Desktop` in the matrix's realm and installs a replacement launcher via RUN_PAGES, RUN_OBJECT, SURFACE_LIMIT, and PLACE (96 private pages, bottom-bar layout—explicit owner control, not auto-recovery). The old launch must fail before replacement finishes, and the new launcher must launch Notes, save, and survive cold boot. Before replacing, it passes an invalid CPU cap to RUN_OBJECT (failing after reservation) to verify the refusal arrives only after the kernel confirms returning the unused reservation (not while BUSY), then restages and succeeds. This tests requester retirement, deferred reservation cleanup, and same-slot replacement without claiming arbitrary reply reordering.

Rust fixture entry: [construction_probe.rs](https://github.com/CathedralOS/Cathedral/blob/268912634f677b085a5c0dd3331142d3c4ccb66c/source-rs/distribution/matrix/service/construction_probe/construction_probe.rs) and [replacement leaf](https://github.com/CathedralOS/Cathedral/blob/268912634f677b085a5c0dd3331142d3c4ccb66c/source-rs/distribution/matrix/service/requester_probe.rs) (`mod.rs` is wiring).

Pass `--rounds 4` to any mode to repeat the full cycle four times per boot, verifying private pages, reader pages, charged frames, and free launch slots match the first close every round, and verifying Notes accumulates one character per round through cold reopen (comparing identical reclamation points, not claiming every async reservation return or provider allocation settled).

## Login handoff observation fixture

[Source](../../../../source/distribution/lab/matrix-handoff/)

The linked Rust or Python fixtures below are historical. See the
[current harness](../../../../tools/boot-harness-rs/README.md) for runnable checks.

[process/main.omg](../../../../source/distribution/lab/matrix-handoff/process/main.omg) selects the ordinary stock matrix with a
100-tick observation hold after the picker has been collected and before the
selected desktop's binding and placement are installed. It does not delay kernel
collection. The production entry selects zero; process arguments cannot enable
this fixture.

[omega_handoff_test.py](https://github.com/CathedralOS/Cathedral/blob/a07763461a5f0c6cb0ff58b2deaadb0c5393fe4e/tools/boot-harness-rs/omega_handoff_test.py)
uses the Rust parent's `handoff-probe` feature to route HEALTH, STOP and policy
revocation/restoration through an outer Omega desktop to the nested login. The
new desktop must remain unserved throughout the hold. Cancellation must restore
the picker; a later selection must run Notes, save, reopen and survive cold boot.

Run the test with `--mode health`, `--mode stop` and `--mode regrant` after building
this [native entry](../../../../source/distribution/lab/matrix-handoff/native/main.omg). The fixture uses the stock stack, grants and
deadlines. Its hold stays below the ordinary child's handshake deadline.

## Background startup failure

[Source](../../../../source/distribution/lab/background-startup-failure/)

The linked Rust or Python fixtures below are historical. See the
[current harness](../../../../tools/boot-harness-rs/README.md) for runnable checks.

[component/main.omg](../../../../source/distribution/lab/background-startup-failure/component/main.omg) runs the real Background startup, prints
the failure marker only after opening owner control and broker transport, then returns a nonzero
exit status. It deliberately leaves acquired resources for process teardown.
The owning matrix still decides retry and fallback.

[native/main.omg](../../../../source/distribution/lab/background-startup-failure/native/main.omg) packages the fixture with the same funded
imports and native adapter as Background. It is never installed by normal F5.
The [nested failure test](https://github.com/CathedralOS/Cathedral/blob/a07763461a5f0c6cb0ff58b2deaadb0c5393fe4e/tools/boot-harness-rs/nested_failures_test.py)
substitutes it into a disposable disk when the selected profile uses native
Omega Background. That test checks bounded retries, usable inner chrome and an
unaffected outer Notes draft across repeated subtree teardown.

The native fixture passes both retry cycles in the nested failure test, alongside
the picker and user-matrix failures. Evidence and the current default composition
are recorded in [the active work](../../../../TASKS_RUST.md).
