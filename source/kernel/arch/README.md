# Machine mechanisms

Boot selects a concrete implementation from the two hardware owners:

- [isa/x86_64](isa/x86_64/README.md): translation encoding, CPU profiles,
  interrupt arrival/exception policy, 7-entry Ring-0/Ring-3 GDT + TSS activation
  (`task_state.omg`, `selectors.omg`), checked x86-64 `iretq`/`sysretq`
  privilege exits (`privilege_exit.omg`), 16-byte-aligned `fxsave64`/`fxrstor64`
  round-trip (`fx_state.omg`), x2APIC MSR operations, task-stack geometry
  (`stacks.omg`), saved-register/trap ABI (`context.omg`), boot
  layout/CPU/IDT/TSC policy (`boot_policy.omg`), and inactive user address-space
  policies (`user_memory.omg`).
- [isa/aarch64](isa/aarch64/README.md): guarded EL1 task-stack geometry
  (`stacks.omg`), 800-byte saved-register ABI and EL0/EL1 exception
  classification (`context.omg`), 4-KiB 48-bit translation descriptors, CPU
  profile gating, boot layout, and virtual timer arithmetic (`boot_policy.omg`),
  and inactive EL0 user address-space / 2-MiB leaf-window policies
  (`user_memory.omg`).
- [board/pc](board/pc/README.md): the PC PIC/PIT preparation and acknowledgement
  path, secondary ISA ATA PIO transport policy (`disk.omg`), PS/2 controller
  policy (`keyboard.omg`), VMware/QEMU virtual mouse backdoor policy
  (`vmmouse.omg`), and COM2 serial aperture/IRQ3 policy (`serial.omg`), plus
  shared board register window validation (`board/registers.omg`) and CPU/board
  event vocabulary (`events.omg`).
- [board/pci](board/pci/pci.omg) and [board/virtio](board/virtio/input.omg):
  pure PCI Configuration Mechanism #1 (`0xCF8`/`0xCFC`) header/capability
  decoders, VirtIO 1.0 PCI capability validation, single-page split virtqueue
  geometry, and Linux evdev absolute-tablet event accumulation.
- [board/virt](board/virt/README.md): QEMU `virt` RAM/MMIO identity windows,
  PL011 UART transmit-ready predicate, GICv2 timer PPI 27 routing/EOI register
  policies, and semihosting exit block encoding (`virt.omg`).

The package imports pure hardware facts; it imports neither shared kernel state
nor firmware nor distribution behavior. Boot names the ISA and board mechanisms
it uses. The [Rust arch interface](https://github.com/CathedralOS/Cathedral/blob/103c46f0cfe572ea984cf2e5cd2110105c72985d/source-rs/kernel/arch/README.md)
remains the reference while `uefi_arm64` privileged assembly leaves are pending.

[FRONTIER.md](FRONTIER.md) preserves older proof and implementation notes.
Current verification and compiler compatibility gaps live in
[TASKS_RUST.md](../../../TASKS_RUST.md). Numeric validators do not grant memory
access or installation authority; instruction leaves retain their declared
machine/port authority.
