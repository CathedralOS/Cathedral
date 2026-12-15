# Canonical Value conversion preflight

## Direct object reads

[object_access.omg](../../../../../../source/platform/libraries/acpi/aml/objects/object_access.omg) adapts the three direct accessors in
[object.rs](https://github.com/rust-osdev/acpi/blob/257aa561aa190f1cfe2de5d1a4f0af9d09ff1db5/src/aml/object.rs#L187).
`as_integer` preserves all 64 bits. `as_string` and `as_buffer` return a
detached copy of the logical bytes, with up to 256 bytes and zeroed padding.
They check the raw slot type before storage can follow a reference. WrongType
reports both kinds, even when the underlying bytes would fail validation.
An invalid slot or storage error carries no value.

`to_buffer` reuses these reads. PinnedObjectBytes keeps a String's logical
length. ExplicitTerminated appends a zero to a nonempty String when it fits.
Unsupported values yield UnsupportedValue. The pinned direct conversion
does not perform AML target dispatch.

The [native operator checks](../../../../../../tools/checks/acpi/operator/fields/direct_reads.omg)
cover both Integer widths, reference and field mismatches, checked source
spans, owned tails, Buffer padding, malformed input and both String rules.
Run from the repository root with Omega on PATH and its library root set.

```sh
ulimit -s unlimited
omega build --target linux_x86_64 --build-dir build/native-operator tools/checks/acpi/operator/build.omg
build/native-operator/omega-program
```

## Pinned Integer conversion

`integer_with_rule` selects the pinned Object behavior explicitly with
`IntegerRule::PinnedObject`. The default `to_integer` entry still selects
`Strict` for existing AML callers.

| Input | PinnedObject | Strict |
| --- | --- | --- |
| Integer | Original 64 bits | Normalize to the selected width |
| String | Leading whitespace and a decimal or 0x prefix, zero for no digits, checked u64 range | Entire decimal or hexadecimal string within the selected width |
| Buffer | First 4 or 8 bytes, zero for empty | Same width, reject empty |
| BufferField | Check all bits and convert the low 4 or 8 bytes of a wide result | Require a numeric result |

Both rules require validated ASCII String storage and reject a direct Reference.
The pinned field path uses [bounded field reads](../../../../../../source/platform/libraries/acpi/aml/storage/buffer_field_values.omg)
with Cathedral's nonzero extent and backing bounds. It uses integer widths in
bits for the intermediate shape. A wide result goes through the same
little-endian conversion as a Buffer. The [native controls](../../../../../../tools/checks/acpi/operator/pinned/pinned_integers.omg)
pair both policies, including a 65-bit unaligned field with a named backing,
a field extending one bit past the end, a raw 33-bit Integer, a hexadecimal
prefix, u64 overflow, invalid trailing data and empty inputs.

## Original conversion preflight

The original pure bounded adapter verification
passed 207 behavior/control pairs, 3 constant-expression pairs, 100 actual public
Object observations and 66 separate public Interpreter opcode observations.
There is no execution import, opcode or Store integration.
The source is object_conversions.omg; no shared parser, model or helper changes.
Inputs are one immutable source snapshot, its length/unit, a shared ObjectStore,
a direct source object ID, and selected IntegerSize. to_buffer additionally takes
BufferRule::ExplicitTerminated or BufferRule::PinnedObjectBytes. There is no bool
policy argument at this boundary, no output target, object allocation or mutation.

ConversionResult has semantic Failure(reason), Integer(number), or
Bytes(length,bytes[256]) cases; its default is Failure(InvalidState). This result is
not a replacement Value or arena. All Bytes are initialized and tails are zero.
Owned byte-block tails can contain initialized unrelated data; conversion copies
only the logical extent. Failure exposes no integer or byte result. Shared borrows
prevent caller state mutation, and output bytes carry no object/storage identity.

Admission stages the unsigned object_count before testing count <= 64 and
object < count and object < 64. It matches the direct slot Value and never follows a
Reference or NameReference at this boundary. Uninitialized, Package, Method,
service-bearing and other nonconvertible types return UnsupportedValue without
querying services. Source length/unit are relevant only when reading source bytes;
integers and Owned bytes do not consult irrelevant source metadata. A field
consults its backing value: Source-backed fields validate the snapshot while
Owned-only backing ignores unused source metadata too. All Source/
Owned owner, initialized-block, extent and ASCII checks delegate to byte_storage.

## Supported policies

| Source | to_integer | to_buffer |
| --- | --- | --- |
| Integer | Normalize to selected 32/64 bits | Low 4/8 little-endian bytes |
| Buffer | First 4/8 bytes, zero extend; reject empty | Detached logical byte copy |
| String | StrictDecimalHex parser; reject empty/encoding/overflow | ExplicitTerminated adds one NUL except empty; PinnedObjectBytes excludes it |
| BufferField | Existing validated numeric reader, 1..selected-width bits | UnsupportedValue |
| Other Value | UnsupportedValue | UnsupportedValue |

StrictDecimalHex is the existing named deterministic Cathedral profile: complete
ASCII decimal or 0x/0X digits, no whitespace/sign/suffix, reject above width maximum.
It is not claimed that ACPI mandates every chosen malformed-lexical outcome.
Implicit String→Integer is deliberately absent: Table 19.7 uses hexadecimal
prefix parsing without 0x and an 8/16 digit limit. The pinned numeric parser instead
trims whitespace, accepts decimal / 0x numeric prefixes, returns 0 for empty inputs,
and retains raw 64-bit Integer/String values under FourBytes. These differences
are recorded, not hidden behind a generic implicit policy.

The strict BufferField path uses read_field_integer. Direct metadata must fit the validated byte
backing and have nonzero length, and length must not exceed selected integer bits.
Backing references follow the existing reader's bounded transparent-reference
rules. Wider fields return UnsupportedValue even though the pin can read a Buffer
then convert its prefix. Field Unit service behavior is outside this adapter.

ConversionFailure preserves Capacity, Bounds, Encoding, UnsupportedValue,
ReferenceCycle, WorkLimit, Empty and Overflow distinctions; remaining malformed
storage/helper outcomes map to InvalidState. Complete byte validation precedes
numeric parsing, so invalid late String bytes reject even after a prefix delimiter.
Length 256 Strings fit PinnedObjectBytes but exceed ExplicitTerminated capacity;
empty Strings yield empty Buffers in both choices. Empty Buffer→Integer rejects.
Each operation permits at most 256 output bytes, 64 store IDs and a 1024-byte
source snapshot. These are this profile's resource limits, not ACPI maxima. No generic implicit casting,
ToInteger/ToBuffer target semantics, reference resolution or opcode retirement is
included.

## Provenance and primary rules

Modified components of rust-osdev/acpi pin 257aa561aa190f1cfe2de5d1a4f0af9d09ff1db5,
[src/aml/object.rs:214/252](https://github.com/rust-osdev/acpi/blob/257aa561aa190f1cfe2de5d1a4f0af9d09ff1db5/src/aml/object.rs)
and [src/aml/mod.rs:2024/2057](https://github.com/rust-osdev/acpi/blob/257aa561aa190f1cfe2de5d1a4f0af9d09ff1db5/src/aml/mod.rs).
Copyright 2018 Isaac Woods, MIT OR Apache-2.0. Exact licenses are retained under
Cathedral licenses/rust-osdev/acpi; THIRD_PARTY_NOTICES.md records translation.
The inventory hashes both pinned files and keeps aggregate operations pending.

ACPI 6.6 [Table 19.7](https://uefi.org/specs/ACPI/6.6/19_ASL_Reference.html#data-type-conversion-rules)
uses definition-block integer width and includes NUL for String→Buffer except
empty. [§19.6.138](https://uefi.org/specs/ACPI/6.6/19_ASL_Reference.html#tobuffer-convert-data-to-buffer)
agrees on that String rule. PinnedObjectBytes models Object::to_buffer, NOT
normative implicit conversion. [§19.6.141](https://uefi.org/specs/ACPI/6.6/19_ASL_Reference.html#tointeger-convert-data-to-integer)
describes explicit decimal/hex conversion and rejects empty buffers/strings.
Its first 8 bytes wording is reconciled here with Table 19.7's selected integer width.
Raw canonical u64 Integer payloads are deliberately normalized on output; actual
public Object::to_integer retains raw values, which is a recorded profile change.
Source Buffer virtual padding and max(declared,initializer) semantics reuse the
prior canonical storage contract, including its documented correction to the pin.

## Historical evidence

The retired tools lived under tools/ports/acpi/aml/object-conversions. The fixture set
exercises actual helper bodies and changed assertions. It checks all 256 bytes
of each successful byte output, including the zero tail, plus Source/Owned
validation, maximum unsigned metadata, both integer widths, strict String
parsing, direct Reference rejection and bounded fields.
Representative constant-expression controls are separate from checked execution.
reference.py calls actual public Object methods in object_reference.rs and actual
public Interpreter::load_table/evaluate separately; no private body mirrors or
ObjectToken construction are used. Raw outputs preserve policy differences and
caught upstream panics. No native execution, ABI or firmware/hardware is claimed.

Historical scratch Object-probe limitation: all 12 Reference-labelled rows call
actual Object methods on RefOf(Integer 42), irrespective of the corresponding
Omega fixture ReferenceKind. The 207 Omega fixtures themselves use their exact
kind. These public rows attest RefOf rejection only, not all six upstream
ReferenceKind constructors. The final probe passed exact kinds to the Rust
probe. Those historical counts are separate from the native checks above.
