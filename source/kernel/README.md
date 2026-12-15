# Kernel

Start at [efi_main](boot/uefi/main.omg) for a cold boot. It checks the firmware
tables before passing the live session to [firmware discovery](boot/uefi/firmware/firmware.omg).
The [UEFI handoff](boot/uefi/README.md) explains which state survives firmware exit.

| If you came from | Follow |
| --- | --- |
| A task making a call | [ABI](contracts/README.md) → [trap entry](boot/uefi/runtime/interrupts/traps.omg) → [runtime](../../wiki/architecture/kernel/runtime.md) |
| A process launch | [Image admission](core/user_tasks/program.omg) → [task policy](core/user_tasks/README.md) |
| An authority or scheduling question | [Core](core/README.md) separates shared policy from CPU state |
| A CPU or board operation | [Architecture](arch/README.md) selects the machine mechanisms |

The kernel can run a supplied bundle without knowing which program implements
a desktop. Follow the [stock composition](../distribution/README.md) for that choice.
