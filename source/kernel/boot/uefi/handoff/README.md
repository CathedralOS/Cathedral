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
or failed pool release leaves the ranges empty. The packet is 65,944 bytes.

[DXE map acquisition](../firmware/gcd/map.omg) · [Range validation](../../../../contracts/uefi/memory/gcd_inventory.omg)
