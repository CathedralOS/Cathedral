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
- [board/pc](board/pc/README.md): the PC PIC/PIT preparation and acknowledgement
  path, secondary ISA ATA PIO transport policy (`disk.omg`), PS/2 controller
  policy (`keyboard.omg`), VMware/QEMU virtual mouse backdoor policy
  (`vmmouse.omg`), and COM2 serial aperture/IRQ3 policy (`serial.omg`), plus
  shared board register window validation (`board/registers.omg`) and CPU/board
  event vocabulary (`events.omg`).

The package imports pure hardware facts; it imports neither shared kernel state
nor firmware nor distribution behavior. It does not provide a pretend multi-ISA
facade: only this x86-64 prototype exists. Boot names the mechanism it uses. The
[Rust arch interface](../../../source-rs/kernel/arch/README.md) is the reference
for a future shared interface when another implementation actually needs it.

[FRONTIER.md](FRONTIER.md) preserves older proof and implementation notes.
Current verification and compiler compatibility gaps live in
[TASKS_RUST.md](../../../TASKS_RUST.md). Numeric validators do not grant memory
access or installation authority; instruction leaves retain their declared
machine/port authority.
