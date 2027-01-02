# UEFI table producer/consumer fixtures — UEFI-010

Status: **tested** for the fixed byte image and an independently compiled
x86-64 native producer and consumer. Independently authored Cathedral fixtures;
no Rust implementation or firmware image is copied. Numeric geometry comes from
the pinned UEFI table corpus documented in
[tables.PORT.md](../uefi-contracts/raw/machine/tables.PORT.md). Its upstream pin,
UEFI specification references and cross-target Rust measurements remain the
authority for those geometry expectations.

## Implemented and checked

`table_images.omg` produces one initialized 376-byte little-endian boot-services
image. It includes the 24-byte header, all 44 slot positions, a zero reserved
slot, and two inert mock identifiers at offsets 240 and 248. The header includes
a fixed-image CRC32. The byte oracle comes from the historical independent reconstruction with
Python `struct` and `zlib`, using the pinned table vectors for geometry.

The Omega producer [calculates the CRC](../../../../source/platform/libraries/uefi/tables/checksums.omg) after writing the
body. The consumer checks the fixed header and decodes bounded slot indices.
`mock_header_matches` compares the fixture's header fields. The mock Stall
consumer additionally recomputes the checksum over the declared extent
before accepting a slot. Slot numbers are bounded by a contract.
The independent golden fixture still checks every byte. Raw integer tokens
never become pointers or authority.

### Checksum implementation

The hosted CalculateCrc32 implementation uses the polynomial in the
[raw table contract](../../../../source/contracts/uefi/raw/tables.omg) with reflected
input and output. UEFI 2.11 §4.2 defines EFI_TABLE_HEADER and §7.5 defines
the miscellaneous Boot Services. Empty service input returns
EFI_INVALID_PARAMETER. For tables, HeaderSize must be at least 24 bytes
and fit the input. Bytes 16 through 19 count as zero during calculation.
Sealing writes only those four bytes. A checksum tests integrity against
accidental corruption. It grants no trust in a producer or its slots.

Omega 51901d1fca68 and 7c4e09cba19 passed the native table-image suite.
The check value for `123456789` is 0xcbf43926. The 376-byte image CRC is
472562399. Changing its last byte leaves the header comparison true and
makes the consumer reject the body. Recomputing the changed CRC, restoring
the byte and recomputing again recovers the full golden image. A separate
32-byte extent test checks the last included and first excluded byte,
checksum corruption and unchanged storage after invalid sizes.
This is the hosted algorithm only. Service slot 40 has no live binding.

`mock_stall` returns success through one million microseconds and invalid
parameter above that artificial limit. `consume_mock_stall` requires the
expected fixture header and token before returning that mock result; it returns
unsupported otherwise. The pure monotonic mock returns the next integer or
out-of-resources at u64 maximum. These are explicit test policies, not claims
about firmware timing, counter persistence or the full UEFI service semantics.

### Publishing x64 tables

The independently authored [producer](../../../../source/platform/libraries/uefi/tables/firmware_tables.omg) writes the UEFI
2.11 chapter 4 header over a caller-initialized x64 System Table, Boot
Services or Runtime Services body. It accepts the exact 120, 376 and 136
byte layouts from the raw contract, checks the reserved boot slot, and
uses the UEFI 2.0 minimum shared with Cathedral. The fixed boot image uses
the same writer and still matches the independent golden bytes.

For the successful exit path (§7.4.6), the producer checks the System
Table before clearing all six console fields and BootServices and sealing
the new CRC. The [hosted check](../../../../tools/checks/uefi/table-image/published.omg)
compares every body byte before and after exit. It also exercises wrong
sizes, signatures, reserved fields, revisions, corruption and repeated
exit. The bundled UEFI target's `integrity::validate_table`, used by
`validate_system_table` on physical entry, independently accepted the
published bytes on Omega `51901d1fca68` and `7c4e09cba19`. The test supplies
ordinary bytes. No address is resolved or service invoked by this check.

### Publishing linked service tables

[provider_tables.omg](../../../../source/platform/libraries/uefi/tables/provider_tables.omg) links the three x64 images at
aligned, disjoint locations in a hosted model. Initialize the bodies first.
Boot slots 4, 16, 26 and 37 must be populated for the four modeled services
and reserved slot 17 must be zero. Publication checks these inputs before
writing either link, then seals all three tables at one revision.

Map reads, exit and protocol discovery recheck the links, complete headers,
CRCs and required slots. The Loaded Image record uses the same System Table
location. These are producer consistency checks. They do not confer memory
access, establish callable bindings or change Cathedral's minimum
[consumer admission rules](../../../spec/boot/uefi_boot_services.md#table-admission).

The [linked cases](../../../../tools/checks/uefi/table-image/published.omg)
passed with Omega 51901d1fca68 and 7c4e09cba19. The target validator accepted
all three images, including a link at 4 GiB. A separately valid Boot
Services table at another revision failed the combined check. Other controls
covered overlapping, unaligned, zero and wrapping locations, a missing service,
a reserved slot and a changed link with a recomputed CRC. The hosted data
suite also checks refusal before publication and after table corruption.

### Map generation and exit

[map_services.omg](../../../../source/platform/libraries/uefi/services/map_services.omg) implements the provider-side data
operations for slots 4 and 26 (UEFI 2.11 §§7.2.3 and 7.4.6). Start with a
fresh State, select Active, set its image identifier, publish linked tables and
install a complete nonempty version-1 map. Each accepted replacement copies
the original order and extensions, advances the key without wrapping and
invalidates the previous snapshot. Invalid replacements leave the current
generation intact. Only a successful read exposes the current key. Small
buffers receive EFI_BUFFER_TOO_SMALL and the exact required size.

Exit checks the image and issued generation before detaching boot services.
Stale keys return EFI_INVALID_PARAMETER. A fresh snapshot allows retry.
Success ends all three operations. Unavailable represents a local refusal,
including calls after exit and a damaged System Table. This bounded producer
has no allocator, event notifications or live firmware callbacks. Its
caller-owned state cannot replace the target's linear boot session.

The [hosted cases](../../../../tools/checks/uefi/data/exit.omg) passed with
Omega 51901d1fca68 and 7c4e09cba19 using the [memory map commands](memory_maps.PORT.md#verification).
They include Cathedral's 16 KiB to 64 KiB retry, a one-byte-short buffer,
descriptor decoding, extension-only changes, key exhaustion, wrong image,
corruption, stale and unissued keys, retry and repeated exit.

### Protocol discovery and exit retry

The [provider](../../../../source/platform/libraries/uefi/services/protocols.omg) implements the discovery decisions in
HandleProtocol and LocateProtocol with null registration (UEFI 2.11 §7.3)
for one root EFI application, its device and an optional graphics output.
It compares all GUID fields against the raw contract. A zero handle
denotes absence. Invalid handles, an unsupported protocol on a known
handle and an absent protocol have separate status codes.

Loaded Image (§9.1) returns the 96-byte x64 record with revision 0x1000,
System Table, device, image range and loader memory types. The provider
refuses wrapping or empty ranges. It leaves optional fields zero.
File system and graphics results describe matched handles only. None
of these results supply pointers, open files or configure a display.

The first exit attempt leaves Active even if the key is stale. In
ExitRetry, protocol discovery stays unavailable across a fresh map read.
Success retires the map operations as well. This models the
[phase restrictions](../../../spec/boot/uefi_entry_handoff.md#firmware-access-during-the-boot-phase)
in ordinary data. Only the target's linear session enforces live authority.

The [native test](../../../../tools/checks/uefi/data/protocols.omg)
checks discovery from image to ESP, absent and present display, changed
GUID tail byte, wrong handle, image bounds and retry through successful
exit. It passed in the UEFI data suite on 51901d1fca68 and 7c4e09cba19.

## Native x86-64 check

The [hosted fixture](../../../../tools/checks/uefi/table-image/main.omg)
checks all 376 bytes, the first, reserved, populated and last slots, the stall
boundaries, a malformed header and counter overflow. A negative control
changes the last byte and requires the byte oracle to detect it. The same
executable selects the raw 45-field `BootServicesX64Layout` and checks its
376-byte size and 8-byte alignment.

Run from the Cathedral checkout using Omega on Linux x86-64:

```sh
omega --target linux_x86_64 --build-dir build/uefi-table-canary tools/checks/uefi/table-image/build.omg
build/uefi-table-canary/omega-program
```

## Native service dispatch

The [producer](../../../../tools/checks/uefi/table-image/producer/main.omg)
exports a read-only 376-byte PE table with a private callback at byte 48, the
fourth Boot Services slot. The [consumer](../../../../tools/checks/uefi/table-image/consumer/main.omg)
independently lays out the header and all 44 positions, checks the size,
revision, signature and adjacent and terminal slots, then calls the named
`FreePages` field using Cathedral's x86-64 UEFI table-service calling policy.
The mock checks its two arguments and returns either success or
`EFI_INVALID_PARAMETER`. No pages are freed. The relocated native table uses a
zero CRC field. The fixed-image fixture above covers its own CRC separately.

The [host](../../../../tools/checks/uefi/table-image/host/main.omg) loads the
producer DLL, obtains its exported table and passes it to the consumer DLL.
The host keeps the producer loaded through the calls. Its process exit code
is 0 on success, 1 for a layout mismatch, 2 for an incorrect service response,
3 for a missing producer and 4 for a missing export. Changing the mock to
accept a page count of three instead of two returned 2 with the same consumer.
All three programs used Omega `3b822fb2e60` targeting Windows x86-64 and ran
under Wine 10.0.

From a Linux checkout with Omega and Wine on the path:

```sh
for part in producer consumer host; do
    omega build --target windows_x86_64 --build-dir "build/uefi-table-$part" \
        "tools/checks/uefi/table-image/$part/build.omg" || exit 1
done
cp build/uefi-table-producer/cathedral_mock_boot.dll build/uefi-table-host/
cp build/uefi-table-consumer/cathedral_boot_consumer.dll build/uefi-table-host/
(cd build/uefi-table-host && wine ./cathedral_boot_fixture_host.exe)
```

On Windows the same three build commands produce DLLs and an executable that
can be placed together and run directly.
