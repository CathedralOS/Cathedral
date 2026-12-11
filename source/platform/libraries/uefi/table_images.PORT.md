# UEFI table producer/consumer fixtures — UEFI-010

Status: **tested** for the pure fixed byte-image model; **open** for native
producer/consumer ABI compatibility. Independently authored Cathedral fixtures;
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

## Remaining native ABI coverage

A separately compiled consumer still needs to call a mock service through a
producer-emitted native table slot under the x86-64 UEFI calling convention.
The pure fixture's integer tokens do not exercise callback selection, placement
or invocation. Omega supports declared private callback field destinations. The
fixture still needs a producer registration contract, a lifetime for its table,
and an independent consumer that checks the returned status.
