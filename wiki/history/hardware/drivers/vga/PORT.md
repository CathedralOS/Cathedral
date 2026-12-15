# VGA text attributes and palette

Status is **tested** as pure data on Linux x86-64. Modified Omega
translation of [rust-osdev/vga, src/colors.rs](https://github.com/rust-osdev/vga/blob/b91c2286cbd06ac4b618420037e1951975518877/src/colors.rs)
at `b91c2286cbd06ac4b618420037e1951975518877`. Ryan Kennedy is the
manifest author. [MIT OR Apache-2.0](../../../../../licenses/rust-osdev/vga)
and [attributions](../../../../../THIRD_PARTY_NOTICES.md) are retained.

| Upstream symbol | Omega implementation |
|---|---|
| Color16 and From for u8 | [colors.omg](../../../../../source/platform/drivers/vga/colors.omg) declares all 16 cases. code maps each explicitly to the original index 0 through 15. |
| TextModeColor, new | text returns a packed byte. No native enum representation is assumed. |
| set_foreground, set_background | Pure functions return a new byte preserving the opposite nibble. |
| PALETTE_SIZE and DEFAULT_PALETTE | [palette.omg](../../../../../source/platform/drivers/vga/palette.omg) retains the pin's 256 RGB triples with six-bit components. |

IBM's VGA Technical Reference describes text attribute bytes in
Alphanumeric Modes and the Blink Enable bit in the Attribute Mode Control
Register. The high bit denotes background intensity when blinking is
disabled. The palette here is the upstream default. No mode, register,
font, DAC programming or display memory access is included.

## Verification

The [hosted cases](../../../../../tools/checks/devices/vga/main.omg) translate all
three tests (test_set_foreground, test_set_foreground_keep_background and
test_set_background), check every packed value and both updates, and
verify palette range and a position-weighted sum. All 768 components
also matched directly against the pin. Omega 51901d1fca68 and 7c4e09cba19
passed. Rust 1.100.1 ran the unchanged file alone. All three library tests
passed on nightly-2025-04-01. The crate's x86_64 0.14.13 dependency lacks
the new Step methods on nightly 995a63205.

The complete upstream file hash guards the symbol map against additions,
removals and changed definitions. Run the hosted checks from the repository
root with the reading-room checkout at the pin.

```sh
echo '8637c58df732259231949b211ae5f8b019a3f68e09105c2576d5745326ec0260  reference_code/rust-osdev/vga/src/colors.rs' | sha256sum --check
omega build --target linux_x86_64 --build-dir build/vga-tests tools/checks/devices/vga/build.omg
build/vga-tests/omega-program
cargo +nightly-2025-04-01 test --manifest-path reference_code/rust-osdev/vga/Cargo.toml --lib
```
