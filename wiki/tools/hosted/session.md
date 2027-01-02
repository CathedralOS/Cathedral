# Replay a kernel session on the host

[Tools](../index.md) · [Source](../../../tools/hosted/session/)

Run from the Cathedral root on Linux x86-64 with a release Omega compiler.

```sh
omega run --psi-work-budget 1000000000 --target linux_x86_64 tools/hosted/session/build.omg
omega build --target linux_x86_64 --build-dir build/host/replay-session tools/hosted/session/build.omg
build/host/replay-session/cathedral_hosted_session
```

Both executions must print `PASS: hosted session`. The work budget above
limits the Psi interpreter. The smaller replay budget counts scheduled turns
in the race, independent of backend speed.

[Virtual clock checks](../../../tools/hosted/session/virtual_clock.omg) cover tagged and ordinary spawn
records, denial without a clock grant and timed receive across wraparound.
[Diagnostic routing](../../../tools/hosted/session/diagnostics.omg) exercises actual copied IPC, bad
ranges, oversized messages, a full queue and a closed sender. Run
`omega-matrix-upstream-test` for the corresponding installed executables,
including the launch transfer, a timed park and reclamation.

[main.omg](../../../tools/hosted/session/main.omg) holds the replay records. Each starts a fresh
[fixture](../../../tools/hosted/session/kernel/fixture.omg) with a clock reader at slot 0 and its peer at
slot 1. The only initial endpoint goes from 1 to 0. The records supply the
clock values, the peer action and the expected slot for each turn. The real
scheduler chooses the next task. A wrong choice stops the case.

1. At `start`, slot 0 obtains its handle and waits until `deadline`.
2. At `observe - 1`, check that it is still blocked. At `observe`,
   slot 1 sends, closes or lets the deadline expire. Process wakes and
   compare the completion. A send already queued at the deadline wins.
3. After yielding to slot 0, consume the completion and advance a tick.
   Check for a duplicate, inspect the queue and task counters. For a timeout
   send a late message and receive it separately before cleanup.

[replay.omg](../../../tools/hosted/session/replay.omg) reports the first failing stage. The suite includes
clock wraparound, a deliberately wrong second slot and exhaustion before
the third turn. [transfer.omg](../../../tools/hosted/session/transfer.omg) moves a newly created send
right, checks the old ticket immediately and uses the new one for a reply.
Both successful paths exit and collect both tasks and check dynamic grants
and channel charges. The two deliberately interrupted runs discard their
private in-memory sessions.

The fixture supplies copied buffers at the session adapter and retires tasks
without physical mappings. User pointers, frame reclamation, native trap
entry, interrupts and preemption still need the guest tests. See the
[testing and simulation chapter](../../design/part_8_developer/02_testing_and_simulation.md#what-the-hosted-tests-establish).

The [Colors](colors.md) and [Notes](notes.md)
tests reuse the [four-channel service transport](../../../tools/hosted/session/kernel/transport.omg).
Notes also exercises a three-task fixture for nested Matrix close decisions.

The device replay withdraws a COM2 owner twice, checks the reset still names
the device from its live lease, and checks that explicit release leaves no
second reset for retirement. [Device replay](../../../tools/hosted/session/device_irq.omg)

The QEMU UART profile ends its fifth driver incarnation with a fault. That
driver leaves SCR at `0xee`, IER at `0x01` and MCR at `0x18`. After the
supervisor returned zero, all three registers read zero and LCR read `0x03`.
Booting the same user bundle on the parent kernel left all three dirty values
in place. [Guest lifecycle fixture](../../../source/distribution/lab/devices/process/supervisor.omg)
