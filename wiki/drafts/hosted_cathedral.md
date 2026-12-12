# Hosted Cathedral and virtual machines

Reproduce a lost save reply in the shipping Colors state machine without
booting a PC. Then try running the whole process on the host. Neither step
requires a CPU emulator or a JIT. Keep QEMU with OVMF as an independent check
of the installed system.

This draft informs [Testing, proof and simulation](../design/part_8_developer/02_testing_and_simulation.md).
It proposes experiments and sets no platform contract. Retire it after the
Colors comparison and the decision on hosting processes. Move repeatable
commands to the owning tools, findings to the design chapter and any proposed
contract changes to [proposals](../proposals/README.md).

## Choose the test by what could break

| Question | First check | What still needs a guest or hardware |
| --- | --- | --- |
| Does Colors retry an uncertain write? | Run its state machine with scripted replies in Psi and as a native host program. | Process transport and durable storage. |
| Can an owner query a child while storage stalls? | Exercise the process and its peers with controlled delivery. Hosting this path is the experiment below. | Real syscall entry, wakeups and teardown under the kernel. |
| Can a task use a transferred right after it moves? | Drive the kernel session's IPC operations with two tasks. | Address space isolation and native trap handling. |
| Does a saved color survive a cold boot? | Run `desktop-colors` on a disposable QEMU disk. | Storage behavior on the physical device. |
| Does the kernel take ownership from firmware and receive interrupts? | Boot `smoke` with the qualified QEMU profile. | Firmware and interrupt behavior on each supported board. |

## Work that can start now

The three changes below can proceed in parallel. Give each its own PR. Use
Omega for host tools. Keep hosted fixtures under `tools/` and import the
shipping application and kernel packages. A test peer supplies inputs and
records outputs. The implementation under test makes the decisions.

### 1. Extend the hosted Colors test

Start at [the existing load test](../../tools/omega-user/policy-test/colors.omg).
It drives [advance](../../source/distribution/applications/colors/app/main.omg)
through acquisition and a read of an existing six-byte `MC01` document. Feed it
an Enter press and capture the resulting `Publish`. Start each case from the
same confirmed color and revision.

| Storage outcome | What the app observes | Expected behavior |
| --- | --- | --- |
| Commit and acknowledge | Successful save with a new revision | Adopt the new color and revision once. |
| Reject before commit | Failed save | Keep the confirmed color and report the error. On Enter, reload the old revision. |
| Commit and lose the reply | Transport failure followed by a read of the new revision | Keep the confirmed color until reconciliation. On Enter, reload and adopt the committed color. |

Require exactly one `Publish` through the end of each case. In both failure
cases, check that the next Enter triggers a reload. A repeated write can fail
its revision check and leave the same pixels on screen. Counting attempts
catches that bug. Follow the [policy test instructions](../../tools/omega-user/policy-test/README.md)
on Linux x86-64 and require all three cases in both Psi and native execution.

### 2. Exercise the kernel session without a CPU model

The [two-task runner](../../tools/hosted-session/README.md) implements this
experiment. It includes a negative replay with a wrong slot and another
with insufficient turns.

Use [the session coordinator](../../source/kernel/core/session/README.md) to
set up two tasks, one channel and a virtual clock. Drive the existing
[IPC operations](../../source/kernel/core/session/ipc_ops.omg) and
[scheduler](../../source/kernel/core/scheduler/scheduler.omg). Park a receiver,
deliver a message and verify a single wake and receive. Repeat with a deadline
first, then with peer closure. Check the returned status and remaining queued
work in each case. In a fresh fixture, move a spare endpoint over the channel.
Check that the receiver can use it and the sender's old name fails.
Collect both tasks and compare outstanding grants and charges with the baseline.

Record the initial fixture, ordered inputs, clock advances and scheduling
choices. Replay the recorded choices without consulting wall time. Report the
first different result or unexpected runnable task. Bound the number of steps
and report an exhausted run separately from a pass. This gives a small
reproducer before adding random schedules or a desktop.

### 3. Measure the cost of a real boot

Use the [boot harness](../../tools/boot-harness-rs/README.md) for `smoke` and
`desktop-colors`. Record the Cathedral and Omega revisions, host, QEMU version,
firmware identity and profile. Separate cold compilation, warm image preparation,
firmware and kernel startup, and time spent driving the scenario. Report the
median and range over repeated warm runs alongside the cold result. Count boots
and retain the existing serial, display and disk checks.

Once the first change lands, time an edit through the hosted test result and
time rerunning the built case separately. Compare the observations each path
covers. A hosted read of a scripted document cannot establish cold-boot
persistence. If compilation or staging dominates the wait, improve that path
before investing in CPU acceleration.

## First integration decision

The [hosted Colors test](../../tools/hosted-colors/README.md) exercises the
shared process driver one completion at a time. The installed loop retains
the native gate. The hosted loop owns a mutable kernel session and checks
the scheduled task at every turn. This covers the held save and the
toggle, close and reopen sequence below. Running the native startup and
service transport unchanged on a host remains open.

Try one hosted process once the app and session checks work. Build the
[Colors process](../../source/distribution/applications/colors/process/application.omg)
for the host and keep its real service loop. Start with a headless Linux
x86-64 executable. This tests source portability. Running an unchanged Cathedral
ELF on another OS is a separate binary compatibility problem.

The [runtime build](../../source/platform/libraries/user-runtime/build.omg)
and [Colors native entry](../../source/distribution/applications/colors/native/build.omg)
select `NativeKernel`. The [Kernel boundary](../../source/platform/libraries/user-runtime/kernel.omg)
also takes a fixed-layout `Gate` with kernel-issued fields. First show how a
hosted build can supply task identity and mutable session state through an
admitted provider while preserving the native gate's provenance. Demonstrate
one blocking wait that lets a peer run and then resumes the correct caller.
If either step requires new Omega semantics, reduce it to a compiler example
and continue the independent tests above. Never fabricate a gate or return
success for an unimplemented call.

Use the [Colors process witness](../../source/distribution/lab/omega-harnesses/process/colors.omg)
as the acceptance case. Hold one save, require `BUSY` from `LOSS` and a
successful `HEALTH` reply, then fail the save. Require `LOSS` to report
`IO_ERROR`. Repeat with the owner disconnected before the failure. In both
runs, check that the peer saw one mutation, the app retained its confirmed
color and teardown returned the resource budgets.

For the first shared scenario, toggle once, close and reopen Colors. Run it
on the host and through [the QEMU desktop suite](../../tools/boot-harness-rs/qemu-runner/qmp_colors_suites.omg).
Compare the visible color after each step. Keep exact wake order local to the
deterministic runner and cold disk checks local to the guest suite. Record
the first disagreement with both traces. Investigate it before expanding
coverage.

The [Notes and nested Matrix checks](../../tools/hosted-notes/README.md)
reuse this kernel fixture. They cover short records and propagate LOSS
through two Matrix surveys. Large object transport, child admission and
installed startup remain guest work. Run the relevant guest tests
when changing the runtime, ABI or boot path. Periodically replay shared
scenarios under QEMU to catch drift even when only hosted tests changed.

## Separate experiment on a virtualization host

If guest execution is expensive, compare QEMU's software translator (TCG)
with KVM on a Linux x86-64 host that exposes hardware virtualization.
The [launch arguments](../../tools/boot-harness-rs/harness/boot.omg) select
Q35, Haswell, one CPU and TCG. The [assumption encoder](../../tools/boot-harness-rs/omega-kernel/omginst1.omg)
hashes a specific QEMU, firmware, CPU, memory and accelerator description.
Review the CPU and interrupt assumptions and generate distinct records and
cached outputs for the new profile. Confirm the selected accelerator actually
ran. Compare the same smoke and persistence checks before comparing times.
Keep TCG available on hosts without KVM and for independent comparisons.

## Ideas that need a separate design

| Direction | Decision to make before committing to it |
| --- | --- |
| Portable desktop host | Decide how to suspend blocking calls, isolate tasks and reproduce event order across host threads. Test a second host before fixing the platform interface. |
| Omega virtual machine monitor | For a matching CPU architecture, hardware can run guest instructions without a host JIT. Define ownership of guest memory, CPU exits, interrupt delivery and teardown. Start with one virtual CPU and a serial milestone before adding Windows or macOS backends. |
| Cathedral virtual board | Compare a small device manifest and shared queues with Virtio. Specify who grants memory and establishes the [boot handoff](../../source/kernel/boot/uefi/handoff/handoff.omg). A direct boot skips UEFI qualification. |
| Cross-architecture emulation | Pick a workload that needs it, such as x86-64 Cathedral on ARM. Test a bounded instruction subset against hardware and QEMU, including faults and flags. Measure an interpreter with cached decoded data and precompiled handlers before expanding to a PC. |
| Runtime translation | Measure the gap on a cross-architecture workload. Omega's [executable installation rules](https://github.com/CathedralOS/Omega/blob/main/wiki/spec/build/executable_installation.md) require admitted code. Hot replacement alone supplies no evidence for generated bytes. A proof-carrying code proposal would need to say whether it proves confinement or faithful translation, and how the evidence binds to the final bytes. |
| Foreign apps on Cathedral | Choose a concrete legacy workload. Decide whether an [isolated ABI adapter or a full guest](../design/part_8_developer/03_compatibility_and_legacy.md) can provide its behavior within the granted capabilities. Hosting Cathedral apps elsewhere exercises the opposite direction. |
