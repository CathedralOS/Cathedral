# Hosted Cathedral and virtual machines

The [host harness](../../tools/boot-harness-rs/README.md#choosing-a-hosted-check)
now reproduces a lost save reply in Colors and Notes. It runs the shipping
Colors process driver against a deterministic kernel session. Keep QEMU with
OVMF as an independent check of the installed system.

This draft informs [Testing, proof and simulation](../design/part_8_developer/02_testing_and_simulation.md).
It sets no platform contract. Retire it after the Colors comparison and the
[decision on hosting native startup](../../OWNER_QUESTIONS.md#may-a-host-issue-the-native-kernel-gate-to-a-cathedral-process).
Move proposed contract changes to [proposals](../proposals/README.md).

## Choose the test by what could break

| Question | First check | What still needs a guest or hardware |
| --- | --- | --- |
| Does Colors retry an uncertain write? | [policy](../../tools/omega-user/policy-test/README.md) counts publishes across success, rejection and a missing reply. | Process transport and durable storage. |
| Can a task use a transferred right after it moves? | [session](../../tools/hosted-session/README.md) replays deadlines, closure and endpoint transfer. | Address space isolation and native trap handling. |
| Can an owner query a child while storage stalls? | [colors](../../tools/hosted-colors/README.md) checks BUSY, HEALTH, then IO_ERROR and repeats after owner disconnect. | Native service handshakes, mapping and teardown. |
| Can a nested Matrix close with an unsaved note? | [notes](../../tools/hosted-notes/README.md) tests short records, reconciliation and two levels of LOSS. | Real launch, membership, recovery and large documents. |
| Does a saved color survive a cold boot? | Run `desktop-colors` on a disposable QEMU disk. | Storage behavior on the physical device. |
| Does the kernel take ownership from firmware and receive interrupts? | Boot `smoke` with the qualified QEMU profile. | Firmware and interrupt behavior on each supported board. |

## What the experiment changed

The [measurements](../../tools/boot-harness-rs/hosted-measurements.md)
separate compilation, staging, guest startup and the scenario. Rerunning
a built assertion is cheap. When timing an edit, include compiling the
changed source. Before investing in CPU acceleration, check how much time
the harness spends preparing images and reading inputs.

The installed and hosted Colors loops share a
[resumable driver](../../source/distribution/applications/colors/process/driver/application.omg).
The test keeps the mutable session separate from app state. The scheduler
has to choose the expected caller after each blocking wait. The hosted peer
can hold a save while the owner queries the app or can close the reply
endpoint after the write. Compare the toggle, close and reopen sequence
under QEMU whenever changes touch both paths. Keep exact wake order local
to the deterministic runner and disk guards local to the guest.

## Decision before running unchanged clients

The [runtime build](../../source/platform/libraries/user-runtime/build.omg)
and [Colors native entry](../../source/distribution/applications/colors/native/build.omg)
select `NativeKernel`. The [Kernel boundary](../../source/platform/libraries/user-runtime/kernel.omg)
takes a fixed-layout `Gate` with kernel-issued fields. The hosted tests
neither construct this gate nor exercise native startup. The
[reduced callback example](../../tools/hosted-colors/README.md#why-expose-the-pending-command)
documents a separate compiler limitation. Fixing that example would still
leave the question of who may issue a gate.

Keep the native issuer unless the owner adopts an explicit trust contract
for hosted startup. For that experiment, specify how a provider authenticates
task identity, owns session state, suspends a blocking wait, resumes the
correct caller and retires every grant. Running an unchanged Cathedral ELF
on another OS adds binary compatibility obligations.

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
