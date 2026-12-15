# USB setup and receive data

Status is **tested** on Linux x86-64. [usb.omg](../../../../source/platform/libraries/uefi/services/usb.omg) and the
[native tests](../../../../tools/checks/uefi/data/usb.omg) translate
selected behavior from [rust-osdev/uefi-rs, uefi/src/proto/usb/io.rs](https://github.com/rust-osdev/uefi-rs/blob/c0facddf9ba42b74906a37fca2869e6cdbc8da6a/uefi/src/proto/usb/io.rs)
at `c0facddf9ba42b74906a37fca2869e6cdbc8da6a`. Copyright (c) The uefi-rs
contributors, [MIT OR Apache-2.0](../../../../licenses/rust-osdev/uefi-rs/uefi).
The raw [USB protocol carriers](../../../../source/contracts/uefi/raw/machine/machine_protocols.omg)
provide direction constants and DeviceRequest.

| Upstream operation | Pure translation |
|---|---|
| ControlTransfer and UsbIo::control_transfer | Phase and prepare preserve request fields and set bit 7 for input, clear it for output and retain it for no data. Reject length truncation and nonempty no-data transfers. setup_packet encodes the eight bytes in USB 2.0 §9.3 order. |
| sync_bulk_send/receive and sync_interrupt_send/receive | endpoint selects direction and rejects zero or reserved address bits (§9.6.6). receive checks the supplied input pipe and output capacity before copying a completed reply. |
| supported_languages | language reads one little-endian LANGID from the supplied byte extent. Use an empty slice for an absent table. Odd and oversized tables fail instead of silently dropping a byte. |

The Rust receive paths require a writable live buffer and a trusted
firmware protocol. Here the caller supplies an exclusive destination and
a separate initialized reply slice. A short reply updates only its prefix.
No raw protocol pointer, live dispatch, timeout, asynchronous ownership,
isochronous transfer, descriptor retrieval, reset or allocation is included.

## Verification

Both Rust tests passed on 1.100.1. Native Omega 51901d1fca68 and
7c4e09cba19 passed the equivalents of test_receive_writes_through_buffer_ptr
(three four-byte replies filled with 0xab) and test_supported_languages_empty,
plus request packing, wrong direction, size boundaries, partial replies,
unchanged output on rejection and odd-offset language IDs.

```sh
echo '47870993cb74d8223ca167b0b839323f1cd0d48404c30f276d6a0b553f0868a7  reference_code/rust-osdev/uefi-rs/uefi/src/proto/usb/io.rs' | sha256sum --check
omega build --target linux_x86_64 --build-dir build/uefi-data tools/checks/uefi/data/build.omg
build/uefi-data/omega-program
cd reference_code/rust-osdev/uefi-rs
cargo test -p uefi --locked --lib --features alloc -- proto::usb::
```
