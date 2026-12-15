# UEFI character and string helpers

Status is **tested** on Linux x86-64. These helpers inspect initialized
data. The caller owns all storage, including any scratch space. Nothing
maps a firmware address or calls a service.

## Source and scope

Modified from [rust-osdev/uefi-rs](https://github.com/rust-osdev/uefi-rs/tree/c0facddf9ba42b74906a37fca2869e6cdbc8da6a/uefi/src/data_types)
at `c0facddf9ba42b74906a37fca2869e6cdbc8da6a`, copyright (c) The uefi-rs
contributors, [MIT OR Apache-2.0](../../../../licenses/rust-osdev/uefi-rs/uefi).
UEFI 2.10 §2.3.1 defines the underlying character widths. The Latin-1
and UCS-2 conversion rules follow the pinned crate.
[Raw scalar declarations](../../../../source/contracts/uefi/raw/scalars.omg)
remain the sole source of the Char8 and Char16 carriers.

| Upstream under uefi/src/data_types | Omega implementation | Scope |
| --- | --- | --- |
| chars.rs, Char8 conversions and NUL_8 | [characters.omg](../../../../source/platform/libraries/uefi/text/characters.omg) | Numeric range 0 through 255. Raw byte access and comparison use the existing raw field. |
| chars.rs, Char16 conversions, is_ascii and NUL_16 | [characters.omg](../../../../source/platform/libraries/uefi/text/characters.omg) | Check the input against 0xffff and exclude all surrogate units. Rust char already excludes surrogates. Recheck raw u16 input in string operations. |
| strs.rs, CStr8::from_bytes_with_nul | [cstr8](../../../../source/platform/libraries/uefi/text/strings.omg) | Reject missing or interior terminators. Return extent and ASCII status. |
| strs.rs, CStr16::from_u16 and from_char16 variants, num_chars, num_bytes, is_empty, is_ascii | [cstr16](../../../../source/platform/libraries/uefi/text/strings.omg) | Exact and FirstNul policies. Report the first invalid unit or interior NUL by index. Zero characters means empty. |
| strs.rs, CStr16::from_bytes_with_nul and from_unaligned_slice | [unpack_cstr16](../../../../source/platform/libraries/uefi/text/strings.omg) | Check even byte length and trailing NUL before capacity. Copy little-endian units without alignment assumptions, then validate the complete extent. |

Rust unchecked constructors rely on aligned, valid, terminated storage
that remains live for the view's lifetime. Here a successful inspection
describes only the supplied contents. The byte extent includes the NUL.
When decoding packed data, only a successful result identifies text in
the scratch buffer. An odd starting offset is supported because no
typed view is cast from bytes. A surrogate pair is invalid UCS-2.

This slice omits raw pointers, unchecked construction, allocation,
formatting, trait glue, macros and pool lifetimes. UTF-8 conversion and
comparisons between encodings are separate operations.

## Verification

[Native tests](../../../../tools/uefi-data-canary/main.omg) cover the
four character test cases, including A, U+A2C3 and U+1F600, and sweep
all 65,536 possible 16-bit values. The string checks adapt the byte
extent, terminator, invalid-character and packed input tests, including
the odd-offset `test` string and one-unit-short destination. Controls
include an interior NUL, a surrogate after the first NUL, an incomplete
unit, a non-ASCII high byte and an untouched trailing scratch unit.

Omega 51901d1fca68 and 7c4e09cba19 passed the native tests. The release
table-image and calling-policy checks also passed. In the pinned checkout
Rust 1.100.1 passed all 23 tests in the two source modules, including
formatting and macro tests outside this translation.

```sh
omega build --target linux_x86_64 --build-dir build/uefi-data tools/uefi-data-canary/build.omg
build/uefi-data/omega-program
cd reference_code/rust-osdev/uefi-rs
cargo test -p uefi --locked --lib --features alloc -- data_types::chars::tests data_types::strs::tests
```

| Pinned file | SHA-256 |
| --- | --- |
| chars.rs | `7bd432c5bdf96969635b12fe85346f5e0c61c63c09ba4db7bc3aa212da57ae0c` |
| strs.rs | `2411d8bcf3434ebf2a6bb786dadc738889532085aa6bbfa7d9dceb7656c38ee3` |
