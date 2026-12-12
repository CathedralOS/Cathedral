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


## Computed offsets and lengths

The width-aware table initializer evaluates both OperationRegion operands
as AML expressions. A named method, an indexed BufferField, a named value
and arithmetic can supply the descriptor. Each operand runs within the
table's existing work budget. A region created by a called method keeps its
invocation-local lifetime.

An assembled DSDT calls an offset method once and declares a second region
inside a conditional Device scope. Cathedral and ACPIExec 20250404 report
SystemMemory base 0x40 at 32 bits and 0x100000040 at 64 bits, length 0x21.
The Device's SystemIO region has base 0x40 and length 0x20 at both widths.
Cathedral reports UnresolvedRegion for the subsequent Field read.

The 96-byte SSDT in the pinned, ignored `test_buffer_field_implicit_conv`
initializes A053 from an indexed buffer. Both widths produce base zero and
length 4096, matching ACPIExec's descriptor dump. An independent fixture
changes the indexed byte to 0x38, verifies that exact base and confirms that
an out-of-range index rolls back the table.
[Native fixtures](../../../../../tools/acpi-method-canary/module_regions.omg)

## DataTableRegion

DefDataRegion (0x5B88) reads its NameString and evaluates the signature,
OEM ID and OEM table ID in order, using the ordinary bounded method stack.
Each selector must be a String. A missing operand yields Truncated. A valid
request reaches UnresolvedService because the interpreter has no table
provider. It publishes no region. Failed table initialization discards its
partial namespace.

In the 100-byte DSDT, SIGN increments CNT0 and returns the FACP signature.
Both OEM selectors are empty. ACPIExec uses its installed FADT and returns
ObjectType 10. READ reports one call to SIGN. The pinned Rust interpreter
also returns 10, though its source constructs a zero-base, zero-length
SystemMemory placeholder. Cathedral reaches its service boundary at
TermList offset 0x2e. The native fixture checks both AML integer widths
and the separate module-initialization failure path.
[DataTableRegion tests](../../../../../tools/acpi-method-canary/table_regions.omg)
