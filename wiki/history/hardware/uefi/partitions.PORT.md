# Partition information

Status is **tested** on Linux x86-64. [partitions.omg](../../../../source/platform/libraries/uefi/paths/partitions.omg)
and [native cases](../../../../tools/uefi-data-canary/partitions.omg)
are modified translations from [rust-osdev/uefi-rs](https://github.com/rust-osdev/uefi-rs/blob/c0facddf9ba42b74906a37fca2869e6cdbc8da6a/uefi/src/proto/media/partition.rs)
at `c0facddf9ba42b74906a37fca2869e6cdbc8da6a`. Copyright (c) The uefi-rs
contributors. [MIT OR Apache-2.0](../../../../licenses/rust-osdev/uefi-rs/uefi).

## Source map

UEFI 2.11 chapter 5 defines MBR and GPT fields. The Partition Information
Protocol in chapter 13 supplies a packed record. The [EDK II declaration](https://github.com/tianocore/edk2/blob/master/MdePkg/Include/Protocol/PartitionInfo.h)
also uses revision 0x1000, type at byte 4, system flag at 8 and record at 16.

| uefi/src/proto/media/partition.rs | Translation |
|---|---|
| PartitionInfo, PartitionInfoRevision, PartitionType, PartitionInfoRecord, is_system and both union accessors | inspect checks the 144-byte prefix and revision, then selects Other, Mbr or Gpt. System is true only for byte 1. Unknown tags fail. |
| MbrOsType, MbrPartitionRecord and is_bootable | Record retains the OS byte, legacy boot flag and LBA geometry. Protective and EFI type constants retain their values. CHS coordinates are omitted. |
| GptPartitionType and GptPartitionEntry | classify compares both halves of each known GUID in EFI byte order. Record preserves type class, both LBAs and raw attributes. Original GUIDs and the name stay in caller storage. |
| num_blocks | Count the inclusive range. For a positive start subtract its predecessor from the last LBA. Reversed intervals and the full 2⁶⁴ range return Invalid. |
| GptPartitionAttributes and type_specific_bits | Low flag constants, the upper mask and a checked index for all 16 type-specific flags replace individual Rust bitflags. |

The packed union originally relied on a correct live protocol reference.
Here a caller supplies initialized bytes. The result makes no statement
about disk integrity, usable capacity, selection policy or access rights.

## Verification

Rust 1.100.1 passed test_partition_attributes and test_type_specific_bits.
Omega 51901d1fca68 and 7c4e09cba19 passed both equivalents, packed records
at an odd offset, known and unknown types, revision and size controls,
single-block and overflow limits, and the shared table-image suite.

```sh
echo '45c660acdc6726a6abdf7e4165d92c3b520a86a82efbaa6b556a959eb531a4ab  reference_code/rust-osdev/uefi-rs/uefi/src/proto/media/partition.rs' | sha256sum --check
omega build --target linux_x86_64 --build-dir build/uefi-data tools/uefi-data-canary/build.omg
build/uefi-data/omega-program
cd reference_code/rust-osdev/uefi-rs
cargo test -p uefi --locked --lib --features alloc -- proto::media::partition::
```
