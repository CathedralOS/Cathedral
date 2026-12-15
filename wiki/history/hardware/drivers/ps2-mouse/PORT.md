# Three-byte PS/2 mouse packets

Status is **tested** as a pure decoder on Linux x86-64.
[packets.omg](../../../../../source/platform/drivers/ps2-mouse/packets.omg) and the [native cases](../../../../../tools/checks/devices/ps2-mouse/main.omg)
are modified translations of [rust-osdev/ps2-mouse, src/lib.rs](https://github.com/rust-osdev/ps2-mouse/blob/68803c8dba7c2008eb3b95c47452d51305227ff7/src/lib.rs)
at `68803c8dba7c2008eb3b95c47452d51305227ff7`. Ryan Kennedy is the
manifest author. [MIT OR Apache-2.0](../../../../../licenses/rust-osdev/ps2-mouse)
and [attributions](../../../../../THIRD_PARTY_NOTICES.md) are retained.

## Source inventory

| Rust input | Omega treatment |
|---|---|
| MouseFlags | All eight named bits retain their values, from LEFT_BUTTON through Y_OVERFLOW. |
| MouseState, new, Default, get_x, get_y, x_moved, y_moved, moved | Sample starts at zero. Read x and y directly, compare with zero for each axis or use moved for either axis. |
| left_button_down, left_button_up, right_button_down, right_button_up | pressed tests any selected button. Negate for up. Middle is also supported. |
| Mouse, Default, new, get_state | Decoder, start and completed. Phase replaces the numeric packet counter. |
| process_packet, process_x_movement, process_y_movement, sign_extend | feed and delta. Completion returns true exactly once on the third byte. |
| init, set_on_complete, Command, port numbers, reads, writes, waits and send_command | Omitted. Hardware and interrupt setup require independent grants. The caller chooses how to deliver completed data. |

The standard three-byte reporting format follows the IBM Personal System/2
Hardware Interface Technical Reference, Mouse data packet description.
Bit 3 gates only the first byte. The sign bit contributes −256 to the
corresponding unsigned data byte. As in the pin, overflow retains the
previous value of that axis. Consumers can check overflow before applying
a delta. Wheel extensions, screen coordinates and desktop delivery are
outside this package.

## Verification

All nine upstream tests passed on Rust nightly 995a63205. The x86_64
dependency requires the nightly interrupt ABI. Both Omega 51901d1fca68
and 7c4e09cba19 passed the equivalent phases (process_packets and
always_one_bit_not_set), motion (positive_movement, negative_movement
and discard_overflow) and buttons (left/right down/up) tests. Additional
checks cover all 256 header and delta byte values, independent axis
overflow, middle button and preservation of the completed sample while
the next one is incomplete.

The complete upstream file hash guards the symbol map against additions,
removals and changed definitions. Run the hosted checks from the repository
root with the reading-room checkout at the pin.

```sh
echo 'e8da2ff6b97698c919adbaa7cc6c9469d64d4a7049ce2b53d69e6936adc7f7c4  reference_code/rust-osdev/ps2-mouse/src/lib.rs' | sha256sum --check
omega build --target linux_x86_64 --build-dir build/ps2-mouse-tests tools/checks/devices/ps2-mouse/build.omg
build/ps2-mouse-tests/omega-program
cargo +nightly test --manifest-path reference_code/rust-osdev/ps2-mouse/Cargo.toml --lib
```
