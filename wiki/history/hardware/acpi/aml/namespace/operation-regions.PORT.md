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
access. [Provider contract](../../ADAPTER.md)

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
unresolved service outcome. [Method canary](../../../../../../tools/checks/acpi/method/fields/regions/method_regions.omg)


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
[Native fixtures](../../../../../../tools/checks/acpi/method/namespace/module/module_regions.omg)

## DataTableRegion

DefDataRegion (0x5B88) reads its NameString and evaluates the signature,
OEM ID and OEM table ID in order, using the ordinary bounded method stack.
Each selector must be a String. A missing operand yields Truncated. A valid
request without supplied table locations reaches UnresolvedService. With a
supplied list, a matching SDT publishes a SystemMemory descriptor using its
observed physical base and checked header length. A miss returns MissingObject. Failed table initialization discards its
partial namespace.

In the 100-byte DSDT, SIGN increments CNT0 and returns the FACP signature.
Both OEM selectors are empty. ACPIExec uses its installed FADT and returns
ObjectType 10. READ reports one call to SIGN. The pinned Rust interpreter
also returns 10, though its source constructs a zero-base, zero-length
SystemMemory placeholder. Cathedral reaches its service boundary at
TermList offset 0x2e. The native fixture checks both AML integer widths
and the separate module-initialization failure path.
[DataTableRegion tests](../../../../../../tools/checks/acpi/method/fields/regions/table_regions.omg)

### Supplying an SDT location

A caller registers the complete SDT, its physical base and its containing
firmware memory range through `located_tables::add`. The range must be
AddressRangeReserved or AddressRangeNVS and contain the full table without
address wrap. The loader checks the SDT header, exact extent and checksum.
A list admits 16 entries of at most 4,096 input bytes each and retains their
header identities and locations. The executable OEM catalog is independent.

`prepare_firmware_with_locations` makes the list available during module
initialization and to later method calls. The first matching header supplies
the descriptor. Exact signatures and nonempty OEM selectors are case
sensitive. An empty OEM selector matches any value. A method's temporary
region disappears when the invocation returns. Field access retains the
UnresolvedRegion provider boundary.

A 227-byte DSDT declares regions at the root, inside DEV0 and inside MAIN.
Given the 59-byte TABLEONE SDT at the caller-supplied address 0x100001000,
the first two descriptors retain that address even in 32-bit AML. MAIN returns
ObjectType 10 in Cathedral, ACPICA 20250404 and the pinned Rust interpreter.
The latter creates a zero-address placeholder. The missing-table method runs
its selector once and fails. ACPICA's handler reads 0x314d454f from the table
header. Cathedral reports UnresolvedRegion on the corresponding field read. A caller that also supplies the checked table bytes can now decode that pending read as described below.
[Fixture and registration checks](../../../../../../tools/checks/acpi/method/fields/regions/located_regions.omg)

### Reading a Field from a copied table

`table_field_read::decode` accepts a pending normal SystemMemory Field read,
the AML Integer width and one SDT with its declared base and containing
reserved or NVS range. It validates the table length, header and checksum,
checks the full aligned footprint of the native reads, then assembles the
observed words using the existing Field read rules. A 40-bit field returns
a five-byte Buffer at the 32-bit AML width and an Integer at the 64-bit width.
A locked field reports its unmet Global Lock requirement. A Store or an I/O
port request cannot read the snapshot.

The caller supplies every observed byte. The method remains stopped at its
field request. The original TABLEONE field returned 0x314d454f from the OEM1
header. Single-word, partial-bit, multiword and method-local fields matched
24 ACPICA evaluations across two Integer widths and two table images.

An OperationRegion can begin before the supplied SDT. Each native access
must fit in the copy, including the full aligned word used for a partial field.
At aligned and unaligned table bases, 96 formerly rejected reads matched
ACPICA after its simulated region was initialized with the same bytes. The
checks covered both Integer widths, two table contents and both admitted memory
kinds. A further 96 queries exercised the lower and upper bounds, locked fields
and Stores.
[Snapshot reader](../../../../../../source/platform/libraries/acpi/pipeline/execution/table_field_read.omg) · [Native regression](../../../../../../tools/checks/acpi/method/fields/regions/located_regions.omg)

## Completing a normal Field read

A caller can begin a pending SystemMemory, SystemIO or EmbeddedControl read and
inspect each required native word address and width. The caller identifies
the transfer with its own correlation. Supplying a word for a different
address, width, correlation or ordinal leaves the current request outstanding.
The last accepted word produces the AML Integer or Buffer value. A Global
Lock requirement prevents a native request.

The copied-table reader uses this sequence for SystemMemory. It validates the
SDT and the full field footprint before reading any bytes from the copy. The
same DWord field changed to 72 bits requires three words. Only the low byte
of the third word enters the nine-byte result.
[Read transfer](../../../../../../source/platform/libraries/acpi/pipeline/fields/normal_field_read.omg) · [Word and replay checks](../../../../../../tools/checks/acpi/method/fields/transfers/normal_read_transfers.omg)

### Continuing a named Field read from a supplied SDT

A caller with an immutable SDT copy can now run a method with
`program::run_program_with_table`. The first byte of the copy is at the base
of the supplied reserved or NVS range. The reader validates the header and
extent before starting the method. When a named Field is needed as a value,
the decoder keeps its next AML byte and the current frame. A complete
SystemMemory read inside the copy contributes an Integer or a bounded Buffer
to that frame. Nested calls and loops continue with the remaining method
budget. A second read does not replay instructions preceding the first.

The original snapshot fixture covers normal, wide and method-private fields.
Another fixture increments a counter on either side of two nested reads and
returns 161. A loop increments the counter three times. Outside the supplied
extent, or when a field requires a Global Lock, evaluation returns its
outstanding region request. Stores and read-modify-write targets also return
their requests. [Method continuation](../../../../../../source/platform/libraries/acpi/pipeline/execution/table_field_resume.omg) ·
[Method and budget cases](../../../../../../tools/checks/acpi/method/tables/table_method_reads.omg)

DerefOf can supply a value from the copy when its String or indexed NameString
resolves to a normal Field. An explicit RefOf can also carry a descriptor to a
numeric consumer in a calling method. In these cases the engine has finished
the expression or call before the read. It contributes the bytes to the parent
operation at its existing execution position. Increment and Decrement on a
named Field use the supplied bytes and return the pending write. The OEM1
fixtures increment the first signature byte from 0x4f to 0x50 and the low
OEM revision byte from 1 to 2. The original copy stays unchanged. A register
outside the supplied copy keeps its unresolved read.
[Reference and nested-call cases](../../../../../../tools/checks/acpi/method/tables/table_reference_reads.omg)
