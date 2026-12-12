# Operation region descriptors

The namespace loader and method evaluator store region declarations as an
address-space byte, 64-bit base and length, and the declaring AML scope.
`operation_regions.describe` projects that value into a typed descriptor. The
pinned interpreter stores its current scope in the field named
`parent_device_path`, including when the declaration occurs under a method.
IDs 0 through 10 have distinct named cases. IDs 11 through 255 retain their
exact raw byte in `Other`, corresponding to the pin's `Oem(u8)` case.

The source map accounts for all 16 inventoried anchors in
`src/aml/op_region.rs` at rust-osdev/acpi revision
`257aa561aa190f1cfe2de5d1a4f0af9d09ff1db5`. Seven anchors cover the
descriptor, its fields, the space enum and the byte conversion. The other nine
define the live RegionHandler interface. ACPI-005 returns `UnresolvedRegion`
when execution needs a provider. ACPI-007 describes the grant required for live
access. [Provider contract](../ADAPTER.md)

## Verification

The pinned Rust conversion was evaluated for every `u8`. A 76-byte DSDT
declared `DEV0.REG0` with base `0x1122334455667788` and length `0x1234`.
For each input byte the test substituted the space at the region declaration,
repaired the SDT checksum, and ran the hosted named-object tool against the
whole table. All 256 labels and raw IDs matched the Rust observations, and
every invocation returned the original base, length and declaring scope
`\DEV0`. To inspect an assembled region, run the upstream method canary
with width 64 and its absolute object path.

The method canary also checks the descriptor while a method-local name exists,
the absence of a descriptor on an uninitialized object, and raw ID preservation
across the full unnamed range. Its field read and write cases exercise the
unresolved service outcome. [Method canary](../../../../../tools/acpi-method-canary/method_regions.omg)
