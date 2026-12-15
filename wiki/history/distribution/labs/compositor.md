# Session pressure experiment

[Current compositor guide](../../../architecture/distribution/labs/compositor.md)

These experiments used retired runners. Commands and measurements below describe the original setup.

## Resource pressure beside a live session

[Source](../../../../source/distribution/lab/compositor/)

This opt-in workload exercises kernel resource limits and service progress while
the [session](../../../architecture/distribution/labs/compositor.md#persistent-input-and-hosting-experiment) remains interactive. It adds a seventh user process,
not another scene slot or a privileged input source.

```text
python tools/boot-harness-rs/run.py --session-test --release --pressure --timeout 60
python tools/boot-harness-rs/run.py --profile tools/boot-harness-rs/profiles/session.json --release --pressure --window
```

The display says `PRESSURE ACTIVE`. The normal controls remain available. The
automated run checks the same complete scanouts, sustained dragging, keyboard
focus and compositor/host/input recovery as the ordinary session test. Results
are under `build/boot-harness-rs/pressure-session-test/`.

### Workload and custody

[The harness](https://github.com/CathedralOS/Cathedral/blob/15509b98c3120c22066e465683212dacf09a57c0/tools/boot-harness-rs/run.py) augments the session
profile with one bounded launch grant and one compositor link. The peer receives
514 private pages, two reader pages, two notification allowances, a clock and
separate shared control/data connections. Two private pages fund the mailbox
writers; the other 512 (`MAX_PAGES`) fund the full-size work object. It receives
no device, scene, focus, placement or child-lifecycle authority.

Start at [process/main.omg](../../../../source/distribution/lab/compositor/process/main.omg), role four, then
[pressure.omg](../../../../source/distribution/lab/compositor/process/pressure.omg):

1. Allocate 22 one-page objects beside the two mailbox writers; require another
   object to fail at the 24-object ceiling despite spare page budget. Release
   them.
2. Repeatedly allocate a full 512-page (2-MiB) object, verify zeroing, fill it
   with `0xa5`, require an extra page to fail with `NO_MEMORY`, then release and
   repeat.
3. Flood unauthorized compositor requests without consuming any replies. Count
   successful publications and `WOULD_BLOCK`/`BUSY`; other clients must still
   receive service.
4. On supervisor command, retain the allocated buffer and either spin without
   syscalls/yields or trigger a contained stack-guard page fault.

[Desktop supervision](../../../../source/distribution/lab/compositor/process/desktop.omg) continues ordinary health checks and
input policy. Its [pressure controller](../../../../source/distribution/lab/compositor/process/pressure_sup.omg) checks
progress counters, keeps the spinner alive through another supervision cycle,
then cancels and collects it. Alternate rounds fault instead. Each round admits
a fresh instance that must acquire its full grant again. Kernel teardown owns
reclamation.
