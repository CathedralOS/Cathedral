# PC board mechanisms

Start at [timer/timer.omg](timer/timer.omg): `prepare_masked` remaps and masks
both PICs, then programs the PIT's fixed bootstrap rate. Its role/gate checks
select the PC vector while using the CPU owner's stack policy.

[Pic](timer/pic.omg) and [PIT](timer/pit.omg) are the bounded port-operation
leaves. [root.omg](timer/root.omg) settles an interrupt through the PIC after
using the x86 arrival contract. Preparation does not install an IDT, publish a
stack, unmask the IRQ or enable interrupts. These remain staged prototypes;
see the [recorded frontier](../../FRONTIER.md).

The [I/O APIC redirection helpers](ioapic.omg) encode fixed physical delivery
from a controller's GSI base and observed version, a firmware route, a
caller-allocated vector and one destination APIC ID. The caller masks and
re-reads an existing entry before retargeting, writes the high destination and
masked low word, then unmasks after interrupt ownership is established.
