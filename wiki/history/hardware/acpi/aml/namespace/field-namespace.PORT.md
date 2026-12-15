# Normal Field namespace installation

The following evidence records the normal-Field checkpoint `24aed04`. The later
[BankField/IndexField extension](field-indirect.PORT.md) generalizes its canonical
identity to FieldBinding and carries new source-bound verification. Earlier
receipts remain historical; the original committed inputs are preserved.

Status: **tested in the recorded isolated worktree**: 38 checked loader pairs,
one constant-evaluator pair, 20 metadata/consumer compatibility pairs and three
selected upstream protocol owner-migration pairs pass.
This is a bounded ACPI-004 milestone. `loader::load` and
`loader::load_with_definitions` now admit normal AML Field declarations and
install canonical `Value::FieldUnit` objects. IndexField, BankField, executable
CreateField, dynamic declaration operands and general field execution remain
ordinary implementation work. ACPI-004/005/006 stay open.

## Source and ownership

The modified translation derives from rust-osdev/acpi
`257aa561aa190f1cfe2de5d1a4f0af9d09ff1db5`, copyright 2018 Isaac Woods,
MIT OR Apache-2.0. The retained [notices](../../../../../../THIRD_PARTY_NOTICES.md) and
[license texts](../../../../../../licenses/rust-osdev/acpi) apply.
`src/aml/mod.rs:1412` resolves normal Field regions; `parse_field_list:1831`
constructs and inserts the named FieldUnits. `src/aml/object.rs:394` defines
FieldUnit metadata. The [supplemental inventory](field-namespace-inventory.json)
retains the full pinned file/symbol hashes and leaves the general upstream
interpreter operations pending.

The existing metadata parser has one owner inside `cathedral-acpi-aml`:
`field_model.omg`, `field_flags.omg`, `field_elements.omg` and
`field_declarations.omg`. Its parser/flag bodies move without behavioral changes.
The child `cathedral-acpi-field-syntax` retains ordinary forwarding machines for
its parsing and flag entry points. Consumers now import shared data directly
from `aml::field_model`. No duplicate namespace, object arena, field type or
upward package dependency is introduced.

| Pinned responsibility | Canonical implementation | Scope |
| --- | --- | --- |
| Normal Field opcode loading | `loader.omg`, `field_namespace.omg` | Complete static declaration parsing followed by region lookup and staged namespace installation |
| `parse_field_list` syntax | `field_elements.omg`, `field_flags.omg`, `field_declarations.omg` | Existing bounded metadata behavior, including Access/ExtendedAccess and retained connections |
| `FieldUnit` / normal region binding | `model.omg::Value::FieldUnit`, `field_model.omg` | Stable region object ID plus complete declaration and named-field descriptor |
| Field object type | `object_queries.omg::object_type` | Standard FieldUnit type number 5, no payload evaluation |
| Field evaluation/access | Execution value/target admission | Explicit `UnresolvedRegion`, no handler or successful access stub |

## Admission and transaction

A normal Field declaration is completely parsed before namespace mutation.
The region NameString is resolved once with the existing scope/ancestor rules.
It must identify an allocated direct OperationRegion; aliases already identify
that same canonical object. Missing names fail through the existing namespace
outcomes. Non-region payloads fail `UnsupportedSyntax`; arbitrary reference
wrappers do not silently become region objects.

Every installed object retains the stable region ID, original lexical region
name, declaration scope, initial flags, complete declaration/FieldList spans,
absolute field name, bit offset/length, effective access/update/lock metadata,
connection metadata and named-field source span. A later region-name rebind does
not redirect existing FieldUnits. Connection names retain their declaration
scope; connection Buffer metadata retains either its known literal extent or
its existing explicit deferred encoding. No connection resource is evaluated.

The installer stages a canonical Namespace and publishes it only after every
field allocation and binding succeeds. A later failure elsewhere in the load
also restores the original namespace and method-definition observations through
the existing observed-loader transaction. External records are reset using the
existing load failure rules. No byte arena or live state is modified.

The existing pinned namespace replacement policy is preserved: redeclaration
allocates a fresh object ID, replaces the name binding, and leaves aliases to
older IDs intact. Repeated names within a FieldList likewise allocate successive
IDs. This remains an explicit pin-compatible deviation from the primary
load-time name-collision rule already recorded in [the AML port](../PORT.md).

## Limits and authority

Existing bounds remain 1024 initialized source bytes, 16 path segments,
32 namespace entries including root, 64 stable object slots, eight scope
frames and 32 named descriptors per FieldList. The loader's existing
`value_budget` bounds FieldList element turns, independently for each
Field declaration; `term_budget` bounds outer loader turns. Oversized or
exhausted cases fail through `Capacity`, `Depth` or `WorkLimit` and roll back.
IDs are not reclaimed.

Declaration bit extents are inert metadata. They are not admission of a physical
transfer, a complete region-specific connection protocol, or a safe access plan.
The detached [field geometry](../../field_access/PORT.md) component still owns
runtime footprint checks. Zero-width and large metadata extents remain
representable, matching the existing syntax parser. A deferred connection
Buffer is retained, not validated as an evaluated Buffer value.

Reads, named writes and CopyObject destinations containing FieldUnit objects
reach the existing explicit unresolved region boundary. No provider, global
lock, physical mapping, I/O capability, firmware invocation or production boot
import is added.

Primary references: [ACPI 6.6 §19.6.48, Field](https://uefi.org/specs/ACPI/6.6/19_ASL_Reference.html#field-declare-field-objects),
[§19.6.100, OperationRegion](https://uefi.org/specs/ACPI/6.6/19_ASL_Reference.html#operationregion-declare-operation-region),
and [ACPI 6.5 Errata A §20.2.5.2 AML encoding](https://uefi.org/specs/ACPI/6.5_A/20_AML_Specification.html#named-objects-encoding).
These govern grammar and inert object relationships, not resource grants.

## Verification

The new original fixtures compare all 32 namespace entries, all path slots,
all 64 object payloads/sibling links, both counts and all 64 method-definition
observations. Behavior controls change an expected final object-slot link.
Cases cover complete metadata, access/connection changes, scopes and aliases,
rebinding, malformed input, exact namespace/object limits, parser fuel, and
whole-load rollback. No firmware dump or external test body is copied.

The loader suite completed in 579.166 seconds with all authored package and
dependency bodies checked. Each scenario and its behavioral control passed;
source and runner hashes remained unchanged. The constant-evaluator pair
separately admitted the positive fixture and rejected its false contract control.
The compatibility suite covers all 18 existing syntax pairs through forwarding
entry points, shared geometry/read/write types, and FieldUnit query/access
boundaries. The selected protocol trio covers BankField read, IndexField write
and IndexField selector overflow after the nominal owner move.

Verification commands and exact stage receipts are owned by
[the fixture directory](https://github.com/CathedralOS/Cathedral/blob/f44fa2571184605842b40e997c5cc015eda2bc39/tools/ports/acpi/aml/field-namespace/README.md).
Old field-syntax receipts remain historical records of their original hashes;
relocating the nominal metadata owner does not relabel those receipts as current
execution evidence. No native Omega or hardware execution is claimed.

## Canonical integration

The merge preserves isolated checkpoint `24aed04` and its 38 loader, 20 consumer,
three protocol and one constant pairs as source-bound evidence. The combined
canonical source passed a fresh replay of all 20 unchanged parser/consumer and
FieldUnit boundary pairs; exact receipt verification passed. Named Store routing
was retained while FieldUnit gained the explicit UnresolvedRegion arm. The
[fixture record](https://github.com/CathedralOS/Cathedral/blob/f44fa2571184605842b40e997c5cc015eda2bc39/tools/ports/acpi/aml/field-namespace/README.md) lists
the receipt and exact input reconciliation. This does not relabel isolated
loader/constant results as fresh canonical execution.

## Method-local normal fields

The executor uses the shared declaration parser, backing lookup and
transactional field installer for normal Field statements. The active
method can own a temporary region and its fields. A repeat visit to the same
Field source span in one invocation reuses the existing descriptor. Field names
that collide with another declaration fail without replacing the earlier
binding. The static loader retains its existing rebinding behavior. Field
reads and writes still require a region service. [Execution fixture](../../../../../../tools/checks/acpi/method/fields/regions/method_regions.omg)

## FieldList controls and field kinds

Two original DSDTs exercise the canonical loader and method executor. In the
155-byte table the reserved elements place the three normal fields at bit
offsets 16, 24 and 33. Their widths are 3, 9 and 16. The access flags change
from 0x51 to 0x52 to 0x55. The extended access descriptor retains attribute
0x0e and length 4. An index field and a bank field refer back to the same
register objects, and the bank value is 2. All five geometries, flags and
binding kinds agree with direct object inspection at the Rust pin. The pin
discards the regular and extended access attributes.

The 168-byte GPIO table uses a named connection followed by an inline
35-byte connection buffer. The two one-bit fields retain distinct connection
descriptors. Pinned Rust leaves ConnectField unfinished. ACPICA 20250404 and
Cathedral returned FieldUnit type code 5 for all four methods across the two
tables. These queries inspect metadata without reading device registers.
[Executable fixtures](../../../../../../tools/checks/acpi/method/fields/field_list_controls.omg)

## Connection buffers at the Field service boundary

A normal GeneralPurposeIO or GenericSerialBus Field request carries a detached
copy of its connection Buffer when the interpreter can read one. For a named
connection, lookup starts in the Field declaration's scope and follows the
current binding. For a literal-size inline Buffer, the retained spans must
belong to the owning AML image and fit the declaration. Both forms use the
ordinary Buffer rules for the logical length, zero fill and 256-byte limit.
An unresolved name, a non-Buffer and a deferred inline size have distinct
snapshot outcomes. The method still reports `UnresolvedRegion`.

The authored table uses a device-local alias, an inline GPIO descriptor,
a method-private Buffer, an updated named Buffer and an I²C template.
Across a DSDT/SSDT split, the read and Store diagnostics retain the exact
initializer bytes. Reading the named GPIO resource preserves its 0x79 0x00
EndTag. The inline GPIO Buffer contains just the large descriptor.
A nested method's private connection survives as copied data after both
invocations retire their names. These bytes describe the AML operand. A
consumer must validate the resource and its relationship to the region
before using it to plan a transfer.
[Native checks](../../../../../../tools/checks/acpi/method/fields/controllers/connected_fields.omg) · [ACPI 6.6 Connection](https://uefi.org/specs/ACPI/6.6/19_ASL_Reference.html#connection-declare-field-connection-attributes)

## Pins selected by a GPIO Field

A GPIO descriptor can name several pins. The FieldList walker records the
absolute bit interval from each Connection to the next Connection or the end
of the list. This includes reserved bits. Reusing a named descriptor starts
a fresh interval. The detached query requires ByteAcc, checks the group
against the descriptor pin count and the region length, then selects only
the requested field's pin indices in declaration order. The GPIO region's
base is ignored. The request retains its access direction and lock flag.
[ACPI 6.6 §5.5.2.4.6.1](https://uefi.org/specs/ACPI/6.6/05_ACPI_Software_Programming_Model.html#declaring-generalpurposeio-fields)
· [Field query](../../../../../../source/platform/libraries/acpi/pipeline/regions/gpio_field.omg)

An original 320-byte DSDT declares the region under the controller and the
fields under a second device. The first group reserves the middle of three
pins. The two fields select 11 and 72. An inline five-pin group splits into
600, 12 and 41, 9, 384. The third connection reuses the first descriptor and
selects all three pins. A Store of 5 selects the same three pins as its read.
The native suite checks the ranges at both integer widths. The public runner
also checks the selected pin numbers with the controller and fields split
across a DSDT and SSDT, plus mismatched bit counts, invalid access width and
region-length failures. [Native cases](../../../../../../tools/checks/acpi/method/fields/controllers/gpio_pins.omg)

ACPICA 20250404 accepted the table and returned the original connection
Buffer. Its simulated region handler reported a starting address of 0 for
the first named field and 1 for the second in each group, including after
the reserved bit or a two-bit field. Cathedral uses the Field's bit offset
within its group, giving 2 for those second fields. Both restart at 0 for
the reused descriptor. The Rust pin leaves ConnectField unimplemented.
Executing any of the six accesses in Cathedral returns UnresolvedRegion.
