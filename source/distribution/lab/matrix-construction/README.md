# Stock matrix construction observation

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

The fixture [process entry](process/main.omg) calls the stock matrix [entry](../../matrix/process/program/main.omg) with the delay window via [Construction observation](../../matrix/process/children/construction/observation.omg). Passing zero skips reading the probe clock and waiting, adding no kernel hooks, capabilities, or entry-contract changes.

`requester` stops slot zero (the launcher) while its child construction is held, then resolves `Desktop` in the matrix's realm and installs a replacement launcher via RUN_PAGES, RUN_OBJECT, SURFACE_LIMIT, and PLACE (96 private pages, bottom-bar layout—explicit owner control, not auto-recovery). The old launch must fail before replacement finishes, and the new launcher must launch Notes, save, and survive cold boot. Before replacing, it passes an invalid CPU cap to RUN_OBJECT (failing after reservation) to verify the refusal arrives only after the kernel confirms returning the unused reservation (not while BUSY), then restages and succeeds. This tests requester retirement, deferred reservation cleanup, and same-slot replacement without claiming arbitrary reply reordering.

Rust fixture entry: [construction_probe.rs](https://github.com/CathedralOS/Cathedral/blob/268912634f677b085a5c0dd3331142d3c4ccb66c/source-rs/distribution/matrix/service/construction_probe/construction_probe.rs) and [replacement leaf](https://github.com/CathedralOS/Cathedral/blob/268912634f677b085a5c0dd3331142d3c4ccb66c/source-rs/distribution/matrix/service/requester_probe.rs) (`mod.rs` is wiring).

Pass `--rounds 4` to any mode to repeat the full cycle four times per boot, verifying private pages, reader pages, charged frames, and free launch slots match the first close every round, and verifying Notes accumulates one character per round through cold reopen (comparing identical reclamation points, not claiming every async reservation return or provider allocation settled).
