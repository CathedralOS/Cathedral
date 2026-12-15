# Firmware access

[Platform guide](index.md) · [Specification](../../spec/README.md)

## Optional ACPI compatibility driver

[Source](../../../source/platform/drivers/firmware/acpi/)

[Native entry](../../../source/platform/drivers/firmware/acpi/native/main.omg) receives an ordinary device grant, copies the
table through [snapshot reads](../../../source/platform/drivers/firmware/acpi/native/snapshot.omg), drops the grant and asks
the [Q35 resolver](../../../source/platform/libraries/acpi/q35_routing/endpoint.omg) to
interpret the firmware table. The process returns an observed global system
interrupt number to its owner. A failed read or unsupported table yields an
error. The owner also checks for abnormal process termination.

### Current scope

The [EDU test composition](../../../tools/boot-harness-rs/profiles/edu-window.json)
starts the driver under a [lab supervisor](../../../source/distribution/lab/edu/native/main.omg).
The stock desktop omits it. Device ID 2 exposes only a snapshot for the
unique Q35 EDU function. The kernel checks the controller and the register
mapping separately. Nothing here programs a route, waits for hardware
interrupts or exposes an AML method interface to applications.

| Byte offset | Read-only input |
| --- | --- |
| 0, 1, 2 | Root-bus device, function and zero-based interrupt pin |
| 3, 4 | Little-endian DSDT byte count, 37 through 16,384 |
| 5 onward | Exactly that many DSDT bytes, including the header |

The [kernel aperture](../../../source/kernel/boot/uefi/runtime/devices/firmware_snapshot.omg)
uses existing byte reads. The snapshot carries no physical access rights.
The resolver checks the table again and supports a bounded Q35 subset with
wildcard PCI functions. It cannot perform hardware Operation Region access.
See the [firmware contract](../../spec/boot/firmware_compatibility.md)
for the rules on any future expansion.
