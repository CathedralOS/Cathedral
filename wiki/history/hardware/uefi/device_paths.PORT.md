# Device path inspection

Status is **tested** on Linux x86-64. [device_paths.omg](../../../../source/platform/libraries/uefi/paths/device_paths.omg)
inspects caller-owned byte slices and returns offsets in that snapshot.
It performs no protocol discovery or firmware calls.

## Source and deviations

Modified from [rust-osdev/uefi-rs](https://github.com/rust-osdev/uefi-rs/tree/c0facddf9ba42b74906a37fca2869e6cdbc8da6a/uefi/src/proto/device_path)
at `c0facddf9ba42b74906a37fca2869e6cdbc8da6a`, copyright (c) The uefi-rs
contributors, [MIT OR Apache-2.0](../../../../licenses/rust-osdev/uefi-rs/uefi).
UEFI 2.10 §§10.2 and 10.3 define the node header, end nodes and media
file path. The [raw contract](../../../../source/contracts/uefi/raw/media/device_path.omg)
provides types and constants. [console_helpers.omg](../../../../source/platform/libraries/uefi/text/console_helpers.omg)
decodes the two length bytes.

| Upstream under uefi/src/proto/device_path | Omega equivalent |
| --- | --- |
| mod.rs, DevicePathHeader and DevicePathNode slice conversions, type, length, payload and end tests | `node` checks the header and entire node before returning type, kind and payload range `[payload, next)`. |
| mod.rs, DevicePath::size_in_bytes_from_slice and slice conversion | `inspect` in Prefix mode stops after EndEntire. Exact mode also rejects trailing bytes. |
| mod.rs, node and instance iteration | Start at zero and repeat at the returned next offset. Instance mode includes its terminator in the extent and excludes it from the node count. Whole-path node counts include EndInstance. |
| device_path_gen.rs, media::FilePath type conversion and path_name | `file_path` checks type and payload and decodes one [UCS-2 string](text.PORT.md) into caller-owned storage. |

The Rust pointer conversions require live, readable storage through the
end marker. Omega walks a bounded slice and allows at most one iteration
per four input bytes. It requires four-byte end nodes with known subtypes.
Other node types remain opaque. Framing success alone says nothing about
individual node payloads. File names are checked separately, without path
normalization or any filesystem authority. Pointer conversion, ownership
traits and protocol-backed utilities are omitted.

## Verification

The [native vectors](../../../../tools/uefi-data-canary/paths.omg) retain
the original two 18-byte instances, payload bytes and five-node path
walk. They reject all 36 shorter input prefixes and exercise invalid
lengths, a 257-byte node, an unknown end subtype, trailing data and
missing terminators. The original pointer panic tests become typed
length failures. An odd-offset media path checks a non-ASCII character
and rejects a missing NUL even with a following end node.

Both Omega 51901d1fca68 and 7c4e09cba19 passed. Rust 1.100.1 passed
the nine upstream module tests, including the Rust-only ownership test.

```sh
omega build --target linux_x86_64 --build-dir build/uefi-data tools/uefi-data-canary/build.omg
build/uefi-data/omega-program
cd reference_code/rust-osdev/uefi-rs
cargo test -p uefi --locked --lib --features alloc -- proto::device_path::tests
```

| Pinned file | SHA-256 |
| --- | --- |
| mod.rs | `7a03b321c0c60ca8003b075592b4aabb395efd074c8067e5eb170befe2e33425` |
| device_path_gen.rs | `4755d55b895eeab3a744a970e342edbb0423a552deccf5d47aa70ac180caf871` |
