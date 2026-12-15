# CPU and board mechanisms

[Kernel guide](index.md) · [Specification](../../spec/README.md)

## Machine mechanisms

[Source](../../../source/kernel/arch/)

Boot selects a concrete implementation from the two hardware owners:

- [isa/x86_64](#x86-64-mechanisms): translation encoding, CPU profiles,
  interrupt arrival/exception policy, 7-entry Ring-0/Ring-3 GDT + TSS activation
  (`task_state.omg`, `selectors.omg`), checked x86-64 `iretq`/`sysretq`
  privilege exits (`privilege_exit.omg`), 16-byte-aligned `fxsave64`/`fxrstor64`
  round-trip (`fx_state.omg`), x2APIC MSR operations, task-stack geometry
  (`stacks.omg`), saved-register/trap ABI (`context.omg`), boot
  layout/CPU/IDT/TSC policy (`boot_policy.omg`), and inactive user address-space
  policies (`user_memory.omg`).
- [isa/aarch64](#aarch64-isa-policies): guarded EL1 task-stack geometry
  (`stacks.omg`), 800-byte saved-register ABI and EL0/EL1 exception
  classification (`context.omg`), 4-KiB 48-bit translation descriptors, CPU
  profile gating, boot layout, and virtual timer arithmetic (`boot_policy.omg`),
  and inactive EL0 user address-space / 2-MiB leaf-window policies
  (`user_memory.omg`).
- [board/pc](#pc-board-mechanisms): the PC PIC/PIT preparation and acknowledgement
  path, secondary ISA ATA PIO transport policy (`disk.omg`), PS/2 controller
  policy (`keyboard.omg`), VMware/QEMU virtual mouse backdoor policy
  (`vmmouse.omg`), and COM2 serial aperture/IRQ3 policy (`serial.omg`), plus
  shared board register window validation (`board/registers.omg`) and CPU/board
  event vocabulary (`events.omg`).
- [board/pci](../../../source/kernel/arch/board/pci/pci.omg) and [board/virtio](../../../source/kernel/arch/board/virtio/input.omg):
  pure PCI Configuration Mechanism #1 (`0xCF8`/`0xCFC`) header/capability
  decoders, VirtIO 1.0 PCI capability validation, single-page split virtqueue
  geometry, and Linux evdev absolute-tablet event accumulation.
- [board/virt](#qemu-virt-board): QEMU `virt` RAM/MMIO identity windows,
  PL011 UART transmit-ready predicate, GICv2 timer PPI 27 routing/EOI register
  policies, and semihosting exit block encoding (`virt.omg`).

The package imports pure hardware facts; it imports neither shared kernel state
nor firmware nor distribution behavior. Boot names the ISA and board mechanisms
it uses. The [boot plan](../../../source/kernel/boot/uefi/build.omg) selects the x86-64 implementation.

[FRONTIER.md](../../history/kernel/architecture.md#architecture-prototype-history) preserves older proof and implementation notes.
Current verification and compiler compatibility gaps live in
[TASKS_RUST.md](../../../TASKS_RUST.md). Numeric validators do not grant memory
access or installation authority; instruction leaves retain their declared
machine/port authority.

## x86-64 mechanisms

[Source](../../../source/kernel/arch/isa/x86_64/)

[UEFI inactive table construction](../../../source/kernel/boot/uefi/lab/memory/inactive_builder.omg) starts at `prepare`: reserve aligned
backing, derive the selected address coordinates, populate four tables, and check
the retained result. The x86-64 boot policy implements [CPU profile checks](../../../source/kernel/boot/policy/x86_64-paging/profile.omg),
[numeric path cloning](../../../source/kernel/boot/policy/x86_64-paging/clone.omg) and [walk classification](../../../source/kernel/boot/policy/x86_64-paging/walk.omg).
The [validation entrance](../../../source/kernel/arch/isa/x86_64/memory/validation/validation.omg) checks a complete
four-page candidate before accepting it; descend into endpoint/walk policy,
page images, entry encoding or address geometry. These ordinary values do not
prove that hardware may walk the tables.

[Interrupts](../../../source/kernel/arch/isa/x86_64/interrupts/interrupts.omg) validates the exception floor and its
stack assignments. [task_state.omg](../../../source/kernel/arch/isa/x86_64/interrupts/task_state.omg) and
[selectors.omg](../../../source/kernel/arch/isa/x86_64/interrupts/selectors.omg) own the live 7-entry Ring-0/Ring-3
GDT (`0x08`/`0x10` kernel, `0x18` 64-bit TSS, `0x2b`/`0x33` user) and segment
reloads; [fx_state.omg](../../../source/kernel/arch/isa/x86_64/interrupts/fx_state.omg) owns 16-byte-aligned
`LayoutStorage` `fxsave64`/`fxrstor64` state verification; and
[privilege_exit.omg](../../../source/kernel/arch/isa/x86_64/interrupts/privilege_exit.omg) owns checked `iretq` and
`sysretq` privilege-transition exits. [entry.omg](../../../source/kernel/arch/isa/x86_64/interrupts/entry.omg) owns
the normalized maskable arrival ABI; [fatal.omg](../../../source/kernel/arch/isa/x86_64/interrupts/fatal.omg) owns
the fixed exception diagnostic leaf. The PC timer's vector and EOI remain in
the board owner. [timer.omg](../../../source/kernel/arch/isa/x86_64/timer.omg) contains the separate x2APIC one-shot
operations.

The paging probes exercise numeric policy. Live UEFI qualification verifies the
7-entry Ring-3 GDT, TSS, selectors, `fxsave64`/`fxrstor64` round-trip, and
33-entry exception/timer IDT under QEMU/OVMF; persistent W^X CR3 activation,
live Ring-3 trap return, and SMP remain unfinished.

## PC board mechanisms

[Source](../../../source/kernel/arch/board/pc/)

Start at [timer/timer.omg](../../../source/kernel/arch/board/pc/timer/timer.omg): `prepare_masked` remaps and masks
both PICs, then programs the PIT's fixed bootstrap rate. Its role/gate checks
select the PC vector while using the CPU owner's stack policy.

[Pic](../../../source/kernel/arch/board/pc/timer/pic.omg) and [PIT](../../../source/kernel/arch/board/pc/timer/pit.omg) are the bounded port-operation
leaves. [root.omg](../../../source/kernel/arch/board/pc/timer/root.omg) settles an interrupt through the PIC after
using the x86 arrival contract. Preparation does not install an IDT, publish a
stack, unmask the IRQ or enable interrupts. These remain staged prototypes;
see the [recorded frontier](../../history/kernel/architecture.md#architecture-prototype-history).

The [I/O APIC redirection helpers](../../../source/kernel/arch/board/pc/ioapic.omg) encode fixed physical delivery
from a controller's GSI base and observed version, a firmware route, a
caller-allocated vector and one destination APIC ID. The caller masks and
re-reads an existing entry before retargeting, writes the high destination and
masked low word, then unmasks after interrupt ownership is established.

## AArch64 ISA policies

[Source](../../../source/kernel/arch/isa/aarch64/)

Pure-Omega AArch64 EL1/EL0 architecture policies mirrored from
`source-rs/kernel/arch/isa/aarch64/`:

- [stacks.omg](../../../source/kernel/arch/isa/aarch64/stacks.omg): guarded 64-KiB EL1 kernel task stack slots at
  `0x0000_0100_0000_0000` (2-MiB stride, 64 slots, low/high guard pages).
- [context.omg](../../../source/kernel/arch/isa/aarch64/context.omg): 800-byte 16-byte-aligned saved-register ABI
  matching `entry.S`, initial EL1h/EL0t contexts, Cathedral AArch64 syscall
  argument extraction (`x8`, `x0..x2`), and synchronous/IRQ/BRK/SVC trap
  classification.
- [boot_policy.omg](../../../source/kernel/arch/isa/aarch64/boot_policy.omg): 4-KiB 48-bit stage-1 translation
  descriptors, EL1/40-bit-PA/4-KiB-granule CPU profile gating, `MAIR_EL1` /
  `TCR_EL1` / `SCTLR_EL1.M|WXN` configuration, W^X kernel image leaf flags
  (preserving `UXN` while clearing `PXN` only for executable sections),
  boot virtual layout geometry, and overflow-safe `CNTVCT_EL0` microsecond
  conversion + 100 Hz virtual timer reload.
- [user_memory.omg](../../../source/kernel/arch/isa/aarch64/user_memory.omg): EL0 page and contiguous region flags
  (always `PXN`), descriptor sealing, 48-bit user VA bounds checks, 2-MiB
  leaf-table window splitting and reservation counting, framebuffer refusal,
  and single-CPU `ENTRY_ROOT`/`RETURN_ROOT` session state transitions.

Instruction leaves (`ttbr0_el1`, `vbar_el1`, `eret`, `dc cvau`, `ic iallu`)
await Omega's `uefi_arm64` target and AArch64 privileged assembly catalog.

## QEMU virt board

[Source](../../../source/kernel/arch/board/virt/)

Fixed QEMU `virt` board parameters and register policies mirrored from
`source-rs/kernel/arch/board/virt/`:

- [virt.omg](../../../source/kernel/arch/board/virt/virt.omg): physical RAM and MMIO identity windows
  (`[0, 0x4000_0000)` Device-nGnRnE, `[0x4000_0000, 0x8000_0000)` Normal RAM),
  PL011 UART transmit-ready predicate, GICv2 distributor/CPU interface register
  offsets and timer PPI 27 routing/acknowledgement helpers, and QEMU
  semihosting `SYS_EXIT_EXTENDED` exit block encoding.

No PC transports (`keyboard`, `disk`, `vmmouse`, or `COM2`) exist on this board.
Descriptor encoding and MMIO activation remain with the AArch64 ISA owner.
