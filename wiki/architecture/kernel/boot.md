# Boot and handoff

[Kernel guide](index.md) · [Specification](../../spec/README.md)

Start at [efi_main](../../../source/kernel/boot/uefi/main.omg). Follow [firmware ownership](../../../source/kernel/boot/uefi/firmware/firmware.omg)
through firmware exit and into [memory setup](../../../source/kernel/boot/uefi/lab/memory/main.omg). That
continuation installs [interrupt handlers](../../../source/kernel/boot/uefi/lab/memory/install.omg). The
[timer loop](../../../source/kernel/boot/uefi/runtime/interrupts/timer.omg) enters [bundle execution](../../../source/kernel/boot/uefi/runtime/execution/session_loop.omg)
for a supplied initial program. [Core](core.md#shared-kernel-mechanisms) owns the
machine-independent policy.

## Firmware ownership

[Source](../../../source/kernel/boot/uefi/firmware/)

[firmware.omg](../../../source/kernel/boot/uefi/firmware/firmware.omg) greets through the firmware console, discovers the
loaded-image geometry and enters [ownership](../../../source/kernel/boot/uefi/firmware/ownership/ownership.omg). That
transaction keeps the reported image immutable across the first exit attempt
and the retry. Each attempt refreshes the map and key together. After a
successful exit, [admission](../../../source/kernel/boot/uefi/firmware/post_exit/admission.omg)
consumes the finalized map and checks the image and storage geometry. The
[selected providers](../../../source/kernel/boot/policy/geometry/roots.omg)
return a read-only image mapping and a separate writable, vacant region.
Only the latter enters the [allocator](../../../source/kernel/boot/policy/allocation/storage.omg).
The producer compares both ranges with the earlier audit before publishing.

The [memory-map package](../../../source/kernel/boot/uefi/firmware/memory_map/firmware_root.omg)
checks the retained map against the transferred ranges after handoff. A copy
of the map can verify geometry but cannot confer ownership.

## Retained boot record

[Source](../../../source/kernel/boot/uefi/handoff/)

[handoff.omg](../../../source/kernel/boot/uefi/handoff/handoff.omg) publishes and receives the copied final map and image
geometry. The producer already owns the granted storage; the consumer checks the
record against its independently transferred roots. Bytes are observations, not
fresh authority. The selected continuation is currently the
[memory lab](../../../source/kernel/boot/uefi/lab/memory/main.omg).

Version 4 appends sixteen pairs of inclusive physical addresses after the
existing final-map buffer. Before the final map acquisition the EFI producer
queries PI DXE GetMemorySpaceMap, copies the ranges reported as uncacheable
memory-mapped I/O and releases the firmware pool. The packet checksum covers
all 32 words. The consumer uses the ranges to qualify the selected EDU BAR
page alongside the active kernel translation. A missing table, rejected map
or failed pool release leaves the ranges empty. Version 4 used 65,944 bytes.

[DXE map acquisition](../../../source/kernel/boot/uefi/firmware/gcd/map.omg) · [Range validation](../../../source/contracts/uefi/memory/gcd_inventory.omg)

Version 6 replaces the version 5 resolved interrupt with a source word at
byte 65,944 and up to 16,384 opaque bytes at byte 65,952. The packet occupies
82,336 bytes. Zero means unavailable. A present word binds the byte count to
the root-bus device, function and zero-based PCI pin. The checksum covers
the word and the declared prefix. The remaining capacity never crosses the
device grant. Version 5 packets are rejected.

The [producer](../../../source/kernel/boot/uefi/firmware/ownership/ownership.omg) checks the source's
interrupt mode before sizing the BAR. The [consumer](../../../source/kernel/boot/uefi/lab/memory/mapping/device_window.omg)
checks the coordinates, reserved bits, length and pin mode against independent
post-exit discovery. Only a matching observation can back a read-only
[device grant](../../../source/kernel/boot/uefi/runtime/devices/firmware_snapshot.omg). No interrupt number or
hardware access rights come from the packet.
[Encoding and validation](../../../source/kernel/boot/policy/storage/pci_interrupt.omg)

## Post-handoff memory lab

[Source](../../../source/kernel/boot/uefi/lab/memory/)

[main.omg](../../../source/kernel/boot/uefi/lab/memory/main.omg) defines `Kernel::start(image, initial_storage)`. It creates a zero-initialized local `KernelState` and lends it to `Kernel::enter`, which checks the context and copied handoff, splits and rejoins storage, tests resident memory, builds a page and page tables, captures firmware paging, and runs and retires a temporary mapping. Any failure retains all owned roots and children in its idle state.

The [word test](../../../source/kernel/boot/policy/geometry/word.omg) moves
the resident value out and rejoins the vacant regions. The
[pair test](../../../source/kernel/boot/policy/allocation/pair.omg) keeps
both words and the remaining storage under separate owners.
[page.omg](../../../source/kernel/boot/uefi/lab/memory/page.omg) handles aligned page ownership.
The coordinator in [mapping/mapping.omg](../../../source/kernel/boot/uefi/lab/memory/mapping/mapping.omg) coordinates the temporary mapping—delegating firmware-table walks to [firmware/firmware.omg](../../../source/kernel/boot/uefi/lab/memory/mapping/firmware/firmware.omg), hardware table ownership to [custody.omg](../../../source/kernel/boot/uefi/lab/memory/mapping/custody.omg), CR3 switching and retirement to [activation.omg](../../../source/kernel/boot/uefi/lab/memory/mapping/activation.omg), and destination checks to [region.omg](../../../source/kernel/boot/uefi/lab/memory/mapping/region.omg).

[diagnostics/markers.omg](../../../source/kernel/boot/uefi/lab/memory/diagnostics/markers.omg) writes fixed COM1 marker strings while the coordinator handles polling, timeouts, and stage success. Splitting the remaining coordinator into stage continuations and removing repeated UART waits stays pending until after compiler qualification. This lab is neither normal Rust process startup nor an Omega scheduler.

## Bootstrap interrupts

[Source](../../../source/kernel/boot/uefi/runtime/interrupts/)

This package installs 32 exception handlers, three hardware IRQ handlers and
three software entries. The smoke test then
wakes ordinary kernel code on eight advancing ticks. It runs after the memory
and segment checks in the [kernel continuation](../../../source/kernel/boot/uefi/lab/memory/main.omg).

[Installation](../../../source/kernel/boot/uefi/lab/memory/install.omg) disables maskable interrupts,
remaps the PIC, masks all lines and programs the PIT before publishing the IDT.
It initializes the table and shared context, then passes the exact handlers
to the [registrar](../../../source/kernel/boot/uefi/runtime/interrupts/registrar.omg).
The registrar checks all 38 entries before publishing the table. Its selected
calling policy matches each handler to the destination that requested it.
Only the event loop receives the exclusive work state with the prepared
timer provider. It unmasks IRQ0 once the table is live.

The [timer handler and event loop](../../../source/kernel/boot/uefi/runtime/interrupts/timer.omg) have separate jobs. The handler
records a tick, publishes pending work and acknowledges the controller. The
ordinary loop claims that work and checks that time advanced before printing
each dot. After eight dots it prints `Timer wakes 8`. Follow [the session loop](../../../source/kernel/boot/uefi/runtime/execution/session_loop.omg)
for a supplied bundle.
Interrupt masking around the claim and `sti; hlt` closes the lost-wake window.

[Fatal exceptions](../../../source/kernel/boot/uefi/runtime/interrupts/entries/fatal.omg) record their vector and stop.
The [returning traps](../../../source/kernel/boot/uefi/runtime/interrupts/traps.omg)
on vectors 0, 6, 13 and 14 and the three software entries consume their own
acknowledgements without a device command. Each hardware IRQ handler sends
one master PIC end-of-interrupt command before settling its acknowledgement.
The [calling policies](../../../source/kernel/boot/uefi/runtime/interrupts/entries/calling.omg)
describe stack and state use. The architecture package owns the timer's
returning policy.

The installation never returns. Its caller retains the boot memory owners and
task-state storage; installation retains the interrupt table and shared context.
Nonzero canaries surround the table, context and interrupt stacks. Boot
validation must compare those values to detect corruption. The compiler must
retain the owners and prove the exact callback and entry contracts before an
image is admitted.

CPU setup and PIC/PIT operations belong to `kernel/arch`; reusable tick/wake
state belongs to `kernel/core`. Boot composes them here without making those
packages depend on firmware.
