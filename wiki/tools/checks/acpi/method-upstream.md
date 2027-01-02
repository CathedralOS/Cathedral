# Pinned upstream AML method runs

[Tools](../../index.md) · [Source](../../../../tools/checks/acpi/method/upstream/)

This hosted Omega canary executes an assembled DSDT or SSDT from standard
input through the public bounded Program. By default it calls the root method `MAIN`
with zero arguments and expects an Integer failure count. It validates the
table checksum, signature, exact length and 1024-byte TermList limit before
loading it. Fault offsets start at the first byte following the table header.

Use iASL and ACPIExec 20250404 and the ACPI revision pinned in the
[test inventory](../../../history/hardware/acpi/test-scenarios.json).
Set `ACPI_PIN` to that checkout. For example,

```sh
omega build --target linux_x86_64 --build-dir build/acpi-upstream tools/checks/acpi/method/upstream/build.omg
iasl -oa -p /tmp/buffer_logic "$ACPI_PIN/tests/buffer_logic.asl"
build/acpi-upstream/cathedral_acpi_upstream_method 32 < /tmp/buffer_logic.aml
acpiexec -b 'execute MAIN' /tmp/buffer_logic.aml
```

Supply the system DSDT Integer width, `32` or `64`. A DSDT input must agree
with the selected width. An SSDT uses the width supplied by its caller.
The runner exits with 0 for a zero failure count, 1 for a nonzero count, 2
for an invalid invocation, input table or return type, 3 for a namespace
load failure and 4 for a method execution failure. Table initialization and each method call have separate 1024-turn budgets. The interpreter retains
its ordinary object and returned-graph limits.

An optional absolute ASL path selects a zero-argument method or a named object.
In this mode a successful query returns exit 0. The
output gives the canonical path and type. String and Buffer data use two
hexadecimal digits per byte so embedded control bytes remain visible.

```sh
build/acpi-upstream/cathedral_acpi_upstream_method 32 '\_SB.TPD0._CRS' < /tmp/touchpad.aml
```

### Loading a DSDT with its SSDTs

Pass `--tables` before the width and concatenate complete, checksummed tables
on standard input, starting with a DSDT. The option supports up to 16 tables
and 1,024 AML bytes in total. The runner uses the DSDT revision for the
integer width and the input order for source identities. Before running any
AML, it checks every signature, length, checksum and the total AML length.
A malformed secondary table therefore returns input status 2 even if the
DSDT contains invalid AML. An SSDT load failure stops the query.
Method and module diagnostics count from the start of the
packed TermLists, excluding every 36-byte table header.

```sh
cat base.aml devices.aml methods.aml | build/acpi-upstream/cathedral_acpi_upstream_method --tables 64 '\LAST'
```

### Loading copied platform tables with native identity

Use `--native` in place of `--tables` to seed the protected Cathedral
profile before any firmware code runs. The DSDT revision determines the
Integer width. A conflicting width is rejected before execution.

```sh
cat base.aml devices.aml | build/acpi-upstream/cathedral_acpi_upstream_method --native 64 '\_OS'
cat base.aml devices.aml | build/acpi-upstream/cathedral_acpi_upstream_method --native 64 --initialize-devices '\MAIN'
```

The profile occupies 25 bytes and one source unit. This permits up to
15 input tables and 999 AML bytes. Module work shares a 1,024-turn budget
across the profile and all input tables. Module failures report the
zero-based input index and the packed offset including the profile.
Only a fully loaded set reaches the query or device walk.

In both table-set modes the checks cover every incoming image. A second
byte-identical SSDT has no module effects. A different OEM revision with
a corrected checksum makes the image distinct even with identical AML.
[Constructor and comparison cases](../../../history/hardware/acpi/pipeline/PORT.md#copied-platform-tables)

### Running device initialization

Pass `--initialize-devices` after the width to run the root, system-bus and
device initializers after loading the supplied tables. With an absolute path,
the query sees the resulting Program. Without a path, the runner prints the
number of initialized devices.

```sh
cat base.aml devices.aml | upstream-method --tables 64 --initialize-devices '\TRCE'
```

An initializer that stops on a Field, wait, or host operation reports the
initializer path and fault offset before any subsequent query runs. A serial
Store includes the payload and connection descriptor. With `--debugger`, a
write to Debug includes the detached value. The library retains changes made
before the stop and refuses a second initialization of that Program.
[Initialization order and bounds](../../../history/hardware/acpi/pipeline/PORT.md#device-initialization)

### Selecting package members

Append up to eight zero-based decimal indices (0 through 63) to a named
package query. A Package reports its member count. Each index descends
one level. A selected name reports the absolute namespace path resolved
in its declaration scope. An uninitialized member is reported explicitly.
Invalid index syntax exits with 2. A missing member or an index into a
scalar exits with 4.

~~~sh
build/acpi-upstream/cathedral_acpi_upstream_method 64 '\_SB.LEDS.LED0' 1 3 1 0 < /tmp/leds.aml
~~~

In the pinned Rhino table the result is `Name \_SB_.LEDS`. The sibling key at
indices 1, 3, 0 reads "gpios". Supply the original ASL from
`tests/package_name_references.rs` in the pinned checkout. The same query
on `\_SB.OWNR.PKG0` at index zero in the forward-reference table finds
`\_SB_.LATE`, which was declared after the package.

Both original `tests/name_search.rs` tables load. The query for `\RAMX`
reports the SystemMemory range at 0x1000, length 0x100. The first table
declares it inside AMW0 using a root-qualified path, and the second
declares it from the root and refers to it from a field inside AMW0.

A zero-argument method that returns a Package accepts the same index arguments. The runner evaluates the method once and descends through the returned object. Without an index it prints the Package length. The original `complex_package.asl` returns ten elements from GPKG. Its eighth element is the three-byte Buffer `010203`. The following command selects the Integer 999 from the deepest nested package.

~~~sh
upstream-method 64 '\GPKG' 2 2 1 2 2 1 2 2 < complex_package.aml
~~~

### Named methods in pinned fixtures

The unmodified 153-byte TermList from `concatenate_res_template.rs` returned
the same 47 resource bytes in Cathedral and ACPIExec 20250404. They contain
one 0x79 end tag and no 0x78 byte, satisfying both upstream assertions.
The sibling _HID method returned the eight String bytes for "ELAN0630".
The [native regression](../../../../tools/checks/acpi/method/fixtures/tables/pinned_resource_template.omg) checks both results at both AML widths.

The 195-byte forward-reference fixture from `package_name_references.rs`
declares its package before the target Device. From a different scope, both
engines returned 6 (Device) for TYP0. Both rejected SizeOf on that Device.
GET0 returns the Device object in Cathedral and the pinned Rust interpreter.
ACPIExec’s debugger reported AE_TYPE for that return. The native suite checks
the raw relative NamePath and its declaration scope, the returned Device's
exact namespace identity, TYP0 and SIZ0 at both widths.
[Original forward-reference regression](../../../../tools/checks/acpi/method/fixtures/tables/pinned_package_reference.omg) [Per-fixture results](../../../history/hardware/acpi/test-scenarios.json)

### Root MAIN methods

| Upstream ASL | TermList bytes | Width | Cathedral result |
| --- | ---: | ---: | --- |
| `buffer_logic` | 690 | 32 | 0 |
| `to_x` | 592 | 64 | 0 |
| `package_sizeof` | 60 | 32 | 0 |
| `logical_not` | 11 | 32 | 0 |
| `string_logic` | 558 | 32 | Empty at 0x1dd while converting an empty String for LAnd |
| `to_integer` | 502 | 64 | Encoding at 0xa4 for a decimal String with leading whitespace |
| `complex_package` | 205 | 64 | 0 |
| `fields` | 265 | 32 | UnresolvedRegion at 0xd1 on the first SystemMemory FieldUnit read |

ACPIExec returned zero for each of these inputs using its emulated regions.
Cathedral enforces the ACPI 6.6 prohibition on implicit conversion of a
zero-length String to Integer. Its explicit ToInteger path selects the
documented strict decimal/hex parsing profile. The submitted DSDT or SSDT
cannot grant access to a memory or I/O region.
[Implicit conversion](../../../history/hardware/acpi/interpreter/values/implicit-integer.PORT.md) ·
[Explicit conversion](../../../history/hardware/acpi/interpreter/values/string_numbers.PORT.md)

The native method suite retains the assembled TermLists for `buffer_logic`, `to_x`, `logical_not` and `complex_package`. All four original MAIN methods return zero at their declared DSDT widths. Changing the initial failure count to one in the first two tables changes MAIN to one. Replacing the operand of LNot with zero returns Ones at the selected width. The nested package test changes the innermost Integer from 999 to 1000 and follows all eight indices to verify it. [Original tests and controls](../../../../tools/checks/acpi/method/fixtures/tables/original_main_tables.omg)

By default the hosted runner declares that it has no kernel debugger. The original
`complex_package` MAIN builds its eight-level Package, writes it to Debug and
returns zero. The default library mode still exposes an unresolved debug
service. Module and method code share the selected mode.
[Debug output and BreakPoint checks](../../../../tools/checks/acpi/method/operators/control/debug_output.omg) · [Nested-size checks](../../../../tools/checks/acpi/method/objects/packages/nested_sizes.omg)

The pinned `package_sizeof` regression has its own
[reference-expression fixture](../../../../tools/checks/acpi/method/objects/size_references.omg). The remaining ASL
assets include declarations, firmware methods with other names and tests
of module-level execution. Their verification scopes are recorded separately
in the inventory.

## ASL embedded in Rust tests

The same runner executed 18 unmodified `const AML` bodies with root MAIN
from `bank_fields.rs`, `de_ref_of.rs`, `index_fields.rs`, `normal_fields.rs`
and `operation_region.rs` at the same pin. The test inventory records each
TermList length, DSDT width, result and failure offset in `embedded_asl`.
The Rust harness and its custom handlers have separate execution status.

- Both engines returned zero for DerefOf of an indexed byte and a named String path.
- Both rejected DerefOf of a direct named BufferField in three fixtures,
  including a method-local CreateByteField after Store. Both engines reached
  DerefOf. Cathedral reported UnsupportedValue at offset 36 for the local
  field, and ACPIExec reported AE_AML_OPERAND_TYPE.
- Thirteen field and region methods reached Cathedral's UnresolvedRegion
  boundary. ACPIExec returned zero with its simulated handler in all thirteen.
  The method-local OperationRegion fixture declares the region from Arg0 and
  installs its Field. Cathedral stops at the first Store at TermList offset 38.

The three numeric BufferField cases also run in the native suite at both
widths. The original methods first read a byte value of 0xaa and then attempt
to dereference that Integer. An explicit `RefOf(BF00)` gives DerefOf a
reference in each control, so the subsequent subtraction returns zero.
ACPICA agreed on both outcomes. The pinned Rust tests accept all three
original methods. [Original and control TermLists](../../../../tools/checks/acpi/method/fixtures/tables/pinned_returns.omg)

The native method suite also includes the original TermLists for the two
successful DerefOf cases above and the pinned four-opcode stray-One body
wrapped in MAIN. Each returns zero at both AML widths. The three pinned
Rust tests pass independently, and ACPIExec returns zero for each table.
[Native fixtures](../../../../tools/checks/acpi/method/fixtures/tables/pinned_returns.omg)

### Embedded String Store examples

The runner also executed two original `const ASL` tables from
`tests/uacpi_examples.rs` at the same pin, each with a 32-bit DSDT.
In `implicit_case_semantics`, storing an Integer to a named String made
MAIN return 0xFFFFFFFF in both Cathedral and ACPIExec. In
`buffer_size_mutability`, two String stores grew their destinations and
both engines returned zero. These are engine observations. The inventory
retains the Rust test status and the external source-origin review.

### Original table initializers

Seven compiled TermLists from the pinned ASL assets run in the native
firmware-namespace suite at both integer widths. ACPICA 20250404 checked
the original revision-1 DSDTs. The hosted runner also exercises each table
with one changed input or operand. [Original inputs and native assertions](../../../../tools/checks/acpi/method/fixtures/tables/original_initializers.omg)

| Pinned ASL | Observed state |
| --- | --- |
| `while.asl` | X, Y and CNT reach 5. Z stays at zero after Continue. |
| `incdec.asl` | Y keeps 3 after X is decremented to 2. |
| `method.asl` | FOO and the initialized Y both return 0x3f. |
| `object_type.asl` | TYPS records 1 for the Integer, 2 for the String and 3 for the Buffer. |
| `power_res.asl` | On one Program, _STA returns 0, then 1 after _ON, then 0 after _OFF. |
| `scopes.asl` | The two Y objects retain 0 and 15. MY_Y aliases the second. Root Z is 413. |
| `buffer_fields.asl` | X contains ff0102030405060708090a0b0c0d0000 and Y is 0x07060504. |

### Module initialization

The named runner initializes the submitted table at its DSDT Integer width.
Module-level Store, Increment and Decrement use the same operand and method
stack as an ordinary AML method. Declarations and statements execute in
source order, including in a Device scope. A failed initializer reports its
TermList offset and discards the partial namespace.

These original tables were assembled with iASL -oa at the pinned revision.
All six used 32-bit Integers. The first five rows have identical Cathedral
and ACPIExec 20250404 results.

| Upstream ASL | TermList bytes | Named observations |
| --- | ---: | --- |
| incdec | 43 | X = 2, Y = 3 |
| method | 48 | FOO() = 0x3f, Y = 0x3f |
| object_type | 115 | TYPS.INT = 1, TYPS.STR = 2, TYPS.BUFF = 3 |
| buffer_fields | 164 | X = ff0102030405060708090a0b0c0d0000, Y = 0x07060504 |
| power_res | 60 | _SB.PIDE._STA() = 0 |
| thermal_zone | 377 | _SB.TZ0._TMP() reaches UnresolvedRegion at 0x80. ACPIExec reads zero from its simulated region. |

The native [initialization checks](../../../../tools/checks/acpi/method/namespace/module/module_terms.omg) also cover scope,
module locals across declarations, a nested method, arithmetic wrap at
both Integer widths, exact and exhausted fuel, rollback after division by
zero and rejection of a subsequent call using the wrong DSDT width.

### Module control flow

The pinned 96-byte while.asl TermList executes four module-level loops, including
Break, Continue and Decrement in a predicate. The final values of X, Y, CNT and
Z were 5, 5, 5 and 0 in both Cathedral and ACPIExec 20250404.

The independent native fixture combines an iASL External block, If/Else, a
method call inside a branch, an arithmetic destination and CopyObject through
a module local. Both engines returned 0x24. An appended infinite loop exhausts
one 256-turn table budget and discards the earlier writes. [Initialization checks](../../../../tools/checks/acpi/method/namespace/module/module_terms.omg)

### Persistent declarations in conditional blocks

An executed module If, Else or While can install Name, Alias, Method,
External, Mutex, Event, OperationRegion, Field, IndexField, BankField and
buffer-field declarations through the table loader. Each installation consumes
one turn of the table budget. A method called from inside the block keeps its
invocation-local names. Scoped containers use the same table loader and bounded control stack.

In a 146-byte DSDT assembled with iASL 20250404, the taken branch declares
an integer, alias, four-byte buffer, byte field and method. The buffer becomes
`01 55 03 04`, both integer names read 42, and both the branch's method and
the table's MAIN return 127. Changing the flag to zero takes the Else
declaration and skips the method. The canary covers exact and exhausted fuel
and a Name truncated by its enclosing If package.
[Conditional cases](../../../../tools/checks/acpi/method/namespace/module/module_declarations.omg)

### Scopes inside module control flow

A conditional block can create Device, Processor, PowerResource and
ThermalZone containers and reopen a Scope. Relative declarations and
method definitions use the entered namespace. Normal exit, Break and
Continue restore the enclosing path and its name lookup context.

An independently assembled 143-byte DSDT creates a Device inside If, adds a
name in a second If and reopens the Device. Both the native runner and
ACPIExec 20250404 report `DEV0.VALU` as 50, `DEV0.HERE()` as 67, and
`MAIN()` as 1. The native unwind control gives the outer and inner
namespaces separate TICK counters. Continue and Break across two reopened
scopes leave the outer counter at three and the inner counter at two.
ACPIExec 20250404 left MAIN unresolved in that latter table. Those unwind
results describe Cathedral's bounded control-stack behavior.

At each Integer width the hosted runner also admitted seven nested scopes
inside one If and rejected eight on the eight-block control limit. Four
outer scopes with four conditional scopes fit the namespace depth limit.
Adding a fifth conditional scope reaches Depth. [Native scoped cases](../../../../tools/checks/acpi/method/namespace/module/module_scopes.omg)

### Named sizes in module declarations

The pinned 144-byte package.asl TermList declares BAL while LEN holds five
and BAZ after a Store changes LEN to ten. The hosted runner reads LEN back
as ten. The native fixture checks both package lengths and every member
against ACPIExec 20250404. BAL contains 1, 2, 3, 4 and one uninitialized
slot. BAZ contains 4, 11, 16 and seven uninitialized slots.

A second table uses an alias and a root-qualified count from a child Device.
It checks zero-filled buffers, a longer buffer initializer and validated
surplus package members. MAIN returns 0x30312 in Cathedral and ACPIExec.
The declaration-only loader retains its width-independent profile.
[Fixtures](../../../../tools/checks/acpi/method/namespace/module/module_sized_data.omg)

A module Name can also use a Local, conversion, arithmetic expression or
method call as a Buffer size or VarPackage count. When the static parser
reaches one of those operands, the initializer resumes on the table's
execution frame. It keeps the declaration scope, remaining work budget and
normal table ownership for the new name. Forward package references retain
their paths. A size method can install a catalog table and continue its caller.

ACPIExec 20250404 and Cathedral both returned 322 from COUNTSEQ, which uses
two size-method calls to construct Buffers of three and two bytes. TABCOUNT
also checks a forward reference, a Device-local count and a Name declared
inside If. Cathedral retained the byte 0x11 from the declared BufferField
member before its backing changed to 0x22. ACPIExec returned 0x22 for both
queries. Cathedral evaluated the surplus initializer size, giving five calls
in total. ACPIExec reported four. The separate catalog example returned five
on a miss and fifteen after installing the supplied child.

A failed secondary declaration restores the previously installed source,
objects and counter even when its size method already changed that counter.
The same source unit can then succeed after a value-budget failure.
[Table size and retry cases](../../../../tools/checks/acpi/method/objects/packages/table_package_sizes.omg)

### Field and conversion tables

The native suite retains the original TermLists from four more ASL assets.
The fields table requests two 16-bit reads at 0x40000 and 0x40002 for A.
The complete thermal table reaches the firmware namespace limit at offset
0x13a. In an isolated namespace, all five thermal reads and the one-bit
policy Store expose the original embedded-controller offsets. The two
conversion tables retain their reported Empty and Encoding outcomes at
both integer widths. ACPICA 20250404 returned zero from both MAIN methods.
The controls use the String "0" for logical zero and a numeric String for
ToInteger. Both engines return zero from those controls.
[Original field and conversion checks](../../../../tools/checks/acpi/method/fixtures/tables/original_field_and_conversion_tables.omg)

### Remaining pinned tables

The inventory records an observed verification scope for each of the 19 ASL
assets. These three exercise namespace structure and table ingestion.

- The named runner and ACPIExec 20250404 read five values from scopes.asl.
  Both returned 320 for _SB.X, zero for _SB.Y, 15 for _SB.PCI0.Y and its
  alias _SB.FOO.MY_Y, and 413 for the root name Z.
- iASL assembled multi_table.asl into two consecutive 64-byte tables. The
  native loader processes their original 28-byte TermLists in separate source
  units. The DSDT field A binds to the 4096-byte region at 0x40000. The SSDT
  field B binds to the 4096-byte region at 0x50000. Both field origins
  survive the second load. Shortening the SSDT by one byte rejects its field
  and preserves the DSDT. The public `--tables` runner loads the original
  combined file and reports the same region bases and lengths for MEM and
  MEMB. ACPIExec loaded both tables and returned zero for
  both fields using simulated SystemMemory. [Two-table check](../../../../tools/checks/acpi/loader/names/pinned_multi_table.omg)
- The firmware capture assembles into a 4,477-byte DSDT. The native reader
  validates its header, finds the 1,852-byte _SB.PCI0._PRT initializer at
  full-table bytes 0x600 through 0xd3b, and resolves all 128 device/pin
  combinations to the same five link devices and source index zero as
  ACPIExec. The input exceeds the module interpreter's 1024-byte TermList
  limit. The capture stays in the pinned checkout pending redistribution
  review. [Full-table check](../../../../tools/checks/devices/edu-register/routing/pinned_routing.omg)

~~~sh
iasl -oa -p /tmp/pc-bios "$ACPI_PIN/tests/pc-bios_acpi-dsdt.asl"
omega build --target linux_x86_64 --build-dir build/edu-register-canary tools/checks/devices/edu-register/build.omg
build/edu-register-canary/cathedral_edu_register_canary prt < /tmp/pc-bios.aml
~~~

The debugger's bulk return buffer is smaller than the complete routing
package. To obtain the independent results, load this auxiliary SSDT
alongside the original DSDT and evaluate RROW for indices 0 to 127.

~~~asl
DefinitionBlock ("", "SSDT", 2, "CATH", "ROUTEROW", 1) {
    External (\_SB.PCI0._PRT, PkgObj)
    Method (RROW, 1) { Return (DerefOf (Index (\_SB.PCI0._PRT, Arg0))) }
}
~~~

### Computed buffer-field declarations

Table initialization evaluates the source, position and optional width of
CreateBitField, CreateByteField, CreateWordField, CreateDWordField,
CreateQWordField and CreateField. The resulting name survives initialization
and references the selected backing buffer. A declaration inside a taken If
uses the same operands and namespace rules.

In a 169-byte DSDT, a method increments a counter each time a position or
width is needed. The table creates a byte field at byte one and a variable
field spanning eight bits from bit 12. A store through the byte field changes
its backing to `11 65 33 44 00 00 00 00`. Cathedral and ACPIExec report
three calls, Integer 0x65 for the byte field, and the one-byte Buffer `36`
for the variable field. Both DSDT widths give the same results. An out-of-range
position rejects the table and discards the counter increment.
[Native checks](../../../../tools/checks/acpi/method/namespace/module/module_buffer_fields.omg)

The DSDT runner starts with the standard scopes, the predefined `\_REV` Integer and the `\_GL` Mutex identity. The selected DSDT width applies to all input tables. [Initial namespace](../../../history/hardware/acpi/pipeline/PORT.md#initial-firmware-namespace)

### PCI configuration address declarations

Pass `--pci-address` after an absolute OperationRegion path to evaluate its
scope-local PCI address properties. With the original
`test_region_in_pci_device` table, the command
`upstream-method 32 '\TEST.MEM' --pci-address` reads the DSDT on standard
input and reports 0x0000000000040311. The packed value places the segment
in bits 31–16, the bus in 15–8, the device in 7–3 and the function in 2–0.
The runner lists any absent properties that defaulted to zero. This mode
also accepts a table set via the existing leading `--tables` option.
[Evaluation semantics](../../../history/hardware/acpi/pipeline/PORT.md#pci-configuration-region-address-metadata)

Use `--pci-field` with an absolute normal Field path to inspect the declared
function, first configuration byte, exclusive end, native width and count.
With the same pinned table, the following query reports one byte at 0x50.

~~~sh
upstream-method 32 '\TEST.DATA' --pci-field < test_region_in_pci_device.aml
~~~

### Supplying a LoadTable catalog

Pass `--catalog` before the width and provide a DSDT followed by complete OEMx
definition blocks. The hosted runner validates and registers the OEM tables in input order before executing the DSDT initializer. A module-level lookup which misses returns Zero. On a match the DSDT can load the selected table, and that table can load another. All installed tables share the sixteen source slots and the same packed 1,024-byte TermList budget.
A named method can then install one using AML LoadTable. A DSDT alone supplies
an empty catalog. The limit is 16 OEM tables of 256 bytes each.

~~~sh
cat base.aml conditional.aml | upstream-method --catalog 64 '\MAIN'
~~~

In the [reference fixture](../../../../tools/checks/acpi/method/tables/catalog_loads.omg) MAIN loads TABLEONE, calls
its PLUS method and returns 49. A query for TABLETWO loads the other table.

### Locating a DataTableRegion

Supply a DSDT followed by one complete SDT and its physical base. Use
`--region-reserved` or `--region-nvs` according to its firmware memory-map
classification. The option declares that the exact SDT extent is covered by
that range. The base accepts unsigned decimal and 0x-prefixed hex at either
AML width. A named OperationRegion query prints its base, length and scope.

~~~sh
cat regions.aml tableone.aml | upstream-method --region-nvs 0x100001000 32 '\DEV0.TAB0'
~~~

### Inspecting SystemMemory and SystemIO fields

The `--linear-field` query prints the address space, first and last byte, access width and count, and number of partial Preserve reads required by a write. On the original narrow-access table, the following command reports two byte accesses at ports 0x42 and 0x43.

~~~sh
upstream-method 32 '\B' --linear-field < test_narrow_access_store_and_load.aml
~~~

[Reference tables and limits](../../../history/hardware/acpi/pipeline/PORT.md#systemmemory-and-systemio-field-addresses)

### Inspecting a method's unresolved Field access

If an initializer stops before the requested method can run, `--field-request`
prints the module failure followed by the captured field details and exits 3.
For a method that fails while loading a child SSDT, it prints the method's
Load offset and the child's field details and exits 4.
[Table initialization and rollback](../../../history/hardware/acpi/pipeline/PORT.md#field-requests-during-table-initialization)

Use `--field-request` with a zero-argument method to inspect a named Field, BankField or IndexField read or direct integer Store that stopped the method. The diagnostic includes the region address space, base, length and declaring scope. A Store also reports the evaluated Integer. SystemMemory and SystemIO also show the checked access geometry. The method retains its normal failure offset and the query exits with status 4.

~~~sh
upstream-method 32 '\MAIN' --field-request < test_region_in_method.aml
~~~

This original method reports a one-byte Store of 0xa5 at 0x40000, in the private scope `\RDWR`. [Original reference and scope lifetime](../../../history/hardware/acpi/interpreter/execution/PORT.md#normal-field-requests-at-the-region-boundary)

For a BankField, `--field-request` prints the bank selector Store followed
by the payload operation. Running the original `test_basic_bank_store_and_load`
MAIN reports a selector of zero at 0x40000 and a Store of 0xa55a at 0x40006.
[BankField access and scope](../../../history/hardware/acpi/interpreter/execution/PORT.md#bank-selection-at-the-field-service-boundary)

For an IndexField, the same query shows the operation, first and last
aligned index, byte stride, datum count and register declarations. With the
pinned `test_index_narrower_than_data` DSDT, the first Store targets indices
4 and 5 at a stride of one byte. The declared index and data registers both
span two bytes. [Reference traces and bounds](../../../history/hardware/acpi/interpreter/execution/PORT.md#indexed-field-requests)

### Embedded-controller fields

Use `--linear-field` on a named EmbeddedControl field for its inclusive
controller byte offsets and transfer count. Use `--field-request` on a method
to report the first outstanding read or Store. In the focused thermal-zone DSDT,
`\_SB.EC0.TMP` describes two byte transfers starting at offset 1, and
`\_SB.TZ0._TMP` requests those same bytes. The method exits with code 4
and `UnresolvedRegion`. The initializer and table bounds for the complete
upstream DSDT are recorded in the [port notes](../../../history/hardware/acpi/pipeline/PORT.md#embedded-controller-field-offsets).

### Connection buffers on an unresolved Field

For a normal GPIO or GenericSerialBus Field, `--field-request` prints
`Connection Buffer` followed by the exact bytes captured at the failing
access. A missing name, an unavailable Buffer and a deferred inline size
each produce their own diagnostic. The method exits with code 4 for the
unresolved region access. [Connection lookup and fixture](../../../history/hardware/acpi/aml/namespace/field-namespace.PORT.md#connection-buffers-at-the-field-service-boundary)

After the bytes, the runner reports the GPIO controller and its ordered
descriptor pins, or the I²C controller, address and speed. A failed
descriptor check prints its diagnostic without any decoded pins or bus
address. [Resource and template checks](../../../history/hardware/acpi/resources/PORT.md#resource-descriptors-on-connected-field-requests)

### SMBus field requests

Use `--field-request` on a method that reads or writes an SMBus Field.
For a Word Field at byte offset 0x20 in region 0x4210, the runner reports
slave address 0x42, AttribWord and command 0x30. A Store also prints the
captured input Buffer. An invalid Field declaration leaves the address and
command undecoded. A method awaiting the controller exits with code 4.
[Protocol and Buffer checks](../../../history/hardware/acpi/pipeline/PORT.md#smbus-field-protocols-and-buffers)

### Timing and fatal service requests

Use `--service-request` with a zero-argument method to inspect an
outstanding Stall, Sleep or Fatal. The runner reports durations in
microseconds for Stall and milliseconds for Sleep. Fatal prints its type,
code and argument. Method failures exit with code 4. Initializer failures
exit with code 3 and can report the same requests. The runner leaves the
interpreter stopped at the pending operation.
[Execution and argument checks](../../../history/hardware/acpi/interpreter/execution/PORT.md#arguments-at-the-timing-and-fatal-service-boundary)

### Notification service requests

For Notify, `--service-request` prints the receiver kind, its absolute
primary path when present, and the notification value. For example, an
alias to a nested device can produce `Notify Device \PARN.CHD0
0x0000000000000080` on one line. The request remains available after an
initializer fails or a method's private names retire.
[Receiver and alias checks](../../../history/hardware/acpi/interpreter/execution/PORT.md#notification-receivers-at-the-service-boundary)


An empty Event with a positive timeout reports its resolved receiver and
either a millisecond count or an indefinite wait under `--service-request`.
Polling an empty Event and consuming an available signal complete immediately.
[Event wait examples and limits](../../../history/hardware/acpi/interpreter/execution/PORT.md#event-signals-and-waits)

Shared mutex requests report Acquire or Release, the primary mutex name
and its SyncLevel. Operations on the predefined firmware mutex report
`Global Lock`. Acquire adds a line with the timeout in milliseconds or
`indefinite`. The method or module retains its ordinary
`UnresolvedSynchronization` result.
[Lock semantics](../../../history/hardware/acpi/interpreter/execution/PORT.md#shared-mutex-requests)

A shared Serialized method can require synchronization at entry. With
`--service-request`, the runner prints the method's absolute declaration path
and its SyncLevel. A direct call to a method declared at level three produces
`Serialized Method \GLOB level 0x0000000000000003`. Calls through aliases and
methods in loaded tables retain the declaring name.
[Entry and rollback checks](../../../history/hardware/acpi/interpreter/execution/PORT.md#shared-serialized-method-entry)

### Timer reads and debugger stops

A Timer read with `--service-request` prints `Timer 100-nanosecond ticks`.
With `--debugger`, `--service-request` prints the value of a pending write
to Debug. Integer values appear in hexadecimal. Strings and Buffers have
distinct labels followed by their bytes in hexadecimal. For example, a
write of `Buffer(){0x11,0,0xfe,0x55}` prints `Debug Buffer 1100fe55`.
A Package prints its members in breadth-first order. Member indices, counts
and the first child index are hexadecimal. Each String or Buffer displays
its logical bytes. The original `complex_package` MAIN produces 51 members
at both widths, including the deepest Integer 999 and nine uninitialized
elements. The runner also retained all 10,240 bytes of a Package holding
forty full-size Buffers. A method that first needs a Timer or region read reports that
earlier request.

To observe BreakPoint, pass `--debugger` before the table or width argument.
For example, `upstream-method --debugger --tables 64 '\MAIN' --service-request`
prints `BreakPoint` when the method reaches the statement. The switch selects
the interpreter profile that requests a debugger service. The caller can
inspect the pending operation before supplying any host response.
[Clock and debugger semantics](../../../history/hardware/acpi/interpreter/execution/PORT.md#timer-reads-and-debugger-stops)

### Inspecting the source of a Field Store

With `--field-request`, a stopped Store prints the evaluated source before
the register description. `Store buffer 00a500` includes the embedded and
trailing zeroes. `Store string 4142` represents the two characters in "AB".
BankField reports the selector write separately. IndexField also reports the
index range, stride and Preserve-read count. The host can inspect these values
after a method-local source retires. The interpreter remains stopped at the
request. [Source and target coverage](../../../history/hardware/acpi/interpreter/execution/PORT.md)

### Inspect a pending field read in a supplied SDT

Use `--table-field` with `--region-reserved` or `--region-nvs`. Supply the
AML table followed by the complete SDT whose bytes the host may inspect.

```sh
cat methods.aml oem-table.aml | upstream-method --region-reserved 0x1000 64 '\FILD' --table-field
```

The runner prints the original method or module fault, followed by the
snapshot Integer, Buffer or reason the read could not be satisfied. A read
of the OEM1 signature prints `Snapshot Integer 0x00000000314d454f`. The
exit status remains 4 for a stopped method and 3 for a stopped initializer.
[Read scope and width handling](../../../history/hardware/acpi/aml/namespace/operation-regions.PORT.md#reading-a-field-from-a-copied-table)

For an ordinary SystemMemory, SystemIO or EmbeddedControl field Store,
`--field-request` also prints the source pass count and the first native
operation. The original narrow SystemIO example reports a byte write of
0x5a at port 0x40. A partial Preserve field reports a read of the previous
word. The diagnostic stops there until a caller supplies the corresponding
completion. An empty String has zero passes. A Global Lock request or an
invalid address produces no native operation.
[Normal field transfer](../../../../source/platform/libraries/acpi/pipeline/fields/normal_store_pass.omg)

For a BankField Store, `--field-request` prints the first pending selector
operation after it validates both the selector and the payload. A partial
selector can require a Preserve read. An oversized bank value or a Global
Lock requirement prevents the first native request. A caller using the
pipeline can supply the selector response and inspect the payload operation.
[BankField Store completions](../../../history/hardware/acpi/field_protocol/PORT.md#bankfield-store-completions)

For an admitted IndexField read, `--field-request` prints the first native
index-register request, including its address, width and value for a write.
The checked reader advances through the data register only after the selector
has completed. The raw and table-catalog queries cover the five original
index-field layouts, with read-only methods added to observe their first
selection independently of earlier Stores.
[IndexField read completions](../../../history/hardware/acpi/field_protocol/PORT.md#indexfield-read-completions)

An indexed Store reports its source pass count and the first native operation
on IndexName. A partial field can require another selection between reading
its previous value and writing its updated value. The native suite follows
the whole sequence, including the independent update rule of DataName.
[IndexField Store completions](../../../history/hardware/acpi/field_protocol/PORT.md#indexfield-store-completions)

For a BankField read, `--field-request` exposes the first native selector
operation. A partial Preserve selector begins with a read of its previous
word. The reader completes that selector before exposing the data operand.
[BankField read completions](../../../history/hardware/acpi/field_protocol/PORT.md#bankfield-read-completions)

Use `--evaluate-table-fields` on a named method to continue its value reads
from a supplied SDT. For example, append an OEM table to a DSDT and run
`upstream-method --region-reserved 0x1000 64 '\HEAD' --evaluate-table-fields`.
A method that returns reads from several fields can now finish and print its
normal result. SystemIO, locked fields and writes remain pending. Choose
`--table-field` to inspect the first read at the point where execution stops.
[Copied-SDT method evaluation](../../../history/hardware/acpi/aml/namespace/operation-regions.PORT.md#continuing-a-named-field-read-from-a-supplied-sdt)

Combine the option with `--initialize-devices` to supply the same copy to
the root and system bus initializers and the device walk before the query.

```sh
cat initcopy.aml oem1.aml | upstream-method --region-reserved 0x1000 64 --initialize-devices '\MAIN' --evaluate-table-fields
```

The [initialization fixture](../../../../tools/checks/acpi/method/tables/device_table_reads.omg) returns 240. Without
`--evaluate-table-fields`, initialization stops at the first read in `\_INI`.

For a field reached through DerefOf, `--field-request` shows a Read when a
consumer needs the value. ObjectType can inspect the descriptor without a
read. A descriptor returned directly to the command line reports
UnsupportedValue. The pinned de_ref_of reference and String-path fixtures
also check that changes to the original byte or named integer reach the
method result at both AML widths.

With `--evaluate-table-fields`, a method can read a field in the supplied
table through a String path, a named Package element, or an explicit RefOf
consumed by arithmetic. A field descriptor can pass through a method return
before its caller needs the value. The read resumes after the completed
expression. Any side effects in that method run once. Wide fields yield
Buffers, including when a later Index selects an individual byte.
