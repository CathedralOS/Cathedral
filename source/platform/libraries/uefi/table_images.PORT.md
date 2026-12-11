# UEFI table producer/consumer fixtures — UEFI-010

Status: **tested** for the fixed byte image and an independently compiled
x86-64 native producer and consumer. Independently authored Cathedral fixtures;
no Rust implementation or firmware image is copied. Numeric geometry comes from
the pinned UEFI table corpus documented in
[tables.PORT.md](../../../contracts/uefi/raw/tables.PORT.md). Its upstream pin,
UEFI specification references and cross-target Rust measurements remain the
authority for those geometry expectations.

## Implemented and checked

`table_images.omg` produces one initialized 376-byte little-endian boot-services
image. It includes the 24-byte header, all 44 slot positions, a zero reserved
slot, and two inert mock identifiers at offsets 240 and 248. The header includes
a fixed-image CRC32. The byte oracle comes from the historical independent reconstruction with
Python `struct` and `zlib`, using the pinned table vectors for geometry.

The Omega consumer checks the fixed header and decodes bounded slot indices.
`mock_header_matches` compares this fixture's header fields; it is not a general
CRC validator or firmware admission routine. The full-image test supplies the
separate check that all body bytes match. Slot numbers are bounded by a contract.
Raw integer tokens never become pointers or authority.

`mock_stall` returns success through one million microseconds and invalid
parameter above that artificial limit. `consume_mock_stall` requires the
expected fixture header and token before returning that mock result; it returns
unsupported otherwise. The pure monotonic mock returns the next integer or
out-of-resources at u64 maximum. These are explicit test policies, not claims
about firmware timing, counter persistence or the full UEFI service semantics.

## Native x86-64 check

The [hosted fixture](../../../../tools/uefi-table-image-canary/main.omg)
checks all 376 bytes, the first, reserved, populated and last slots, the stall
boundaries, a malformed header and counter overflow. A negative control
changes the last byte and requires the byte oracle to detect it. The same
executable selects the raw 45-field `BootServicesX64Layout` and checks its
376-byte size and 8-byte alignment.

Run from the Cathedral checkout using Omega on Linux x86-64:

```sh
omega --target linux_x86_64 --build-dir build/uefi-table-canary tools/uefi-table-image-canary/build.omg
build/uefi-table-canary/omega-program
```

## Native service dispatch

The [producer](../../../../tools/uefi-table-image-canary/producer/main.omg)
exports a read-only 376-byte PE table with a private callback at byte 48, the
fourth Boot Services slot. The [consumer](../../../../tools/uefi-table-image-canary/consumer/main.omg)
independently lays out the header and all 44 positions, checks the size,
revision, signature and adjacent and terminal slots, then calls the named
`FreePages` field using Cathedral's x86-64 UEFI table-service calling policy.
The mock checks its two arguments and returns either success or
`EFI_INVALID_PARAMETER`. No pages are freed. The relocated native table uses a
zero CRC field. The fixed-image fixture above covers its own CRC separately.

The [host](../../../../tools/uefi-table-image-canary/host/main.omg) loads the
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
    omega --target windows_x86_64 --build-dir "build/uefi-table-$part" \
        "tools/uefi-table-image-canary/$part/build.omg" || exit 1
done
cp build/uefi-table-producer/cathedral_mock_boot.dll build/uefi-table-host/
cp build/uefi-table-consumer/cathedral_boot_consumer.dll build/uefi-table-host/
(cd build/uefi-table-host && wine ./omega-program.exe)
```

On Windows the same three build commands produce DLLs and an executable that
can be placed together and run directly.
