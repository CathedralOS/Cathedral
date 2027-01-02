# Native AML method execution

[Tools](../../index.md) · [Source](../../../../tools/checks/acpi/method/)

This canary loads a 214-byte AML term list through the public program API and
executes its methods against the resulting namespace. The x86-64 Linux
executable checks integer results, object types, byte contents and error outcomes. It
also checks wrong arity on PLUS and exhaustion after one execution step on TEST.

```sh
omega build --target linux_x86_64 --build-dir build/acpi-method-canary tools/checks/acpi/method/build.omg
(ulimit -s unlimited && build/acpi-method-canary/cathedral_acpi_method_canary)
```

ACPICA 20250404 assembled the following definitions inside a revision-2 SSDT
and evaluated the results below. The canary contains only the table payload.

```asl
Method (TEST, 0) { Return (One) }
Method (PLUS, 2) { Return (Add (Arg0, Arg1)) }
Method (BRCH, 1) {
    If (Arg0) { Return (0x2A) }
    Return (0x11)
}
Method (NEST, 0) { Return (PLUS (BRCH (One), One)) }
Name (DATA, Buffer () { 0x41, 0x42, 0x43, 0x44, 0x45 })
Method (TEXT, 0) { Mid ("ABCDE", One, 3, Local0) Return (Local0) }
Method (BYTE, 0) { Mid (DATA, 2, 2, Local1) Return (Local1) }
Method (LBUF, 0) { Return (Buffer (4) { 0x11, 0x22 }) }
Name (PACK, Package () { 0x11, 0x22, 0x33 })
Method (SBUF, 0) { Return (SizeOf (DATA)) }
Method (SPKG, 0) { Return (SizeOf (PACK)) }
Method (SLOC, 0) { Mid ("ABCD", One, 3, Local0) Return (Subtract (SizeOf (Local0), One)) }
Method (SARG, 1) { Return (SizeOf (Arg0)) }
Method (SSTR, 0) { Return (SARG ("XYZ")) }
```

| Invocation | Result |
| --- | ---: |
| TEST() | 1 |
| PLUS(18, 24) | 42 |
| BRCH(0) | 17 |
| BRCH(1) | 42 |
| NEST() | 43 |
| TEXT() | String `BCD` |
| BYTE() | Buffer `43 44` |
| LBUF() | Buffer `11 22 00 00` |
| SBUF() | 5 |
| SPKG() | 3 |
| SLOC() | 2 |
| SSTR() | 3 |

The q35 DSDT's DBUG method also subtracts one from the size of a local.
The native check uses that expression on its own. SARG(17) returns
`UnsupportedValue` under the port's pinned size-query contract. ACPICA
returns 8 for that integer in a revision-2 SSDT.

The canary reads returned objects from the program's retained store. It also
checks insufficient result-byte and result-object quotas, a String missing
its terminator within the active frame, a rejected parent operand, a full
object store and a discarded literal.

## Runtime Buffer sizes

AML methods can construct a Buffer using a Local, argument, named value,
arithmetic expression or method return for its size. Size evaluation stops
at the package boundary. The remaining initializer bytes may contain any
byte value. A larger size pads the initializer with zeros, and a smaller
size retains every supplied byte. [Method fixture](../../../../tools/checks/acpi/method/objects/dynamic_buffers.omg)

Twelve of thirteen methods at each DSDT Integer width agreed with ACPIExec
20250404. The 275-byte fixture includes zero-length Buffers, String and Buffer
size conversions, an initializer containing AML opcode bytes, and a nested
method with an observable side effect. The 257-byte result exceeds Cathedral's
256-byte per-object limit and returned Capacity. ACPIExec returned 257 bytes.

## SizeOf reference expressions

The 60-byte TermList assembled by iASL 20250404 with `-oa` from the pinned
upstream package regression now runs unchanged. MAIN reads sizes 3 and 1
from a three-element package and its first nested package and returns zero.
[Original regression for issue 282](https://github.com/rust-osdev/acpi/blob/257aa561aa190f1cfe2de5d1a4f0af9d09ff1db5/tests/package_sizeof.asl)

SizeOf accepts Index, RefOf and DerefOf wherever its object operand is
expected. Its Index target and index expression run once. The canary returns
11 after saving the selected five-byte Buffer in a Local, querying it twice
and incrementing a counter once. An out-of-range Index propagates its bounds
error. Byte fields and declared BufferField identities return UnsupportedValue.
[Native methods](../../../../tools/checks/acpi/method/objects/size_references.omg)

ACPI 6.6 defines sizes for Buffers, Strings, Packages and references to them.
An indexed Integer remains outside that set in Cathedral. ACPIExec 20250404
reports 4 or 8 for this case according to the DSDT revision.
[ACPI 6.6 SizeOf](https://uefi.org/specs/ACPI/6.6/19_ASL_Reference.html#sizeof-get-data-object-size)

## Explicit Buffer conversion

A 117-byte AML payload exercises opcode 0x96 through the same public
program entry. Assemble this fixture with ACPICA 20250404 and `iasl -oa` to
preserve the conversion instructions.

```asl
DefinitionBlock ("", "SSDT", 2, "CATH", "EXPLBUFF", 1) {
    Name (DEST, 0x11)
    Method (BINT, 1) { Return (ToBuffer (Arg0)) }
    Method (BSTR, 0) { ToBuffer ("AB", Local0) Return (Local0) }
    Method (BEMP, 0) { Return (ToBuffer ("")) }
    Method (BBUF, 0) { Return (ToBuffer (Buffer () { 0, 0xFE, 0 })) }
    Method (BNAM, 1) { ToBuffer (Arg0, DEST) Return (DEST) }
    Name (PKG0, Package () { One })
    Method (BPKG, 0) { Return (BNAM (PKG0)) }
    Method (BGET, 0) { Return (DEST) }
}
```

| Method | Expected result |
| --- | --- |
| BINT(0x8877665544332211) | `11 22 33 44 55 66 77 88` at 64 bits, `11 22 33 44` at 32 bits |
| BSTR(), BEMP() | `41 42 00` and a zero-length Buffer |
| BBUF() | `00 FE 00` |
| BNAM(0xA5) | DEST changes from Integer to Buffer containing `A5 00 00 00 00 00 00 00` |
| BPKG(), then BGET() | Package conversion fails and DEST retains those eight bytes |

ACPICA acpiexec evaluated the revision-2 table with 64-bit Integers. The native
canary also calls BINT with the port’s 32-bit Integer setting. For the empty
String, ACPICA returned a one-byte Buffer containing zero. Cathedral follows
the zero-length exception in ACPI 6.6 §19.6.138 and the existing explicit
conversion helper.

Two direct retirement checks reject a malformed parent operation and a full
object store. Both preserve the integer target and the allocation count.

## Explicit numeric String conversion

The canary appends the following 130-byte AML payload to the explicit Buffer
fixture. ACPICA 20250404 assembled the SSDT with `iasl -oa`.

```asl
DefinitionBlock ("", "SSDT", 2, "CATH", "NUMTEXT", 1) {
    Name (TARG, One)
    Name (BYTS, Buffer () { 0, 0x0A, 0xFF })
    Method (DINT, 1) { Return (ToDecimalString (Arg0)) }
    Method (HINT, 1) { Return (ToHexString (Arg0)) }
    Method (DBUF, 0) { ToDecimalString (BYTS, Local0) Return (Local0) }
    Method (HBUF, 0) { Return (ToHexString (BYTS)) }
    Method (HTXT, 0) { ToHexString ("012x", TARG) Return (TARG) }
    Name (BIGB, Buffer (65) {})
    Method (HOVF, 0) { Return (ToHexString (BIGB, TARG)) }
    Method (HGET, 0) { Return (TARG) }
}
```

Both interpreters returned decimal `4294967338`, hexadecimal `0x2A`,
byte lists `0,10,255` and `0x00,0x0A,0xFF`, and the original String
`012x` through the named target. With 32-bit Integers the native canary
returned `42` for DINT(0x10000002A).

ACPICA returned 324 characters for HOVF. Cathedral’s 256-byte result limit
rejects this expansion, and HGET confirms the original target survives.

## Bounded ToString conversion

ACPICA 20250404 assembled this independent 169-byte AML payload with `iasl -oa`.

```asl
DefinitionBlock ("", "SSDT", 2, "CATH", "BUFTEXT", 1) {
    Name (DEST, 0x22)
    Name (DATA, Buffer () { 0x41, 0x42, 0, 0xFE })
    Method (TEXT, 2) { Return (ToString (Arg0, Arg1)) }
    Method (TNAM, 1) { ToString (DATA, Arg0, DEST) Return (DEST) }
    Method (TINT, 0) { Return (TEXT (0x44434241, 3)) }
    Method (TSTR, 0) { Return (TEXT ("ABCD", 2)) }
    Method (TMAX, 0) { Return (TNAM (Ones)) }
    Method (TZER, 0) { Return (TNAM (Zero)) }
    Method (TLEN, 0) { Return (TNAM ("1")) }
    Method (TERR, 0) { ToString (Buffer () { 0xFE }, One, DEST) Return (DEST) }
    Method (TGET, 0) { Return (DEST) }
}
```

ACPICA and Cathedral returned `ABC`, `AB`, `AB`, an empty String and `A`
for TINT through TLEN. The tests exercise source and length conversions,
maximum length, early NUL and replacement of an Integer target with a String.
ACPICA returned the byte 0xFE for TERR. Cathedral’s bounded ASCII profile
returns Encoding and TGET confirms that DEST still contains `A`.

## ConcatenateResTemplate

The [native resource fixture](../../../../tools/checks/acpi/method/operators/resource_concat.omg) contains AML assembled by
ACPICA 20250404 with `iasl -oa`. LEFT describes IRQ 5. RGHT describes an
eight-port I/O range at 0x3F8. PAIR returns their concatenation, LOCL writes
the reverse order through Local0, and SAVE stores the forward result in a
13-byte named Buffer. ACPICA and Cathedral returned the same bytes.

| Method | Returned Buffer in hexadecimal |
| --- | --- |
| PAIR, SAVE and READ | `22 20 00 47 01 F8 03 F8 03 01 08 79 00` |
| LOCL | `47 01 F8 03 F8 03 01 08 22 20 00 79 00` |
| EMPT, two empty Buffers | `79 00` |

A one-byte input on either side fails before updating the named target. READ
returns the last complete result. Concatenating two vendor descriptors with
128-byte payloads produces a 264-byte resource template in ACPICA. Cathedral
reports Capacity at its 256-byte result limit and preserves the target.

### Concatenate

Opcode `0x73` converts both operands using the first operand's type and commits
the resulting String or Buffer through the normal target machinery. The
fixture runs these unoptimized ACPICA 20250404 method bodies with
`TEXT = "ab"`, `DATA = Buffer () {0x41, 0x42}`, a three-byte named buffer
`DEST`, and a one-element package `PKG0`. [Method fixture](../../../../tools/checks/acpi/method/operators/concat.omg)

| Expression | Eight-byte AML integer mode |
|---|---|
| `Concatenate (TEXT, "cd")` | String `abcd` |
| `Concatenate (0x1122, 0x3344)` | Two little-endian eight-byte integers in one Buffer |
| `Concatenate (TEXT, 0x2A, Local0)` | Local0 contains the String `ab000000000000002A` |
| `Concatenate (DATA, "C")` | Buffer `41 42 43 00` |
| `Concatenate (DATA, Buffer () {0x43}, DEST)` | DEST contains `41 42 43` |

Cathedral and ACPICA agree on all five results. For
`Concatenate (TEXT, PKG0)`, Cathedral uses the existing ACPI Table 19.31
label and returns `ab[Package]`. ACPICA returned `ab[Package Object]`.
Concatenating two 160-byte buffers exceeds Cathedral's 256-byte result
limit. The failed method leaves the prior three bytes in DEST.

With an Integer on the left, a Package or an OperationRegion on the right
contributes zero through the implicit conversion of its bracketed type name.
The fixture compares the resulting eight or sixteen bytes at both DSDT
widths. It also checks `[Operation Region]:`, an unresolved Field read, and
the direct helper with a Device operand. [Method fixture](../../../../tools/checks/acpi/method/operators/concat.omg)

### DerefOf

The method fixture runs opcode `0x83` on both string names and explicit
references. From a method in DEV0, `"BASE"` selects the device's integer 66
and `"\\BASE"` selects the root integer 42. Dereferencing `"TEXT"` returns
the stored string `BASE` after one lookup. Dereferencing `"DATA"` returns
the three bytes `41 42 43`. A missing name and an integer operand fail.
The bounded text parser reports BadEncoding for `A..B`. ACPICA 20250404
reported AE_NOT_FOUND for that string. [Method fixture](../../../../tools/checks/acpi/method/objects/dereference.omg)

The prepared argument cases exercise a reference to BASE and an indexed
eight-bit field in DATA at bit offset 8. ACPICA methods passing
`RefOf (BASE)` and `Index (DATA, One)` to `Return (DerefOf (Arg0))`
returned 42 and 66 respectively.

### Index

The native method fixture checks opcode `0x88` against ACPICA 20250404.
Index keeps the identity of a package element or creates an eight-bit field
in the source buffer or string. A reference saved in Local0 still reads the
new byte after the method overwrites the named buffer. The integer-index
conversion accepts both the string `"01"` and a one-byte buffer.
[Method fixture](../../../../tools/checks/acpi/method/objects/references/indexed.omg)

| Expression | Result |
| --- | --- |
| `DerefOf (Index (Buffer () {0x41, 0x42, 0x43}, One))` | Integer 66 |
| `DerefOf (Index ("abc", 2))` | Integer 99 |
| Two elements of `Package () {0x2A, "end"}` | Integer 42 and String `end` |
| Index with a Local0 or Arg0 destination | DerefOf reads the selected byte |
| Out-of-bounds index or scalar collection | Method fails before returning a value |
| Trying to store the reference into a named Integer | Method fails and the integer retains its prior value |

The failing cases also check that the method kept its original object count.
Computed references in the target grammar of other operators remain open.

## RefOf

The native method fixture executes the ACPICA 20250404 AML for RefOf on a
named integer, an alias, a Local, an Arg and an initially empty Local. The
methods keep a reference, write a new value into the original location and
read it through DerefOf. The direct name returned 0x2A. The alias, Local,
Arg and initially empty Local returned 0x38, 0x33, 0x44 and 0x55. Passing
the named reference to the Arg method also changed the caller's integer to
0x44. The native run checks all seven observations and failed allocation
when only one slot is available for a new cell and its reference.
[Method fixture](../../../../tools/checks/acpi/method/objects/references/reference_of.omg)

## CondRefOf

The [conditional reference fixture](../../../../tools/checks/acpi/method/objects/references/conditional_reference.omg) runs unoptimized
AML from iASL 20250404. ACPIExec returned Ones for an existing integer, Debug
and the system bus, and Zero for the root and a missing external. A missed
lookup preserved a Local initialized to 0x33. Dereferencing successful writes
to a Local returned 0x2A for the named source, 0x40 after mutating its alias,
0x55 for the Local source and 0x66 for the argument source.

Cathedral checks both four-byte and eight-byte Ones. Its initially empty
namespace reports the system bus missing until the fixture adds the scope.
Omitting the destination consumes no object slots. The fixture also checks
rollback when the frame cell fits but allocating its reference would exceed
the 64-object limit. A reference to a typeless level with a destination
requires an object representation. Publishing a Debug reference requires
the unresolved debug service.

## ObjectType of reference expressions

The [native fixture](../../../../tools/checks/acpi/method/objects/references/reference_object_types.omg) uses AML assembled with iASL
20250404. ACPIExec and Cathedral returned Integer (1) for a reference to a
named Integer, String (2) for a package member, and BufferField (14) for an
index into a Buffer. Dereferencing a package member returned Buffer (3).
The Index destination retained the same element and dereferenced to 42 after
the query. An out-of-bounds package index failed. A separate byte mutation
checks that ObjectType rejects an Add operand before evaluating it.

## Indexed Store destinations

The native fixture loads 397 bytes of unoptimized AML from iASL 20250404.
It runs the methods through the public Program API. ACPIExec returned the
following results for the same bytecode. [Method fixture](../../../../tools/checks/acpi/method/objects/references/indexed_stores.omg)

| Operation | Observation |
| --- | --- |
| Replace the String in package slot 1 with 42, then read it | ObjectType 1, value 42 |
| Replace the Integer in slot 0 with a String | ObjectType 2 |
| Write 0x4321 or a Buffer beginning with 0x7E to byte 1 | 0x21 or 0x7E |
| Write to a String byte or to the Buffer inside a package | 0x58 or 0x78 |
| Return Store of 0x4321 or `"XY"` to a Buffer byte | Original Integer 0x4321 or String `"XY"` |
| Save the package Index in Local0 during Store and dereference it | 0x45 |
| Select byte 4 of a three-byte Buffer | ACPIExec AE_AML_BUFFER_LIMIT and Cathedral Bounds |
| Read the outer bytes after the rejected write | 0x11 and 0x33 |
| Write `"XY"` or the empty String to a Buffer byte | 0x58 or 0 |

The package member keeps its position when its value changes type. A byte
write updates exactly eight bits of the original backing object. Whole-object
Store into an existing named Buffer has its own conversion rules.

## Named buffer field operands

The native fixture runs the five fixed-width fields as ordinary method
operands. ACPIExec 20250404 and Cathedral returned 1, 0x34, 0x5634,
0x9A785634 and 0x11F0DEBC9A785634. The Word came through an alias.
A device method returned 0x22 from the last Buffer byte. Adding One to the
byte field returned 0x35. Writing 0xA7 into the backing Buffer changed the
next read of the Word alias to 0x56A7. ObjectType still returned 14 in both
the root and device scopes. [Method fixture](../../../../tools/checks/acpi/method/fields/buffers/static_buffer_fields.omg)

### Explicit field references

The same 408-byte TermList runs 21 methods under each DSDT Integer width.
Cathedral and ACPICA 20250404 agree on all 42 outcomes. ObjectType reports
14 for DerefOf(RefOf(WRD1)) and for a variable-width field. Ordinary method
arguments and Local stores receive the Word as an Integer and the 12-bit
field as a two-byte Buffer. A String path also reads the field value.
DerefOf(Index(BUFF, One)) yields an Integer byte. [Method fixture](../../../../tools/checks/acpi/method/fields/field_references.omg)

A method can return a field identity to another AML method. Adding One in
the caller reads 0x5635 for the Word and 0x342 for the 12-bit field, including
a chain of two Returns for the Word. Exporting the bare field reports
UnsupportedValue in Cathedral and AE_TYPE in ACPIExec. A fixed QWord passed
to a method becomes an eight-byte Buffer at the 32-bit Integer width and an
Integer at the 64-bit width.

## Named buffer field Store destinations

The fixture loads 259 bytes of AML assembled by iASL 20250404. Cathedral
and ACPIExec agree on the following reads after Store. Writing 0x4321 to
a byte field leaves 0x21 in the field. Writing the two bytes 45 67 through
a Word alias produces 0x6745. The String "AB" produces 0x4241. Clearing
bit 1 leaves 0x10 in its backing byte, and the adjacent byte at index 3
remains 0x78. [Method fixture](../../../../tools/checks/acpi/method/fields/named_field_stores.omg)

Return(Store(...)) preserves the full Integer 0x4321, the one-byte Buffer
45, and the String "XY". Passing a Package to the same Word destination
fails in both interpreters. The following method still reads 0x5958, the
value written by "XY" before the failed call.

### Arithmetic writes through Index

An Index used as an arithmetic destination writes through to the selected
Package member or byte of a Buffer or String. As a value operand the same
Index still produces a reference. Increment and Decrement on a Package
member use its implicit Integer value and replace the member with the result.
A byte Index alone has BufferField type and fails as the Integer source of
Increment or Decrement. An explicit DerefOf reads that byte.

The native interpreter and ACPIExec 20250404 agreed on 18 evaluations at
each DSDT width. Increment changed a String package member `"10"` to the
Integer 17. Adding one to a dereferenced byte containing 255 returned
256 and wrote zero. Divide wrote remainder 3 and quotient 4 into separate
bytes, and left the quotient when both destinations selected the same
package member. An out-of-range second destination preserved the first.
[Arithmetic Index methods](../../../../tools/checks/acpi/method/fields/transfers/index_arithmetic.omg)

## Arithmetic writes to named fields

Integer operations write through their named field destinations. Increment
and Decrement read at the active DSDT Integer width, including the implicit
conversion of variable-width fields and wide QWord Buffers. The operation
returns its full Integer result. A byte increment from 0xff returned 0x100
and stored zero in the backing byte. Decrementing zero returned Ones and
stored 0xff. Adding into a Word returned 0x12345678 and stored 0x5678.
[Method fixture](../../../../tools/checks/acpi/method/operators/arithmetic_field_targets.omg)

The 376-byte TermList also exercises an aliased Word, a 12-bit field crossing
two bytes, QWord results under both widths, and Divide writing remainder and
quotient to distinct or identical fields. On the shared target, the quotient
was the final byte. All thirteen method outcomes and the three follow-up
backing reads agreed with ACPIExec 20250404 at each Integer width.

## Inline Package operands

Methods can construct Package literals and VarPackage literals with a constant
count. The runtime validates the nested graph before adding its root to the
parent expression. Integer members use the active DSDT width. String and
Buffer members keep the method's source unit. A named Integer, String, Buffer
or Package member refers to the existing namespace object. Replacing the
member through Index changes the member alone.

The native fixture combines 309 bytes assembled by iASL 20250404 with a
20-byte VarPackage method. The latter uses the same iASL term with its count
operand set to One. ACPICA and Cathedral produced these results.
[Method fixture](../../../../tools/checks/acpi/method/objects/packages/inline_packages.omg)

| Expression or method action | Result |
| --- | --- |
| Select the first Integer or select a String from a nested Package | 0x1234 or "AB" |
| Inspect a Buffer element or read its padded bytes | ObjectType 3 or 41 42 00 00 |
| Pass a four-element, empty or two-element Package to a method | SizeOf 4, 0 or 2 |
| Dereference an omitted member or index past the last member | Uninitialized element or bounds failure |
| Change DATA after creating a Package that names it | The member reads the new value 2 |
| Replace that member with 42 through Index | DATA remains 1 and the member reads 42 |
| Select the first literal VarPackage member | 42 |

The narrow-width native control reads 0xffffffff for Ones. Full-store,
truncated input, mismatched source unit and invalid parent checks preserve
the cursor and store. A discarded valid literal consumes no object slots.
Executable expressions inside package members remain open.

### Runtime VarPackage counts

The count TermArg runs inside the package envelope and consumes method work.
A register, named Integer, arithmetic expression or method return can supply
the count. The runtime converts String and Buffer operands to Integer. It
pads omitted members and validates surplus initializers in scratch storage.
Surplus members consume parsing work and leave the public store unchanged.
[Method fixture](../../../../tools/checks/acpi/method/objects/packages/variable_package_counts.omg) · [ACPI 6.6 Package](https://uefi.org/specs/ACPI/6.6/19_ASL_Reference.html#package-declare-package-object)

Ten of fourteen methods agreed with ACPIExec 20250404 at both Integer widths. Counts of zero and one truncated two supplied initializers, a String "03"
produced three elements, and storing the result of Add while computing the
count yielded an observable sum of eight. The 349-byte TermList also includes
three direct method calls as the count. Cathedral returned four, 0x35 and zero.
ACPIExec reported AE_AML_NO_RETURN_VALUE for these three cases. ACPI 6.6
defines NumElements as a TermArg that can be resolved at runtime.

A 64-element result requires at least 65 slots for its root and members.
Cathedral returned Capacity under its 64-object limit. ACPIExec returned 64
from SizeOf. With just one slot free, Cathedral could still construct an empty
package while checking a surplus nested package. Shortening the work budget
or damaging that nested package produced the corresponding parse error.

### Sizes inside nested Package initializers

A Buffer or VarPackage nested in a method’s Package can take its size from a
Local or Arg. Each register read uses the existing operand admission and
Integer conversion. Nested dynamic packages pad missing entries and validate
extra initializers in scratch storage. Saved parser positions share the
eight-level depth limit and the 128-turn value budget. [Method fixture](../../../../tools/checks/acpi/method/objects/packages/nested_sizes.omg)

ACPIExec 20250404 and Cathedral agree on retained prefix values, missing
members, zero padding, and sizes taken from the String "05". The two-width
fixture checks a zero-count nested package while its containing package uses
the last available object slot. Corrupting a discarded Buffer’s extent leaves
the cursor, parent operand and arena unchanged.

A nested Buffer size or VarPackage count can also name an object. The iASL
PKGCOUNT table reads an alias, the String "03", a Buffer containing 2, and
a CreateByteField on that Buffer. Cathedral and ACPIExec 20250404 returned
the same package members, including the third uninitialized element and the
two-byte Buffer `cd00`. A relative name in a Device gave a six-byte Buffer
and an absolute alias gave four bytes. Storing One through the original
name changed the next Buffer to one byte.

A size that reads an OperationRegion Field produces a detached read request,
including inside a method-local Name initializer. The public runner checks
the one-byte SystemMemory access at 0x40000. A missing name, truncated
NameSeg and oversized Buffer report MissingObject, Truncated and Capacity
respectively. [Named-size fixture](../../../../tools/checks/acpi/method/objects/packages/named_package_sizes.omg)

Computed sizes inside a method’s package run on the ordinary method operand
stack with the caller’s remaining work budget. A size method in PKGTERMS
changes a namespace Integer from two to four. Three successive Buffers in
the same Package retained lengths two, four and four. SNAP encodes those
lengths as 244. ACPIExec 20250404 returned 244 as well. Both implementations
also returned three for a nested SizeOf whose operand constructs another
Package, and four-byte Buffers for a method-local Name and a size method
returning the String "04".

During materialization the parser remembers up to 128 evaluated sizes in a
frame. A later size method cannot repeat an earlier call or change the
length of an earlier Buffer. A new loop iteration evaluates its sizes again.
The checked cases cover an outer runtime VarPackage, an omitted member, a
surplus initializer, the enclosing byte limit, DivideByZero and the original
SystemMemory read request from inside Add. The public runner also exercises
an isolated no-argument size method with a counter. A direct method call as
a VarPackage count still produces AE_AML_NO_RETURN_VALUE in ACPIExec on the
MIXD and OUTR fixtures. [Computed-size fixture](../../../../tools/checks/acpi/method/objects/packages/computed_package_sizes.omg)

### Named fields in method-created Packages

Package construction reads a named BufferField at the active Integer width.
The member owns the resulting Integer or Buffer. In a 351-byte TermList,
eight methods at each width agreed with ACPIExec 20250404. Clearing the
backing after package construction preserved 0x5634 for a Word and bytes
41 03 for a 12-bit field. Clearing the Word before construction produced
zero. Nested packages captured aliases, and replacing the member left the
original Word unchanged. A QWord member had type Buffer under a 32-bit DSDT
and Integer under a 64-bit DSDT. [Method fixture](../../../../tools/checks/acpi/method/objects/packages/package_field_values.omg)

## Variable-width buffer fields

Cathedral and ACPIExec 20250404 ran the same ten methods with 32-bit and
64-bit DSDT Integer widths. CreateField reads return a Buffer for fields of
1, 12 and 72 bits. A fixed QWord field returns an eight-byte Buffer at the
32-bit Integer width and 0x11F0DEBC9A785634 at the 64-bit width.
[Method fixture](../../../../tools/checks/acpi/method/fields/buffers/general_buffer_fields.omg)

The 12-bit field starts at bit 4. It reads as 41 03, reports ObjectType 14
and adds to One as 0x342. Storing 0x5432 returns 32 04 on the next read.
The backing bytes begin 22 43 56, preserving neighboring bits. Two separate
arithmetic controls produce 0x11 for One plus the String "10" and 0x1222
for subtracting one Buffer from another. Zero width, an out-of-range end,
a dynamic width and a truncated width operand all leave the namespace empty.

### Fields declared inside a method

A method can create all five fixed-width fields and a variable-width
CreateField from evaluated operands. Repeated calls can use the same name.
A nested call preserves the caller’s field, and leaving either call removes
its own names, including absolute names. Reads through the original Buffer
still see writes made before an error or work-limit exit. A loop reading the
same NameString before and after creation observes the outer 0x11 then
the nearer 0x22, totaling 0x33 in both engines. A saved reference
to a retired descriptor cannot access the backing. [Method fixture](../../../../tools/checks/acpi/method/fields/method_fields.omg)
and [ACPI 6.6 Method lifetime](https://uefi.org/specs/ACPI/6.6/19_ASL_Reference.html#method-declare-control-method)

At both DSDT widths, ACPIExec 20250404 and Cathedral read the same Word,
DWord, QWord, bit and 12-bit values. A String source beginning with `A`
produces byte 65, and Integer and Buffer sources containing 66 produce 66.
A Package source fails. Cathedral checks the selected range at declaration,
including an unused bit field starting at Ones that ACPICA allowed in the
fixture. All declarations use the bounded in-memory Buffer store.

## Mutex and Event declarations inside methods

Mutex and Event create inert namespace entries for one invocation. The table
loader and method executor share the NameString and SyncFlags decoder.
Mutex admits sync levels zero through 15. Event consumes only its name.
An invalid flag or a truncated SyncFlags byte rejects the declaration.

In a 125-byte DSDT, META declares a level-15 mutex and an event, reads their
AML types 9 and 7, and returns 0x907. MAIN calls META twice and returns 0x120e
in Cathedral and ACPIExec 20250404. SEND declares an event and signals it.
Cathedral stops at UnresolvedService and retires the temporary name. ACPIExec
returns zero with its own event service. [Lifetime and flags checks](../../../../tools/checks/acpi/method/synchronization/method_sync_objects.omg)

## Name declarations inside methods

Name binds an Integer, String, Buffer or Package in the method’s namespace.
The name and its data have separate identities. Returning a String, Buffer
or Package preserves the data after the method exits. The next call can
declare the same name again. An explicit reference uses the method’s binding
while that invocation is live. [Method and rollback checks](../../../../tools/checks/acpi/method/namespace/method_names.omg)

The two-width suite compares nested lookup, arithmetic writes, conversion,
CopyObject, register-sized Buffers and packages containing named members.
ACPIExec and Cathedral return 0x13 after Add and Increment, 0x8A after a
nested call shadows a root name, and four after replacing an Integer with
the String "four" via CopyObject. Both reject a second Name at the same path
within one invocation. A duplicate, a source-unit mismatch, and a one-slot
shortfall leave the new binding unpublished.

## Aliases inside methods

Alias resolves its source in the executing method's namespace and installs
the target name for that invocation. A write through the alias reaches the
original object. Retirement removes the alias name on success and error.
The referenced object retains its own lifetime, including when a method
creates a Name and then aliases it.

A 144-byte DSDT assembled with iASL 20250404 calls a method twice to
increment a global from three to five. A second method increments its
own temporary Name through an alias and returns 0x13. A third creates
an alias and divides by zero. The global remains readable at five.
Cathedral and ACPIExec agree on all four results.

In a second table, Add takes two calls to a method that increments and
returns the aliased global. Cathedral snapshots each returned Integer and
adds four and five. ACPIExec reports ten. The pinned Rust interpreter
reports a name collision on the second invocation. [Native checks](../../../../tools/checks/acpi/method/namespace/method_aliases.omg)

## OperationRegion and Field inside methods

OperationRegion evaluates its base and length in the active method. Field
binds each name to that region’s object identity. A method can also declare
fields over a module-level region. The fixture calls the same method twice
with different arguments. Its base-producing method runs once per call, and
ObjectType reports 10 for the region and 5 for a field. ACPIExec 20250404 and
Cathedral both return zero from MAIN. [Method fixture](../../../../tools/checks/acpi/method/fields/regions/method_regions.omg)

Revisiting a Field statement in a loop reuses that invocation’s two
descriptors. A two-field declaration reaching the 64-object limit commits
neither field. Absolute names retire on method exit. The descriptor check
retains a 64-bit base of 0x100000030 and length 0x21. An attempted read or
write returns UnresolvedRegion. ACPIExec’s simulated handler returned zero
for the read and 0xA5 after the write.

## Relational operands

The method fixture exercises LEqual, LLess, LGreater and their negated
forms with Integer, String and Buffer operands. The first operand selects
the comparison type. At both Integer widths, 16 equals the String "10".
The String "10" compares unequal to 16 because the Integer converts to
fixed-width hexadecimal text. A one-byte Buffer containing 01 compares
unequal to Integer 1 in that order. In the opposite order the comparison
succeeds. [Method fixture](../../../../tools/checks/acpi/method/operators/relational_operands.omg)

Buffer comparisons use byte order and then length when the shorter Buffer
is an equal prefix. A Package fails operand admission. Successful predicates
return Ones at the active DSDT width. The runtime uses detached conversions
and retains the original operands.

For implicit Buffer-to-String comparisons, Cathedral follows ACPI 6.6's
“two-character hexadecimal numbers, each separated by a space.” Bytes
41 00 compare equal to the String "41 00". ACPICA 20250404 instead compares
them equal to "0x41 0x00". The fixture checks both spellings.
[ACPI 6.6 implicit source operand conversion](https://uefi.org/specs/ACPI/6.6/19_ASL_Reference.html#implicit-source-operand-conversion)

## Package Match

The public interpreter decodes the two raw MatchOpcode bytes, validates the
package chain, and searches from the supplied start index. Each MatchObject
chooses the comparison type independently. All six operators are covered.
An absent match returns Ones at the DSDT Integer width. Starting outside
the package reports a bounds error. [Match methods](../../../../tools/checks/acpi/method/operators/match_methods.omg)

Fourteen of fifteen methods agreed with ACPIExec 20250404 at both widths.
The year-range examples returned 2 from index 0 and 3 from index 3. The
String "10" matched Integer 16, a one-byte Buffer matched Integer 32, and
a String range selected index 1. Inline packages and a named Integer member
also matched. The decoder rejects a reserved comparison byte before treating
it as an AML expression.

For two MTR predicates, ACPIExec accepted the nested Package at index 0.
Cathedral skipped it and selected the String at index 1. ACPI 6.6 specifies
that an element must evaluate to an Integer, String or Buffer. Both systems
skipped an omitted element. [ACPI 6.6 Match](https://uefi.org/specs/ACPI/6.6/19_ASL_Reference.html#match-find-object-match)

Program preparation now reads BufferField members of declared packages,
including nested packages, before the first method can modify their backing
bytes. The native fixture and ACPIExec agree on a captured Word, a 12-bit
Buffer and a QWord after the first method clears all three backing fields.
The QWord member is an eight-byte Buffer at 32 bits and an Integer at 64 bits.
Replacing it with 42 leaves the original field untouched at both widths.
[Declared package field methods](../../../../tools/checks/acpi/method/fields/buffers/static_field_members.omg)

The Program API also permits successive calls at different Integer widths.
The native fixture edits the captured Buffer, reads its updated value at
64 bits, and replaces the member. A previously returned Buffer still holds
the edited bytes. Preparation that exhausts the object arena while capturing
members returns Capacity and exposes an empty, unloaded Program.

### Method-local IndexField and BankField

The 432-byte iASL fixture declares indexed and banked fields inside methods.
META returns 0x505 for two FieldUnit types, and MAIN repeats the declarations
in independent calls and returns zero. DYNA calls a method to compute the
bank selector once. LOOP runs the same declaration twice and the counter
reaches two. ACPIExec 20250404 returned the same four integers. A divide by
zero in the selector aborts both engines before the field name is installed.

The native checks run at both DSDT Integer widths. During a repeated
declaration the field retains its object ID and its selector changes to the
latest value. Invocation exit removes the binding. A truncated flags byte or
a second field that exceeds the object limit leaves the declaration
uninstalled. Actual indexed reads and banked writes stop at UnresolvedRegion
in Cathedral. [Method fixture](../../../../tools/checks/acpi/method/fields/buffers/indirect_method_fields.omg)

## Device results from named package members

DerefOf on a package Index resolves a NameString member using its declaration
scope. A returned Device keeps its stable object ID. The result quota charges
one object and zero logical bytes. The 122-byte test DSDT compares the returned
ID with the declared device, checks the zero-object limit and exercises a
separate field read that requires a region service. Changing the forward name
to a missing name gives MissingObject.

The original 195-byte TermList in the pinned Rust forward-reference test
selects the later LATE device from another scope. GET0 returns Device, TYP0
returns 6 and SIZ0 rejects the unsized operand.
[Native checks](../../../../tools/checks/acpi/method/namespace/device_result.omg) · [Upstream runner](method-upstream.md#named-methods-in-pinned-fixtures)

### Non-data namespace references in method Packages

PKGNODES returns a Device, Event, Method, Mutex, OperationRegion,
PowerResource, Processor and ThermalZone in one Package. Cathedral and
ACPIExec 20250404 returned the same eight names and ObjectType codes 6
through 13. The method member left its counter at zero. An alias created
inside a method resolved to the surviving global Device. Replacing a
package element through Index returned 99.

The Program checks that each referenced node still has a non-alias binding.
Two references to one Event require four object slots in the returned graph:
the Package, two reference cells and one Event identity. Returning a
method-private Mutex after its binding retires reports UnsupportedValue.
An ordinary FieldUnit member still requires its value. In the fixture that
produced a single byte read at SystemMemory 0x40000. The original graph
admission rules apply when another edge exposes the raw Event.
[Namespace reference and quota checks](../../../../tools/checks/acpi/method/objects/packages/package_nodes.omg)

### Namespace scopes inside methods

A method can open an existing Scope or create a Device, Processor, PowerResource
or ThermalZone. The loader and interpreter share the package, NameString and
fixed header decoder. On leaving the block the interpreter restores the outer
scope. Returning from the method retires the new names, including children of
a reopened global Device.

The 256-byte DSDT declares a Device with a ThermalZone child, a parent-relative
Name, a Processor and a PowerResource. META returns 0x66. MAIN calls META twice
and returns 0xCC. A second 115-byte DSDT opens a global Device, adds a temporary
name and reads a value already in the Device. Calling its method twice produces
0x82. The pinned Rust interpreter and ACPIExec produce those results. The
native fixture checks both integer widths and compares namespace counts after
return and after division by zero. [Scoped method fixtures](../../../../tools/checks/acpi/method/namespace/method_scopes.omg)

### Methods declared inside a method

An executed Method declaration retains its canonical lexical path, flags and
body span for that invocation. Calls use the ordinary argument, source-unit,
depth and synchronization checks. Returning and failing retire the temporary
name. Each new declaration consumes a bounded namespace object ID.

In the 158-byte DSDT, MAKE declares STEP, calls it with 0x22 and returns
0x28 after STEP adds its own local named value. MAIN calls MAKE twice and
returns 0x50. The pinned Rust interpreter and ACPIExec agree with both
results and with the surviving global value 0x41. Calling the method-private
Serialized child returns one in Cathedral and ACPIExec. A third check enters a temporary Device
and defines a method under its parent using `^STEP`. MAIN returns 0x28 in
Cathedral, ACPICA and the pinned Rust interpreter.
[Invocation and cleanup checks](../../../../tools/checks/acpi/method/namespace/nested_methods.omg)
