# Matrix observation runs

[Current Matrix guide](../../../architecture/distribution/labs/matrix.md)

These experiments used retired runners. Commands and measurements below describe the original setup.

## Stock matrix construction observation

[Source](../../../../source/distribution/lab/matrix-construction/)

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
