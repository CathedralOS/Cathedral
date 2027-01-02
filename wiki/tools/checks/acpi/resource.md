# Pinned resource templates

[Tools](../../index.md) · [Source](../../../../tools/checks/acpi/resource/)

Build `tools/checks/acpi/resource/build.omg` for Linux x86-64. Supply one
binary resource list on standard input. The canary recognizes the five
distinct fixture lengths, validates the entire template including the EndTag,
then compares each decoded descriptor with the pinned Rust test's assertions.

| Upstream Rust test | Bytes | Checked descriptors |
| --- | ---: | --- |
| test_parses_keyboard_crs | 21 | Two I/O ports and IRQ 1 |
| test_pci_crs | 110 | Bus range, configuration port, two I/O ranges and two memory ranges |
| test_fdc_crs | 24 | Two I/O ports, IRQ 6 and DMA channel 2 |
| skips_unsupported_large_resource_descriptors | 18 | Large unsupported span and writable fixed memory |
| skips_unsupported_small_resource_descriptors | 16 | Small unsupported span and writable fixed memory |

The inputs are the `bytes` array in each named test under `src/aml/resource.rs`
in the pinned rust-osdev/acpi checkout. Save the numeric array as raw bytes,
excluding the comments. For example, a separately saved keyboard vector can
be checked with `build/pinned-resource/cathedral_acpi_resource_canary < keyboard.bin`.
The resource canary contains only the expected semantic facts from the Rust
assertions. [Pinned resource tests](https://github.com/rust-osdev/acpi/blob/257aa561aa190f1cfe2de5d1a4f0af9d09ff1db5/src/aml/resource.rs#L830)

### DMA flag coverage

A five-byte template containing one DMA descriptor followed by an EndTag
checks the channel mask, transfer width, bus-master flag and speed. All 96
valid flag bytes agree with the pinned Rust function
`dma_format_descriptor`. They include all four combinations of the two
ignored bits. Cathedral rejects all 160 flag bytes with reserved bit 7 set
or transfer width 3. The corpus run varies the channel mask as
`(73 * flags + 9) mod 256` and checks the process exit status for each input.
[Semantic checks](../../../../tools/checks/acpi/resource/descriptors.omg)
