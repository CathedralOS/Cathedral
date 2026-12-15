# xHCI transfer and completion records

Status is **tested** on Linux x86-64. [trb.omg](../../../../../source/platform/drivers/xhci/trb.omg) and the
[hosted cases](../../../../../tools/checks/devices/xhci/main.omg) are modified
translations from [rust-osdev/xhci](https://github.com/rust-osdev/xhci/tree/f2254c86d5ba12754259bf0ae483c6c8dc821aad/src/ring/trb)
at `f2254c86d5ba12754259bf0ae483c6c8dc821aad`. Copyright (c) 2021
Hiroki Tokunaga. [MIT OR Apache-2.0](../../../../../licenses/rust-osdev/xhci).

## Source inventory

The xHCI 1.2 specification §§6.4.1.1, 6.4.1.5 and 6.4.2.2 define these
four-dword layouts. The package processes initialized dwords in order,
with the low pointer half first. It makes no native layout assumption.

| Source under src/ring/trb | Translation |
|---|---|
| mod.rs, Type, add_trb, reserved, try_from and allowed | encode and decode select Normal (1), Isoch (5) and CommandCompletion (33). Record distinguishes unsupported types from malformed supported records. |
| transfer.rs, Normal and Isoch | Transfer groups buffer, length, TD Size or TBC, interrupter target and the eight common control bits. Mode carries Isoch burst count, last burst packet count, frame ID and ASAP. |
| transfer.rs, constructors, field readers, setters and interrupt-on-completion dispatch | Construct a value with explicit fields and flags. encode rejects out-of-range fields and flags overlapping type or reserved bits. decode reverses the mapping. |
| event.rs, CommandCompletion and completion_code | Decode pointer, parameter, completion code, VF, slot and cycle. known_code matches all numeric CompletionCode members including Invalid (0). The gap at 30 and values above 36 remain inspectable as raw bytes. |

Other TRB types, event constructors, named completion variants, debug,
ordering and trait conversions are outside the selected operations.
Buffer bits may represent immediate data. A decoded number never allows
memory access. Submission, ring ownership, scheduling constraints and
device interaction require separate review.

## Verification

All three upstream library tests passed on Rust 1.100.1. Both Omega
51901d1fca68 and 7c4e09cba19 passed normal_data_buffer_pointer,
isoch_data_buffer_pointer and try_from_macro equivalents. The native
suite also covers all 64 types, each reserved bit and each low pointer
bit, exact words at field limits, overflow rejection and unknown codes.

Check the complete input files for changes to the mapped operations,
then run the suites from the repository root.

```sh
cd reference_code/rust-osdev/xhci
echo '873a13bb7f1e60dd3c51cd615b1fd23c8a15ccf24c3b899be959ee96d7569e68  src/ring/trb/mod.rs
de0d753bd9e649c8a166aa38f12ed26cdec27ce08a0e14dcc9df21001a872029  src/ring/trb/transfer.rs
674cf01d231f7af241e883e871260255eab9454f29da72502bb1eb68760b60ae  src/ring/trb/event.rs' | sha256sum --check
cargo test --lib
cd ../../..
omega build --target linux_x86_64 --build-dir build/xhci-tests tools/checks/devices/xhci/build.omg
build/xhci-tests/omega-program
```
