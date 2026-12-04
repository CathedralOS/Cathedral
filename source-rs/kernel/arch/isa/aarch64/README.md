# ARM64 portability proof

This backend boots on QEMU `virt` (single Cortex-A57, GICv2, 128 MiB RAM, EDK2 AArch64
UEFI). It verifies that firmware handoff, frame/heap management, ELF loading, scheduling,
IPC, supervision, and page-object lifetime share the core kernel. Its exchange fixture
also tests nonblocking endpoint reception via SVC: empty queue, wrong direction,
incompatible typed receive without dequeueing, moved-right use, and full cleanup. It is
not an ARM desktop or general ARM board port.

From the repository root:

```text
python tools/boot-harness-rs/arm64/run.py --release
python tools/boot-harness-rs/arm64/run.py
python tools/boot-harness-rs/arm64/run.py --kernel-only
```

The runner builds the [guest fixture](../../../../distribution/lab/portability/main.rs)
and bundles its ELF into the UEFI image. `--kernel-only` runs timer/heap setup and the
trusted-kernel-task suite; `--build-only` builds the EFI image without launching QEMU.
It uses `BOOTAA64.EFI`, a fresh firmware variable store, ordered serial milestones, and
semihosted exit status. Logs and the ESP live under `build/arm64/`. Pass `--qemu` to
pick the QEMU binary and `--firmware` for a folder containing `edk2-aarch64-code.fd` and
`edk2-arm-vars.fd`.

## Reading and execution paths

Start at [UEFI main](../../../boot/uefi/main.rs), shared with x86-64. The console uses
PL011, and the `uefi` crate handles the firmware ABI and ExitBootServices.

| Entrance | Next responsibility |
| --- | --- |
| [aarch64.rs](aarch64.rs) | Interrupt masking, stack handoff, and terminal CPU operations |
| [memory/memory.rs](memory/memory.rs) | Build and activate kernel tables, guarded stack, exception stacks, and heap; `tables.rs` walks 4-KiB translations |
| [interrupts/interrupts.rs](interrupts/interrupts.rs) | Install vectors and fault reporting; `timer.rs` runs the 100-Hz virtual timer via the [board GICv2 adapter](../../board/virt/gic.rs) |
| [context/context.rs](context/context.rs) | Classify exceptions, call the shared scheduler/syscall dispatcher, select the return root; `state.rs` and `entry.S` own saved registers |
| [stacks.rs](stacks.rs) | Map guarded EL1 stacks, roll back partial builds, detach empty tables, and flush before freeing |
| [user/user.rs](user/user.rs) | Select the task root on exception return; [mappings.rs](user/mappings.rs) encodes inactive user page tables |
| [Shared address-space owner](../../../core/user_tasks/address_space/address_space.rs) | Image loading, frame ledger and rollback, checked copies, sealing, and region bookkeeping |
| [QEMU virt board](../../board/virt/virt.rs) | Physical map, PL011 console, GICv2 routing, and device inventory |
| [ARM64 lab entrance](../../../boot/uefi/lab/arm64/arm64.rs) | Sequence process, IPC, isolation, sharing, and cleanup assertions |

An EL0 `svc #0` saves all general and FP/SIMD registers, restores the kernel root, and
calls the same [core trap dispatcher](../../../core/user_tasks/execution/traps.rs) as
x86-64, returning via `eret`. Syscalls pass the number in x8, arguments in x0/x1/x2, and
the result in x0; process entry passes x0/x1. Only the CPU stub changes in user-runtime;
callers keep the same APIs.

### Stack-safe entry and terminal faults

[Entry assembly](context/entry.S) saves the 800-byte context at the top of the permanent
interrupt stack and calls Rust below its reserved 1-KiB area, never pushing onto the
interrupted kernel stack. `TPIDR_EL1` serves as single-CPU scratch to hold x0 while
saving x1 and the original SP, then clears before dispatch; it is not kernel TLS. EL0's
stack pointer comes from `SP_EL0`. The
[Arm exception model](https://developer.arm.com/-/media/Arm%20Developer%20Community/PDF/Learn%20the%20Architecture/Exception%20model.pdf)
defines hardware exception registers and stack selection; this interrupt/fault-stack split
is software policy.

Fatal EL1 synchronous exceptions skip normal dispatch. Assembly saves ESR/FAR/ELR and
original SP, switches to a separate permanent fault stack, and calls the fatal reporter—
even if the IRQ stack itself overflowed. Returning EL1 BRK/SVC and timer IRQs use the
normal path; EL0 faults go to core for containment. Faults during fatal reporting halt
without re-entering the reporter.

This remains one EL1h CPU with interrupts masked during dispatch and no nested resumable
callbacks. Stack exhaustion halts the kernel; it does not recover a kernel task or
guarantee diagnostics if the emergency stack, supervisor tables, or UART are corrupted.

```text
python tools/boot-harness-rs/arm64/run.py --release --kernel-only --fault stack-exhaustion
python tools/boot-harness-rs/arm64/run.py --release --kernel-only --fault irq-stack-exhaustion
python tools/boot-harness-rs/arm64/run.py --release --kernel-only --fault stack-entry
```

The first two probes verify the faulting store, guard address, exhausted SP, and
reporting on the fault stack. The third leaves 16 bytes of stack headroom and verifies
return from BRK, SVC, and a timer IRQ with x0/x1 and SP preserved. They run before task
admission and are separate from the healthy-stack guard probe.

## Evidence and bounds

Debug and release suites verify:

- Firmware exit, owned tables/stack, breakpoint return, heap exhaustion/reuse, and timer
  delivery on the exception stack.
- Trusted EL1 tasks yielding, sleeping, and preempting with GPR/FP/SIMD/FPCR/FPSR
  sentinels; dynamic spawn, stale IDs, frame/heap exhaustion, and peer progress.
- Session startup under decreasing heap pressure with recoverable failure and full
  heap/frame cleanup before any task runs.
- Two private EL0 tasks preempted by the timer with distinct page data and preserved
  SIMD sentinels.
- 32-message IPC exchanges, blocking receives, local rights, and stale names.
- Refusal of kernel heap, page-table, and UART access; read-only code, stack guards, and
  NX data, with peers running after every fault.
- Parent launch/wait and immutable page sharing: sealing removes write permission, and
  accepted readers survive producer exit or fault.
- Three-process shared-object IPC: unmapped forwarding, post-exit reads, checked copyout,
  queue discard, and sealed-reader write faults.
- Wrong ELF machine rejection, admission failure at every frame limit, runtime-allocation
  rollback, and full frame/heap cleanup.

Stack-entry and exhaustion probes also pass in debug builds. The former debug `__chkstk`
guard fault is fixed: core builds its session directly in fallible heap storage, and IPC
allocates startup handle rows on the heap for configured slots, keeping large structs off
the 64-KiB boot stack. See the Rust handoff for verification scope.

Board addresses are fixed per
[QEMU's virt machine](https://www.qemu.org/docs/master/system/arm/virt.html). The backend
requires EL1 firmware handoff, 4-KiB granules, and at least 40-bit physical addresses. It
maps 0-1 GiB as supervisor device memory and 1-2 GiB as supervisor RAM; the runner
provides 128 MiB at `0x40000000`. DT/ACPI discovery, EL2 handoff, SMP, ASIDs, and TLB
shootdowns are not implemented.

Task roots borrow the supervisor kernel branch and own their user branch; EL0 cannot
access physical aliases, as checked by the lab. Runtime table reservation visits one
address per 2-MiB leaf-table span (14 walks instead of 6,708 across 52 guarded slots),
allocating tables without leaf mappings while core tracks frames and rollback. The
real-frame fixture checks idempotent reservation, allocation-free map/unmap in every slot,
read-only data and guards, and failure at every frame limit.
[Kernel image protection](../../memory/README.md) maps code RX, immutable data RO/NX,
mutable data RW/NX, and other identity RAM (including heap and stack backing) NX; fatal
probes verify these on the CPU. Every root switch flushes translations. Loaded code
cleans to the point of unification before invalidating the instruction cache.

The [kernel-task lab](../../../boot/uefi/lab/kernel_tasks/kernel_tasks.rs) runs before
user processes with an ISA register probe. Each 64-KiB EL1 task stack occupies its own
2-MiB slot; teardown detaches empty tables and flushes before freeing. Failure tests
cover all 19 allocations of the first stack.

Kernel stack exhaustion is fatal; recovery and userspace framebuffer mapping are not
implemented. Composition rejects PC PS/2 and ATA grants, keeping the matrix desktop on
x86-64 until ARM device drivers exist. CPU-budget code is shared, though its full stress
suite has run only on x86-64. Passing these tests is not full backend parity.
