# x86-64 mechanisms

[UEFI inactive table construction](../../../boot/uefi/lab/memory/inactive_builder.omg) starts at `prepare`: reserve aligned
backing, derive the selected address coordinates, populate four tables, and check
the retained result. The x86-64 boot policy implements [CPU profile checks](../../../boot/policy/x86_64-paging/profile.omg),
[numeric path cloning](../../../boot/policy/x86_64-paging/clone.omg) and [walk classification](../../../boot/policy/x86_64-paging/walk.omg).
The [validation entrance](memory/validation/validation.omg) checks a complete
four-page candidate before accepting it; descend into endpoint/walk policy,
page images, entry encoding or address geometry. These ordinary values do not
prove that hardware may walk the tables.

[Interrupts](interrupts/interrupts.omg) validates the exception floor and its
stack assignments. [task_state.omg](interrupts/task_state.omg) and
[selectors.omg](interrupts/selectors.omg) own the live 7-entry Ring-0/Ring-3
GDT (`0x08`/`0x10` kernel, `0x18` 64-bit TSS, `0x2b`/`0x33` user) and segment
reloads; [fx_state.omg](interrupts/fx_state.omg) owns 16-byte-aligned
`LayoutStorage` `fxsave64`/`fxrstor64` state verification; and
[privilege_exit.omg](interrupts/privilege_exit.omg) owns checked `iretq` and
`sysretq` privilege-transition exits. [entry.omg](interrupts/entry.omg) owns
the normalized maskable arrival ABI; [fatal.omg](interrupts/fatal.omg) owns
the fixed exception diagnostic leaf. The PC timer's vector and EOI remain in
the board owner. [timer.omg](timer.omg) contains the separate x2APIC one-shot
operations.

The paging probes exercise numeric policy. Live UEFI qualification verifies the
7-entry Ring-3 GDT, TSS, selectors, `fxsave64`/`fxrstor64` round-trip, and
33-entry exception/timer IDT under QEMU/OVMF; persistent W^X CR3 activation,
live Ring-3 trap return, and SMP remain unfinished.
