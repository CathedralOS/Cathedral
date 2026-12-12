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

Version 5 appends one checksummed word at byte 65,944. The packet is now
65,952 bytes. A zero word means the route is unavailable. A present word
records the root-bus device and function, zero-based PCI interrupt pin and
32-bit GSI. Boot records the route before sizing the BAR. The consumer matches
the coordinates against its independent post-exit discovery, rejects reserved
bits and can distinguish GSI zero from an absent route. Routing an interrupt
and granting a driver access are separate operations.
[Encoding and validation](../../policy/storage/pci_interrupt.omg)
