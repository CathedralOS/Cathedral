# Retained boot record

[handoff.omg](handoff.omg) publishes and receives the copied final map and image
geometry. The producer already owns the granted storage; the consumer checks the
record against its independently transferred roots. Bytes are observations, not
fresh authority. The selected continuation is currently the
[memory lab](../lab/memory/main.omg).

Version 4 appends sixteen pairs of inclusive physical addresses after the
existing final-map buffer. Before the final map acquisition the EFI producer
queries PI DXE GetMemorySpaceMap, copies the ranges reported as uncacheable
memory-mapped I/O and releases the firmware pool. The packet checksum covers
all 32 words. The consumer uses the ranges to qualify the selected EDU BAR
page alongside the active kernel translation. A missing table, rejected map
or failed pool release leaves the ranges empty. Version 4 used 65,944 bytes.

[DXE map acquisition](../firmware/gcd/map.omg) · [Range validation](../../../../contracts/uefi/memory/gcd_inventory.omg)

Version 6 replaces the version 5 resolved interrupt with a source word at
byte 65,944 and up to 16,384 opaque bytes at byte 65,952. The packet occupies
82,336 bytes. Zero means unavailable. A present word binds the byte count to
the root-bus device, function and zero-based PCI pin. The checksum covers
the word and the declared prefix. The remaining capacity never crosses the
device grant. Version 5 packets are rejected.

The [producer](../firmware/ownership/ownership.omg) checks the source's
interrupt mode before sizing the BAR. The [consumer](../lab/memory/mapping/device_window.omg)
checks the coordinates, reserved bits, length and pin mode against independent
post-exit discovery. Only a matching observation can back a read-only
[device grant](../runtime/devices/firmware_snapshot.omg). No interrupt number or
hardware access rights come from the packet.
[Encoding and validation](../../policy/storage/pci_interrupt.omg)
