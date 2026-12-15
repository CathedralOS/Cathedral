# Kernel

[Spec](../../spec/README.md) · [Source](../../../source/kernel/) · [System layout](../repository_layout.md)

Follow [boot](boot.md) into the [runtime](runtime.md), then choose
[session policy](core.md), [resource handling](resources.md) or [machine mechanisms](machines.md).

## Kernel entry points

Start at [efi_main](../../../source/kernel/boot/uefi/main.omg) for a cold boot. It checks the firmware
tables before passing the live session to [firmware discovery](../../../source/kernel/boot/uefi/firmware/firmware.omg).
The [UEFI handoff](boot.md) explains which state survives firmware exit.

| If you came from | Follow |
| --- | --- |
| A task making a call | [ABI](#kernel-contracts) → [trap entry](../../../source/kernel/boot/uefi/runtime/interrupts/traps.omg) → [runtime](runtime.md) |
| A process launch | [Image admission](../../../source/kernel/core/user_tasks/admission/program.omg) → [task policy](core.md#kernel-core-user-task-policy) |
| An authority or scheduling question | [Core](core.md#shared-kernel-mechanisms) separates shared policy from CPU state |
| A CPU or board operation | [Architecture](machines.md#machine-mechanisms) selects the machine mechanisms |

The kernel can run a supplied bundle without knowing which program implements
a desktop. Follow the [stock composition](../distribution/index.md#desktop-composition) for that choice.

## Kernel Contracts

[Source](../../../source/kernel/contracts/)


Shared boundary definitions for the experimental userspace syscall ABI
(`user.omg`), page-object mapping geometry (`memory.omg`), framebuffer aperture
validation and pixel-format encoding (`framebuffer.omg`), and lab session
constants (`lab.omg`). Imports no implementations.

## Ownership

The kernel owns boot, machine mechanisms and enforcement. The public ABI lives
in [kernel contracts](../../../source/kernel/contracts). See the [dependency rules](../repository_layout.md#the-dependency-law)
for the pure hardware facts the kernel can consume.
