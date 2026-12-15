# UEFI memory map inspection

Status is **tested** on Linux x86-64. The caller supplies initialized
bytes in Cathedral's 64 KiB snapshot format and a separate map size,
stride, descriptor revision and key. The [helpers](../../../../source/platform/libraries/uefi/services/memory_maps.omg)
are independent of firmware services and the kernel's RAM admission policy.

## Source and scope

Modified from [rust-osdev/uefi-rs](https://github.com/rust-osdev/uefi-rs/tree/c0facddf9ba42b74906a37fca2869e6cdbc8da6a/uefi/src/mem/memory_map)
at `c0facddf9ba42b74906a37fca2869e6cdbc8da6a`, copyright (c) The uefi-rs
contributors, [MIT OR Apache-2.0](../../../../licenses/rust-osdev/uefi-rs/uefi).
UEFI 2.11 §7.2.3 defines GetMemoryMap. The [existing memory contract](../../../../source/contracts/uefi/memory/memory_map.omg)
decodes the 40-byte x86-64 descriptor prefix.

| Upstream under uefi/src/mem/memory_map | Omega adaptation |
| --- | --- |
| mod.rs, MemoryMapMeta and MemoryMapKey | Metadata holds all four values. The key is inert. Revision 1 is required. |
| impl_.rs, validate_meta and MemoryMapRef::new | inspect checks size, whole records and an eight-byte multiple stride of at least 40. A valid zero-length map has no entries. |
| api.rs and iter.rs, get, len, is_empty, entries, next and size_hint | inspect gives the count. get checks the index before multiplying by stride and returns the original offset, descriptor and remaining count, or End. |
| api.rs and impl_.rs, is_sorted and sort | physical_order reports original order and returns a stable permutation by physical start. |

The original pointer cast required alignment and a live backing allocation.
The Omega reader uses byte loads within a caller borrow. It leaves extension
bytes and the original map intact. Request an ordered entry by passing its
returned index to get with the same snapshot. The largest order has 1,638
indices and insertion sort makes at most 1,340,703 comparisons. Equal starts
retain input order. Neither geometry nor sorting establishes address validity,
non-overlap, ownership or permission to exit boot services.

Omitted operations include mutable pointer access, in-place swaps, backing
allocation, destruction and boot-time acquisition. The fixed capacity replaces
the pin's general allocation-size sanity check.

## Verification

[Native cases](../../../../tools/checks/uefi/data/maps.omg) cover the
original unsorted addresses 2000, 3000, 0 and 1000, empty input, invalid
metadata, map size versus backing size and out-of-range indices.
Additional checks use 48-byte records with extension bytes, equal starts,
a runtime attribute, an unknown revision, a single 65,536-byte stride and
a reverse-ordered maximum count. Every index of the last case is checked.

Both Omega 51901d1fca68 and 7c4e09cba19 passed. Rust 1.100.1 passed all
ten module tests, including ownership and captured-map tests outside the
translated fixture set.

```sh
omega build --target linux_x86_64 --build-dir build/uefi-data tools/checks/uefi/data/build.omg
build/uefi-data/omega-program
cd reference_code/rust-osdev/uefi-rs
cargo test -p uefi --locked --lib --features alloc -- mem::memory_map
```

| Pinned file | SHA-256 |
| --- | --- |
| api.rs | `d58d5c981c1f8181ecddd90f94988793d836856ec53b57a06304c030c3a9b3dc` |
| impl_.rs | `97e071f99574c3a22bc4fbfa1cb88de30f57875159f52f92152b9eeeeb43c41f` |
| iter.rs | `1bd621ffa0a8dd294ca057f0cc51141fab24786bcb61fa3fc3bbf7ad32541a48` |
| mod.rs | `8411560b54a12ea97272e114516199a5f6391bbb73f821930585b09f56525b97` |
