# UEFI file paths

Status is **tested** on Linux x86-64. [file_paths.omg](../../../../source/platform/libraries/uefi/paths/file_paths.omg)
and the [hosted cases](../../../../tools/uefi-data-canary/file_paths.omg)
are modified translations of [rust-osdev/uefi-rs, uefi/src/fs/path](https://github.com/rust-osdev/uefi-rs/tree/c0facddf9ba42b74906a37fca2869e6cdbc8da6a/uefi/src/fs/path)
at `c0facddf9ba42b74906a37fca2869e6cdbc8da6a`. Copyright (c) The uefi-rs
contributors. [MIT OR Apache-2.0](../../../../licenses/rust-osdev/uefi-rs/uefi).

| Source | Adaptation |
|---|---|
| mod.rs, SEPARATOR, SEPARATOR_STR and CHARACTER_DENY_LIST | One backslash code unit. The string checker handles NUL, the component scan handles separators and denied checks the other eight characters. |
| validation.rs, PathError and validate_path | validate returns Empty, EmptyComponent or Illegal with offsets where relevant. InvalidText covers malformed exact UCS-2 strings. |
| path.rs, Path, Components, parent, is_empty and PartialEq | Borrow initialized units. Return component count and offsets. same compares validated paths, ignoring one leading separator. |
| path.rs join and pathbuf.rs push, conversions, clear, equality | join converts forward slashes, inserts a separator when needed and writes an exact terminated string to separate caller storage. Empty inputs can copy a path or clear the output. No allocation, pointer cast, formatting or Rust trait machinery. |

Use the original unchanged slice with the returned offsets. The component
span is [start, end). For a nonempty parent, [start, parent_end) omits
the leading separator as in the pin. A zero-length parent span denotes
no parent components. A root separator counts as zero components.
Comparison preserves case and rejects invalid inputs.

The file protocol uses backslashes (UEFI 2.11 chapter 13). The deny list
comes from the pin's filesystem wrapper. Joining avoids adding a second
separator after a root or trailing separator, a deviation from push's
test of the final NUL. It preserves the tail's own leading separator.
Validate the joined extent separately. These operations never resolve dot
components, open files, enforce confinement or select an ESP.

## Verification

All 13 path tests and the full 135-test Rust library run passed on 1.100.1.
Omega 51901d1fca68 and 7c4e09cba19 passed equivalents for validation,
component counts, parent ranges, equality, join, push, empty appends and
clearing. The five Rust type-conversion tests have no separate Omega type
equivalent. Additional cases cover every denied character, root joining,
invalid text and unchanged output on capacity failure.

```sh
omega build --target linux_x86_64 --build-dir build/uefi-data tools/uefi-data-canary/build.omg
build/uefi-data/omega-program
cd reference_code/rust-osdev/uefi-rs
cargo test -p uefi --locked --lib --features alloc
cd uefi/src/fs/path
echo '1bfbd7676c84e85a820b0ea944de5980865e2b1041c54af4b3bf656e48869397  mod.rs
ffa06b3036d6f08dfcc7e4d0cd4a65491791113c8999c4d7e9f6fe0602392085  path.rs
ac3eb5a609dc093b3658daebed7ac2ad069b5baed346746ae0ba60f625e419f9  pathbuf.rs
163ddff29aadbcdebe0c4a5c062cd4704920c51985c5ee77d16b1e99ad8ee29b  validation.rs' | sha256sum --check
```
