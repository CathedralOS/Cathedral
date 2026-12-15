# Direct canonical AML comparisons

## Pinned Object comparison

`compare_pinned` implements the direct Rust `Object::aml_cmp` rule. Both
IDs must select the same raw type before any payload conversion. Integers
retain their full unsigned 64 bits, Strings compare lexically and Buffers
compare by length with byte ordering for ties. Unsupported pairs return
UnsupportedValue. Reference targets and fields are never read.

The [native operator checks](../../../../../../tools/checks/acpi/operator/pinned/pinned_comparison.omg)
compare the one-byte Buffer `5a` with `41 42`. The pinned method orders
the shorter Buffer first. The primary AML rule gives precedence to the
first differing byte, so it orders `41 42` first. Other controls cover
equal lengths, reverse ordering, identical inputs, mixed kinds, width
normalization, malformed payloads and invalid object IDs.

## Primary AML comparison

The original verification passed 278 checked behavior/control pairs and
three constant-expression pairs.

`object_comparison::compare(input, length, unit, store, left, right, size)` compares
direct canonical Integer, String or Buffer object IDs. `ObjectComparison` has
Failure(reason), Less, Equal and Greater cases; its default is Failure(InvalidState).
The comparison returns ordering only. It does not implement logical truth
operators, construct an AML Boolean object, retire an opcode or store a result.

[ACPI 6.6 §19.3.5.4](https://uefi.org/specs/ACPI/6.6/19_ASL_Reference.html#implicit-source-operand-conversion)
makes the first operand's type determine the required second operand type for
ordering/equality operators. The helper selects that type, validates/copies the
complete left value, then converts the complete right value using the existing
[primary implicit conversion adapter](implicit-conversions.PORT.md). Integer
comparison is unsigned after 32/64-bit normalization. String and Buffer comparison
reuse the existing lexical byte helper; Buffer length breaks an equal-prefix tie,
not an earlier differing byte. String admission remains the bounded nonzero-ASCII
profile; complete extents are validated before any comparison can short-circuit.

The first admitted left case determines conversion even when lengths differ or a
prefix alone could decide the order. Consequently an empty Buffer/String on the
right cannot convert to Integer. Conversion to String can fail for a Buffer above
85 bytes, and conversion to Buffer can fail for a nonempty 256-byte String whose
terminator does not fit. These are existing component capacities, not new ACPI
limits. Same-type empty byte values compare normally.

The allocated object count and left ID are staged as unsigned scalars and checked
before lookup. Unsupported left cases fail before reading the right ID. A malformed
left payload fails before right admission; only a fully validated left value
allows right lookup and conversion. Source bounds/units and Owned owner/extent
validation delegate to the canonical adapter. Unused source metadata is ignored
when neither admitted operand depends on source bytes. All input/store arguments
are immutable; no object slots or backing blocks are allocated or changed.

Outer Reference and NameReference objects, BufferField and region Fields, Package,
Uninitialized and service values are outside this direct data adapter. They are
not silently resolved, read or converted. Callers must implement their evaluation
and reference policies before selecting direct data IDs. The 64-object, 1024-source
and 256-result limits match the existing store profile.

This composition is part of the licensed rust-osdev/acpi port, pinned at
257aa561aa190f1cfe2de5d1a4f0af9d09ff1db5:
[`Object::aml_cmp` and `Interpreter::do_logical_op`](https://github.com/rust-osdev/acpi/tree/257aa561aa190f1cfe2de5d1a4f0af9d09ff1db5/src/aml).
MIT OR Apache-2.0, copyright 2018 Isaac Woods. Exact notices remain in
`licenses/rust-osdev/acpi` and `THIRD_PARTY_NOTICES.md`. The pin compares Buffer
length before bytes and admits a different set of mismatched operand conversions.
This helper composes primary policies; pinned logical evaluation is not used as
its oracle. The existing byte/conversion components retain their actual public
Rust observations.

The 278 original cases cover every direct source-type pairing in both integer
widths, Source/Owned backing, asymmetric conversion, full unsigned values, unequal
Buffer lengths, conversion capacity boundaries, all six opaque reference kinds,
malformed IDs/counts/owners/encoding and explicit left-first error precedence.
Changed expected ordering or failure cases must reject. Three representative
constant-expression pairs are separate from actual checked body interpretation.
Expectations use independent Python numeric/byte operations, including width masks,
hexadecimal parsing/formatting and lexicographic sequence comparison.

These historical counts refer to the retired checked-runner tools. The
current direct comparison checks run in the native operator suite. Field
evaluation, truth conversion and Boolean result construction are separate
from the direct ordering API.
