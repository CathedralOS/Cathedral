# Bounded static AML syntax and namespace layer

Current stage: **tested** for the static subset below. All 27 semantic cases and
27 body mutations pass. The historical constant-evaluator baseline source-checked
as 18 files. After declaration capture, all 27 original assertion bodies and
mutations pass through the checked interpreter; load-method/load-rollback constant proofs retain their original hashes as
historical evidence after the additive reference-model change. The verification record separates these stages.
[Recorded verification](https://github.com/CathedralOS/Cathedral/blob/f44fa2571184605842b40e997c5cc015eda2bc39/tools/ports/acpi/aml/verification.json)
binds compiler, package and fixture hashes to those results.

This is a staged ACPI-004 implementation, **not a complete AML interpreter or a completed ACPI-004 checkbox**. It is an independent `cathedral-acpi-aml` package with no production boot import. The public entry `loader::load` consumes an already checked definition block's AML TermList. It does not find, map, checksum, dispatch, or execute firmware tables.

The source is translated and adapted from [rust-osdev/acpi](https://github.com/rust-osdev/acpi/tree/257aa561aa190f1cfe2de5d1a4f0af9d09ff1db5/src/aml), exact revision `257aa561aa190f1cfe2de5d1a4f0af9d09ff1db5` (crate 6.1.1). Upstream copyright is 2018 Isaac Woods, licensed MIT OR Apache-2.0; exact texts remain in `licenses/rust-osdev/acpi/LICENCE-MIT` and `LICENCE-APACHE`. Omega representations, resource profiles, transactional errors and original fixtures are Cathedral adaptations, not unmodified upstream code. `inventory.json` binds all six pinned AML source files and every scanner anchor; `tools/ports/acpi/aml/coverage.json` additionally maps all 113 opcode/range facts to the supported static subset or pending behavior; incomplete operations remain **pending**, not omitted or blocked.

Buffer spans exposed by the static loader can be passed to the separate
resource-template decoder. Its source map covers the full pinned Rust module
and its five tests. [Resource decoder](../resources/PORT.md)

## Implemented boundary

- Bounds-checked little-endian reads; extended and negated opcode tokenization; all pinned raw opcode/range facts; validated package envelopes and every encoded NameString form.
- Integer constants (including AML Revision), ASCII string spans, buffer descriptions, fixed packages and literal-count variable packages. Packages have an explicit parser stack, uninitialized padding, and linked object IDs. Package NameStrings retain their declaration scope and resolve lazily; forward references are not mistaken for method invocation.
- Static Name/Alias, Scope, Device, Processor, PowerResource, ThermalZone, Method, External, Mutex/Event and literal-address OperationRegion declarations. Methods retain flags and uninterpreted body spans. External declarations retain metadata without manufacturing a defined namespace object. Mutex, Event and OperationRegion are inert descriptions, with no runtime lock/event/region handler.
- Absolute and parent-prefixed resolution; nearest-ancestor lookup only for a single unqualified segment; separate level and object slots; stable alias identity across rebinding; bounded lazy reference chasing with exact repeated-object cycle detection.

The [normal Field namespace installer](namespace/field-namespace.PORT.md) adds complete bounded declaration metadata and stable region-object bindings through the existing transactional loader. Its verification stage is recorded separately; the original parser receipts above predate the FieldUnit addition. Dynamic TermArgs, executable NameString invocation, Index/Bank Field installation and CreateField, If/While/control flow, methods/locals/arguments, conversions/operators, synchronization, region access, table loading/unloading, and resource/PCI routing evaluation remain pending in this static loader. Separate helper milestones below provide namespace removal and textual names. Unsupported executable terms return `UnsupportedSyntax`; method bodies are deliberately retained without interpreting their contents. The parent inventory must not infer completion from this package's static subset.

## Native NameString and namespace verification

The Linux x86-64 canary decodes a rooted dual name and a parent-relative name,
resolves their segments, and checks truncation and malformed-name offsets. It
exercises the 16-parent limit and rejects a seventeenth prefix. Namespace
checks insert an integer, create an alias, reject a collision and rebind the
original name. Both object identities and values are checked after rebinding.
An insertion under a missing level must leave both arena counts unchanged.

```sh
omega --target linux_x86_64 --build-dir build/acpi-native tools/checks/acpi/operator/build.omg
build/acpi-native/omega-program
```

## Native static loader verification

The [loader canary](../../../../../tools/checks/acpi/loader/main.omg) loads
`Name (VAL0, One)` from an initialized byte array and looks up its integer in
the resulting namespace. A truncated second declaration reports its byte
offset and returns the original namespace. A zero term budget returns
`WorkLimit`. A separate Method declaration checks the observed object ID,
definition path, flags, source unit and exact body span. A later truncated
declaration rolls back both the method and its observation.

```sh
omega --target linux_x86_64 --build-dir build/acpi-loader tools/checks/acpi/loader/build.omg
build/acpi-loader/omega-program
```

## Resource and ownership policy

The initial profile is **1024 initialized input bytes, 16 path segments or parent prefixes, 32 namespace path entries including root, 64 object slots, eight package frames, eight scope frames, and 32 External records**. These are Cathedral resource limits, not ACPI maxima. Independent caller budgets bound loader turns, per-value parser turns (at most 1024 each), and reference hops (at most 64). A driver may consume remaining turns as terminal no-ops; these counters are not compiler logical-work or instruction meters.

`Capacity`, `Depth`, `WorkLimit`, `Truncated`, `BadEncoding`, `UnsupportedSyntax` and namespace errors are semantic outcomes. `load` restores the input namespace on any failure. Lower-level `parse_value` exposes a partial candidate arena with its error; callers must not install it as a successful result. Replacement allocates a fresh object ID; existing aliases retain the old ID. IDs are not reclaimed in this profile, so repeated replacement can exhaust the arena.

Namespace inputs should come from `empty`, explicit seeding or previous
successful namespace operations. The indexed accessors return defaults
outside the allocated extent. Consumers still need a successful lookup
before interpreting a slot. `Span { unit, start, end }` retains byte offsets, never an address or live borrow. The caller must retain the matching immutable input and assign distinct unit IDs when combining definition blocks. A span, region space code or namespace ID grants no right to access hardware or invoke a handler. No layout policy or native ABI claim applies to these semantic cases.

`namespace::empty` creates only root. `predefined_scopes` also creates `_GPE`, `_SB_`, `_SI_`, `_PR_`, `_TZ_`. `firmware_namespace` additionally installs the predefined Integer `_REV` with value 2 and the predefined Mutex `_GL`. Global Lock ownership requires a synchronization provider. The [native profile](../pipeline/PORT.md#native-identity) installs `_OS` and `_OSI` before loading any firmware and reserves the initial object IDs against writes.

## Object ownership

[Object and WrappedObject in the pin](https://github.com/rust-osdev/acpi/blob/257aa561aa190f1cfe2de5d1a4f0af9d09ff1db5/src/aml/object.rs)
use reference-counted shared storage. The Rust token excludes concurrent
mutators. The caller still has to prevent overlapping references to the
same payload and keep the allocation alive during access.

In Omega a [Program](../../../../../source/platform/libraries/acpi/pipeline/program.omg) owns its namespace, source
and byte arena. The evaluator takes an exclusive borrow. Entries, aliases,
Package members and field descriptors refer to slots in that Program.
[Indexed reads](../../../../../source/platform/libraries/acpi/aml/namespace/namespace.omg) return values. A write updates a checked
slot under the exclusive borrow or publishes a staged namespace.
`object_set` ignores unallocated and reserved slots. Allocation fails if the
reserved prefix exceeds the object count. Slot numbers only have meaning
within their owning snapshot. Copying a Program copies its data.

The bounded [value model](../../../../../source/platform/libraries/acpi/aml/model.omg) represents the Rust data variants
with source spans, owned blocks, links and descriptors. Debug is a target.
RawDataBuffer has a [type code](../../../../../source/platform/libraries/acpi/aml/objects/object_types.omg) and
[description](../../../../../source/platform/libraries/acpi/aml/objects/object_descriptions.omg). The opt-in native identity uses
a normal Method in place of a host closure. Rust formatting, thread traits,
reference counts, mutation tokens and arbitrary host callbacks are omitted.
The [source inventory](../inventory.json) maps the five module exports
and distinguishes the three string matches from actual declarations.

The [OWNERS test](../../../../../tools/checks/acpi/method/objects/object_ownership.omg)
uses iASL 20250404 without optimizations. At both DSDT revisions ACPICA and
Omega read 0x22 through VIEW, write 0x5a through a BufferField, then read
0x5a through the original, alias and Package. A separate Omega snapshot
retains 0x22. Direct checks cover inactive backing, the last slot, reserved
writes, exhaustion and inconsistent counts.

## Interpreter handoff

The public namespace functions take ordinary `Namespace` values. `get` performs exact absolute lookup; `search` resolves a name against its declaration scope and applies ancestor search only to a single unqualified segment. A successful `Lookup.object` identifies an existing object. Consumers must check `object < object_count` before reading it with `object_at`. `references::resolve_reference` follows package name references using their retained declaration scopes.

Declaration `insert` creates a fresh object identity, so it must not implement interpreter Store. The [integer method executor](../interpreter/execution/PORT.md) updates the existing checked slot with `object_set`, preserving the `Object.has_next`/`next` package linkage and alias identity. Method bodies retain only flags and a `Span`; the execution caller must supply matching immutable bytes, validate the unit and span bounds, and establish its own frame, argument and work policies. The executor accepts a separate method-definition observation table for original declaration scope; `load_with_definitions` now captures it at declaration and rolls back namespace and observations together. The [single-source pipeline](../pipeline/PORT.md) owns the source bytes and executes against that snapshot. This package supplies no unit-to-input registry, method-local teardown, runtime object conversion, or execution service.

## Pin behavior, validation differences and specification

The grammar review uses the [primary ACPI 6.5 Errata A AML grammar](https://uefi.org/specs/ACPI/6.5_A/20_AML_Specification.html), sections 20.2.2–20.2.5. Names and ancestor lookup were checked against [ACPI 6.6 section 5.3](https://uefi.org/specs/ACPI/6.6/05_ACPI_Software_Programming_Model.html#acpi-namespace). These sources define wire grammar and namespace rules; the bounded profile is separate.

| Behavior | Pinned evidence | This adaptation |
|---|---|---|
| PkgLength reserved bits / invalid envelope | `mod.rs::pkglength` ignores bits 4–5 in extended form; consumers subtract lengths | Rejects reserved bits, lengths shorter than their encoding and enclosing-bound crossings |
| MultiName count zero | `mod.rs::namestring` accepts the empty loop | Rejects zero count; NullName has its own encoding |
| Buffer initializer exceeds declared length | `mod.rs` Buffer retirement takes a shortened destination but the whole initializer source for `copy_from_slice` | Stores declared length and complete initializer span; [owned-byte materialization](storage/byte-storage.PORT.md) uses max(declared size, initializer length), copies the complete initializer and zero pads, per ACPI 6.6 §19.6.10 |
| Extra Package elements | `mod.rs` Package retirement asserts end; VarPackage completion subtracts supplied count from declared count | Recoverable `BadEncoding` |
| Alias collision | `namespace.rs::create_alias` inserts before returning NameCollision | Checks collision before mutation |
| Rebinding names / opening levels | `namespace.rs::insert` replaces; `add_level` creates/reopens and preserves existing kind | Preserved as explicit pin-compatible namespace operations, even though ACPI 6.6 describes load-time name collisions as fatal |
| Scope declaration | `mod.rs` Scope resolves against current scope then calls `add_level` | A bare NameSeg reopens the nearest existing entry. Without an existing entry the loader retains the pin’s local level creation. Root and explicitly qualified Scope use their resolved paths |
| Missing root object | `get_level_for_path` asserts that path is not root | Recoverable missing object |
| Strings / Mutex / External metadata | Pin strings use UTF-8 conversion; sync byte and External fields are permissive | ASCII strings, reserved mutex sync bits and External type/argument metadata checked before installation |
| Lazy reference limits | Pin `MAX_NAME_PATH_INDIRECTIONS` is 8 and exhaustion yields NameResolutionLoop | Caller-selected budget through 64; repeated IDs produce ReferenceCycle, budget exhaustion WorkLimit |
| Full namespace constructor | Pin installs host mutex and Windows identity behavior | Root, five scopes, `_REV`, typed `_GL` and optional [native identity](../pipeline/PORT.md#native-identity). Acquiring the lock requires a separate provider |

## Verification and update audit

Run `python3 tools/ports/acpi/aml/audit.py`, then `python3 tools/ports/acpi/aml/check.py --omega /tmp/cathedral-omega-eaa7993/release/omega`. `fixtures.py` regenerates independently authored bytes and expectations. Each case has a unique mutation **inside its expected behavior**, and the negative must compute failure 1 and be rejected by `requires result == 0`.

Validation is semantic evaluation, not native execution, Omega/Rust ABI agreement or execution of an AML interpreter. The harness records the compiler hash. Source hashes, license hashes and metadata-only upstream test provenance are audited separately. No firmware dump, `uacpi_examples.rs`, external global-lock example, or firmware-derived package fixture was copied.

When changing the pin: review license and manifest changes, hash and review every AML source/test delta, reclassify all changed anchors, review opcode ranges and each validation difference above, regenerate original fixtures only after semantic review, and rerun both audits and body controls. An inventory snapshot alone cannot authorize a completion claim.

## Canonical object references

[Reference kernels](objects/object-references.PORT.md) add six semantic reference cases,
full and transparent unwrap, validated stable-ID allocation, sibling-preserving
payload copy and complete package-chain selection. The 160 checked pairs, five
const pairs and 116 public immutable Rust observations pass; all 146 existing
parser/executor/pipeline/field regression pairs also passed at that milestone.
Those receipts retain their original model hashes.

[Owned byte storage](storage/byte-storage.PORT.md) now provides canonical Source/Owned
String and Buffer cases, byte copies, indexed fields and affine Program ownership.
Its 138 storage/composition pairs, 306 existing regression pairs and eight const
pairs passed at the storage milestone. [Object queries](objects/object-queries.PORT.md)
add mixed name/reference resolution, numeric type reporting and validated size
queries, with fresh namespace-guard regression evidence. Generic opcode
integration remains pending.

[Canonical conversion preflight](operators/object-conversions.PORT.md) adapts direct stored
Integer/String/Buffer values and bounded numeric BufferFields into detached
semantic results. Its 207 checked pairs, three constant pairs and 166 actual
public Rust observations cover storage validation, width normalization and named
String policies. Reference resolution, opcode retirement and target mutation
remain pending. Wider reads are supplied separately below. The standalone primary
implicit numeric and String formatting helpers do not change this adapter's
explicit conversion policy.

[Primary implicit conversion dispatch](operators/implicit-conversions.PORT.md) selects all
nine Integer/String/Buffer conversions for direct canonical object IDs. Its 239
checked pairs and three constant pairs verify complete backing admission, exact
semantic result cases, width rules and zeroed output tails. These detached results
have no existing target extent; reference/Field resolution, named Buffer resizing,
object installation and opcode integration remain pending.

[Detached BufferField reads](storage/buffer-field-values.PORT.md) complete the bounded
read_buffer_field data algorithm, with 281 checked pairs, three constant pairs
and 136 actual public Object observations. The helper validates complete backing
and field bounds and returns an Integer or a zero-tailed Buffer through 2048 bits.
The primary width test uses 32/64 bits, correcting the pin's byte-width comparison.
Outer reference resolution, opcode integration and the existing conversion
adapter's wider-field policy remain separate work.

[Direct object comparisons](operators/object-comparison.PORT.md) select the right operand's
primary implicit conversion from the left operand's type, then compare normalized
Integers or complete String/Buffer bytes. All 278 checked pairs and three constant
pairs pass, including unsigned ordering and full storage validation. Reference
and field evaluation, logical truth operators and opcode retirement remain open.

[Direct basic-data Concatenate](operators/object-concat.PORT.md) composes all Integer/String/Buffer
pairings with primary right-hand conversion, little-endian integer encoding and
complete admission before combined capacity checks. All 314 checked pairs and
three constant pairs pass. The [executor](../../../../../source/platform/libraries/acpi/interpreter/execution/operators/concat_execution.omg)
selects the conversion, applies the target and contributes the result.

[Atomic BufferField byte writes](storage/buffer-field-writes.PORT.md) stage already-converted payloads,
validate the full field and backing, and publish only after String encoding checks.
All 189 whole-store behavior/control pairs, three representative constant pairs
and 89 actual public Object method observations pass. One bounded source anchor
closes; source conversion, target handling and Store execution remain pending.

[Direct Buffer/String Mid](operators/object-mid.PORT.md) validates complete canonical backing,
preserves the source type and slices without overflowing index + requested length.
All 315 checked pairs and three constant pairs pass, including malformed tails
before empty selection and full zero output tails. Parameter evaluation,
reference policy, target writes and opcode retirement remain pending; aggregate
source counts are unchanged.

[Direct Buffer ToString](operators/object-to-string.PORT.md) admits complete backing before selecting the
ASCII prefix ending at NUL or the requested maximum. All 195 checked pairs and
three constant pairs pass. The 44 public Rust observations retain 33 agreements
and 11 documented NUL/UTF-8 differences. Reference evaluation, target writes and
opcode execution remain pending; aggregate source counts are unchanged.

[Explicit numeric String composition](operators/object-numeric-strings.PORT.md) handles direct Integer, String
and Buffer sources for decimal/hexadecimal formatting. All 255 checked pairs,
three constant pairs and 102 actual public opcode observations pass; the public
record retains 100 String results and two pinned literal-construction panics.
Explicit formatting and width/capacity differences are documented. Operand
resolution, target writes and opcode retirement remain pending; counts are unchanged.

[Direct String-name lookup](namespace/string-lookup.PORT.md) joins canonical String admission, textual
ASL name parsing and scoped namespace search, returning an object ID and path.
All 97 checked pairs and three constant pairs pass, including scope validation,
error precedence and all initialized path segments. The [method tests](../PORT.md#package-names-and-string-lookup)
also check one-step String lookup during execution.

[Positive-extent Buffer preparation](storage/buffer-target-values.PORT.md) originally prepared Integer/nonempty String bytes for a caller-supplied
Buffer extent, preserving that extent through truncation and zero padding. All
204 checked pairs, three constant pairs and 54 public replacement observations
pass; the public record distinguishes seven agreements, 25 differences and 22
excluded-policy observations. The [current named Store rules](../../../../spec/boot/firmware_compatibility.md#store-into-an-ordinary-named-buffer)
also cover empty Strings, zero-length targets and Buffer sources.

[Direct logical results](operators/object-logic.PORT.md) compose primary Integer truth conversion and
left-directed relational comparison over canonical basic values. All 346 checked
pairs and three constant pairs pass, including exact 32/64-bit Boolean results,
full right admission and malformed-tail errors. Operand/reference evaluation and
context retirement remain pending; aggregate source counts are unchanged.

[Direct object descriptions](objects/object-descriptions.PORT.md) supply twelve nonbasic
Concatenate labels without evaluating their payloads. The original 115 checked
pairs and three constant pairs covered eleven labels. The method suite also
checks a FieldUnit descriptor in both operand positions.

[Direct arithmetic results](operators/object-maths.PORT.md) admit canonical Integer/String/Buffer
operands before width-normalized mathematics. All 506 checked pairs and three
constant pairs pass, including separate quotient/remainder results and semantic
conversion, divide-by-zero and BCD failures. Target writes, operand/reference
evaluation and opcode retirement remain pending; aggregate counts are unchanged.

[Package Index construction](storage/package-index.PORT.md) validates the advertised member chain and
allocates one fresh RefOf wrapper preserving the selected element's identity.
All 65 complete-store checked pairs, three bounded constant pairs and 19 public
Index observations pass. The [executor](../interpreter/execution/PORT.md#saved-index-references)
also evaluates the source and stages the target Store and opcode result together.

[Direct BufferField source writes](storage/buffer-field-store.PORT.md) compose Integer/Buffer/String
admission with atomic backing updates. All 226 complete-store checked pairs,
three representative constant pairs and 116 public Store observations pass.
The public record retains ten width differences and 24 String-source panics;
shared source/backing identity is checked safely in Omega. Target/reference
policy and opcode retirement remain pending; aggregate counts are unchanged.

[Expanded canonical byte Index validation](storage/byte-index.PORT.md) checks the existing byte_storage constructor without adding a second implementation.
All 117 complete-store checked pairs, three bounded constant pairs and 44 actual
public Index observations pass, covering two-slot allocation, failure preservation,
transparent references and fresh field/reference identities. The [method suite](../interpreter/execution/PORT.md#saved-index-references)
checks the selected byte after replacing the backing Buffer or String.

[Description-aware Concatenate](operators/object-concat-described.PORT.md) combines these labels with canonical basic-data conversion.
The original 472 checked pairs, three constant pairs and 52 pinned opcode observations
preceded Integer-plus-description support. The method executor now converts the
type-name String to an Integer when the first operand is an Integer.
Aggregate source counts are unchanged.

[Atomic named-value Store](storage/named-value-store.PORT.md) admits existing direct Integer/String/Buffer destinations, prepares canonical conversion,
and publishes only after success. All 305 whole-store checked pairs, three constant
pairs and 297 actual public Store observations pass. Destination identity and links
are retained; full-value byte storage is reset or replaced atomically. The bounded
Buffer exclusions remain partial; subsequent executor integration is described
below. These component receipts retain their original scope and source counts.

[Generic method execution](../interpreter/execution/generic.PORT.md) transports preloaded Integer/String/Buffer/Package/reference data through methods,
Return, Store and CopyObject using stable ObjectStore IDs and private bindings.
At checkpoint `c4a8b03`, canonical replay passed 55 generic, 79 unchanged integer and 22 unchanged pipeline
pairs, plus 103 boundary pairs and one constant-evaluator pair. Argument writes
preserve the primary binding rules; byte copies own their backing, while Package
children remain explicitly shallow. Dynamic literals, conversion opcodes, general
reference/field evaluation and services remain pending. ACPI-005 stays partial;
aggregate source counts are unchanged.

[Scalar named Store](storage/named-value-store-scalar.PORT.md) adds current-store destination admission and an inline Integer entry without
a temporary object allocation. All 504 checked pairs and six constant pairs pass,
including the unchanged 305 object-source cases and complete-store failure
preservation. Existing target types and positive Buffer extents are retained.
Generic named-target routing is implemented in the subsequent
[executor integration](../interpreter/execution/named-store.PORT.md);
the scalar receipts retain their original scope and source counts are unchanged.

[Named Store executor integration](../interpreter/execution/named-store.PORT.md) composes the canonical conversion kernels into Store and arithmetic named targets,
preserving destination types and atomic failure behavior. Named Store expressions
now contribute converted stored data, following ACPI 6.6 §19.6.132. All 255
checked behavior/control pairs pass: 44 bytecode, 30 complete-state bridge, 25
target-dispatch, 55 generic, 79 integer and 22 pipeline pairs. CopyObject and
Local/Arg bindings retain their existing contracts. Broader bytecodes, field
evaluation remain pending; ACPI-005 and aggregate source
anchors stay open.

[Equal-extent named Buffer Store](storage/named-buffer-store.PORT.md) admits Buffer sources when both logical extents match, including zero, self-store
and source padding. All 97 new and 504 retained complete-state behavior/control
pairs pass in the recorded isolated worktree, with 12 public Rust observations.
Those exact production and fixture hashes match the integrated source at
`ea4557d`; this is retained worktree evidence, not a canonical-path rerun.
The subsequent [named Store rules](../../../../spec/boot/firmware_compatibility.md#store-into-an-ordinary-named-buffer)
preserve a nonempty target's length and let an empty Buffer adopt a Buffer source's length.
Aggregate source anchors remain pending.

[Returned object graph quotas](objects/result-graph.PORT.md) apply one shared object/byte budget at the public Program boundary. Nested byte
backing and Package member chains are validated without evaluating references,
resolving names or copying the graph. The 49 pure-kernel, 27 Program and three supplemental behavior/control pairs
pass in the recorded isolated worktree. Rejected results expose no
value while preserving prior execution effects and diagnostics. The completed
[ACPI-006 resource audit](../pipeline/resource-limits.PORT.md) records the precise bounded Program profile
and low-level API boundary. No upstream source anchor is promoted by this
original composition.

[Zero-length Buffer destination conversion](storage/zero-buffer-store.PORT.md) retains zero extent for Integer and fully admitted String sources. The 86
focused checked behavior/control pairs and six public Rust observations remain
bound to their isolated worktree. Their production and fixture hashes match the
integrated source at `3a74b52`. Storing an empty String now clears a nonempty
Buffer and preserves its length.

[BankField and IndexField namespace installation](namespace/field-indirect.PORT.md) extends
the same canonical FieldUnit and namespace transaction with explicit region,
selector and data identities. Static literal BankValue metadata is retained;
dynamic declaration operands and live field evaluation remain open. Earlier
normal-Field receipts describe the preserved `24aed04` checkpoint.

[Static Name lookup](../../../../../source/platform/libraries/acpi/aml/declarations/static_declarations.omg) returns the initializer span of
one absolute path in a caller-owned AML term list. A caller sets the work
budget. Each declaration or scope exit costs one step. The parser tracks at
most sixteen simultaneous scopes including the root. It descends into Scope,
Device, Processor, PowerResource and ThermalZone bodies and skips Method, Field and literal data by their
encoded extents. It recognizes Alias, Event, Mutex, OperationRegion with literal
bounds, and DataTableRegion with three literal String identifiers. It records
the complete DataTableRegion declaration span in the enclosing scope. The
bound Program handles identifier expressions that require evaluation. Lookup consumes the whole
term list and returns an empty span on failure, including a duplicate Name
for the requested path. The [q35 routing check](../../../../tools/checks/devices/edu-register.md#check-the-raw-routing-package)
uses this subset to locate a package in the full DSDT.


The 1 KiB loader and the full-table static reader share the integer token
decoder. Structural lookup retains the complete literal and end offset.
Consumers evaluating the value select the DSDT integer width. ACPICA
20250404 returned `FFFFFFFF` and `76543210` for Ones and the low half of
`FEDCBA9876543210` in revision 1. Revision 2 retained all 64 bits.

### Noop and VarPackage declarations in full tables

The reader advances over a module-level Noop using one traversal step. For
Name initializers encoded as VarPackage, it checks the package boundary and
reads a literal count or the NameString of a count object within that boundary. Nested initializer bytes stay
inside the named object. The test Buffer contains a decoy Name(TAIL, One).
The reader finds the actual TAIL and the method following it. A truncated
count or an unsupported count expression stops the static lookup. The special If(Zero)
External metadata envelope still accepts only External declarations.
[Scanner fixture](../../../../../tools/checks/devices/edu-register/namespace/static_package_checks.omg)

ACPIExec 20250404 returned 42 from TAIL and "item" from PICK in the 57-byte
TermList. Adding it to a captured q35 DSDT produced an 8,372-byte checksummed
table. The host route reader resolved slots 1 and 2 to GSIs 21 and 22. The
previous reader rejected that table at the first Noop.

A 130-byte TermList covers count names in local, root and parent scope.
The scanner finds each package, a method after all three, and the outer TAIL
name after a Buffer containing the same name bytes. ACPICA evaluated the
package sizes as three and two, and the method reading the root-count package
returned 0x21. PkgLength also bounds the entire count NameString. A truncated
segment, malformed segment or root-only path fails before later declarations.

### Fixed-width buffer fields in full tables

The static reader consumes CreateBitField, CreateByteField, CreateWordField,
CreateDWordField and CreateQWordField with a named backing object and a
constant index. It records each destination in its declaring scope. The
bounded loader checks the backing type and the bit range when installing
the field. [Scanner fixture](../../../../../tools/checks/devices/edu-register/namespace/static_buffer_field_checks.omg)

In an 8,433-byte variation of the captured q35 DSDT, inserting all five
declarations before the firmware TermList preserved GSI 21, 22 and 16 for
devices 1, 2 and 25 on pin 0. In a second variation a Word field named GSIF
inside PCI0 hid the outer interrupt-link Device. The q35 query rejected the
incomplete eight-link namespace. Renaming only that field to ZFLD restored
the routes for devices 1 and 2.

The reader also recognizes CreateField with a named Buffer and literal bit
offset and length. An 8,530-byte q35 DSDT variation containing this form
preserved GSI 21 for device 1 and GSI 16 for device 25. The bounded loader
rejects zero-length and out-of-range fields before publishing their names.
[Variable field methods](../../../../tools/checks/acpi/method.md#variable-width-buffer-fields)

All six forms can also take an inline Buffer with a literal size. The static
scanner inspects the size inside PkgLength and skips the initializer bytes
before parsing the index and destination. A Name encoding in those bytes
cannot introduce a binding. The bounded loader allocates a backing Buffer
and binds only the field. If the field is out of range, the namespace is full,
or the destination's parent is missing, the declaration releases its temporary
backing object. [Loader cases](../../../../../tools/checks/acpi/loader/inline_buffer_fields.omg)

### Alias source lookup

The loader searches from the declaring scope for a bare source NameSeg. An
explicit parent prefix or absolute path selects its exact scope. The alias
retains the source object ID. The [native loader fixture](../../../../../tools/checks/acpi/loader/namespace/alias_sources.omg)
uses an ACPICA 20250404 SSDT with nested Devices. ACPICA returned 0x11 for
the inherited source, 0x22 for the shadowing source and 0x11 for the explicit
grandparent. Removing the root name makes the load fail atomically.

### External declarations in full tables

The canonical loader and the full-table declaration walker read bare Externals
and the module-level `If (Zero)` block emitted by iASL. Both validate each
NameString, ObjectType and ArgumentCount, then continue searching the
surrounding scope. An External describes an object defined elsewhere and
creates no local binding. Each declaration consumes scanner fuel. A dynamic
predicate or a different opcode inside the block returns UnsupportedSyntax.

The [native fixture](../../../../../tools/checks/devices/edu-register/namespace/static_external_checks.omg)
contains two Externals, one Device and one two-argument method. ACPICA
20250404 evaluated READ to 42. The full-table reader located the same
integer and found no local binding for the external Device. The
[canonical loader fixture](../../../../../tools/checks/acpi/loader/namespace/externals.omg)
retains both imported paths, types and arities and loads the following local
declarations. Invalid arity, an executable statement in the block or exhausted
work rolls back the entire load.

### Reopening an existing scope

The [native loader canary](../../../../../tools/checks/acpi/loader/namespace/scope_reopen.omg)
loads a 131-byte term list assembled with ACPICA 20250404 and `iasl -oa`.
A Device reopens its enclosing hub by a bare NameSeg. A nested Device defines
a nearer hub and reopens that one. Two explicit parent prefixes select the
outer hub again. ACPICA and Cathedral read 0x11 from the outer VAL0, 0x22
from the inner VAL0 and 0x33 from the outer VAL1. The loader also checks that
reopening the outer hub leaves the Device without a local hub entry.

## Fixed-width buffer field declarations

The canonical 1,024-byte loader resolves the Buffer operand of
CreateBitField, CreateByteField, CreateWordField, CreateDWordField and
CreateQWordField in the current scope. It retains the backing object ID.
CreateBitField counts bits and the other four declarations count bytes.
Each declaration checks the entire field against the source Buffer and
binds the new name only after the check succeeds. Aliases preserve the
backing identity. Load-time evaluation here accepts literal offsets and
Buffers from the current source unit. General CreateField, computed
operands and declarations inside an executing method remain open.

The original native fixture loaded 137 bytes of AML assembled by iASL
20250404. The expanded method fixture loads 255 bytes. The fixed-width field reader and ACPIExec observed 1, 0x34,
0x5634, 0x9A785634 and 0x11F0DEBC9A785634. A field declared inside DEV0
through an enclosing Buffer alias read 0x22 from the final byte. Methods in
the root and device scopes returned ObjectType 14 in both interpreters.
An offset at the end, Ones as a byte index, a Local used as an offset, and
a truncated declaration all left the initial namespace intact.
[Method fixture](../../../../../tools/checks/acpi/method/fields/buffers/static_buffer_fields.omg)

## Pinned object and path tests

All five object tests from the pinned Rust crate run through the same public
integer and bit-copy helpers used by the executor. They cover the exact
five-byte copy result, little-endian buffer conversion, and a 36-bit field
truncated to 32 bits or retained at 64 bits. [Object fixtures](../../../../../tools/checks/acpi/operator/pinned/pinned_objects.omg)

The four cases in upstream `tests/namespace_paths.rs` exercise relative
inputs to insert, get, alias, level creation, level removal, resolution and
search. The positive case stores seven under an absolute path and resolves a
relative `_STA` under `\_SB.DEV0`. Extra controls search for a level past a
plain object with the same name, select the nearest level when it exists, and
check lookup after level removal. [Namespace fixtures](../../../../../tools/checks/acpi/operator/pinned/pinned_paths.omg)

`namespace_levels.search_for_level` validates the starting scope and bounded
path representation. A single relative segment searches ancestor levels.
Other well-formed names pass through as in the source pin. The static loader
shares the ancestor walk and retains its existing ability to reopen an entry
or create a local scope.

## Constructing namespace names and entries

A name can retain an ordered component slice, or hold a resolved bounded path.
The single-segment constructor preserves all four NameSeg bytes. Namespace
child lookup and field declarations both pass that relative path to the same
scope-aware validator. Empty levels record the requested kind. Ordinary
object bindings and aliases use the same entry constructor, with their alias
flag set independently of the shared object identity.

The native loader and pinned Rust constructors agree on six fresh level
kinds, both alias flags, and three single-segment names. Additional controls
check invalid segments and error ordering for relative scopes. The aggregate
and AML source inventories cover all 52 anchors in the pinned namespace file.
Five of these describe the Rust host's Unicode tree printer. The predefined
namespace still needs host compatibility choices and a global lock provider.
[Construction checks](../../../../../tools/checks/acpi/loader/namespace/namespace_construction.omg)

## Containing namespace levels

For an absolute object name, the namespace returns the index of its
containing level and its final four-byte segment. A missing ancestor returns
the first missing prefix. Binding checks the same lookup before changing the
namespace. Root and relative object names return explicit errors.

The native loader and pinned Rust namespace agree on root and nested
successes and on missing parents at three depths. The native checks also
confirm that a failed insertion preserves both arena counts.
[Parent-level cases](../../../../../tools/checks/acpi/loader/namespace/parent_levels.omg)

## Component path normalization

The component API accepts Root, Prefix and four-byte Segment values.
Normalize appends segments and pops the preceding segment for each Prefix.
A Prefix without a preceding segment fails at that component. Absolute
normalization requires an initial Root. Binary AML NameStrings that begin
with parent prefixes still use the existing scope-aware resolver.

This port adapts AmlName from rust-osdev/acpi at
`257aa561aa190f1cfe2de5d1a4f0af9d09ff1db5` under MIT OR Apache-2.0.
It accepts at most 1,024 components and 16 segments at any step, checks segment
bytes, and rejects a Root after the first component. The native loader
checks all 242 sequences of up to four AAAA, BBBB and Prefix components
with and without an initial Root. Each normalized path or underflow result
matches the pinned Rust implementation. Separate controls check the 16th and
17th segments, misplaced Root, invalid NameSeg and input work limit. Namespace
and routing callers share the single-unqualified-segment search predicate.
[Component operations](../../../../../source/platform/libraries/acpi/aml/namespace/path_components.omg) · [Oracle values and controls](../../../../../tools/checks/acpi/loader/namespace/component_names.omg)

### Namespace level traversal

`namespace_walk::begin` yields the root. Pass each returned level to
`advance` with the same namespace snapshot. Set `descend` to false to skip
the level’s children. A caller can stop at any visit. Each step inspects
at most 32 entries, comparing at most 16 NameSegs in wire-byte order.
Only entries with namespace levels appear in the result.

The native loader canary visits 12 levels inserted out of order. It checks
the full order and independently prunes the root, two interior levels and
a sibling subtree. All five sequences match the pinned Rust
`Namespace::traverse`. A stale index, an invalid path and a count exceeding
the namespace limit produce explicit failures.
[Traversal fixtures](../../../../../tools/checks/acpi/loader/namespace/level_walk.omg)

## Opcode vocabulary

The static loader reads each leading token through `wire_tokens::read`.
The decoder selects fixed instructions by their wire value, preserves digit
and name bytes, and converts the Local and Arg families to zero-based slots.
A reserved encoding reports UnsupportedSyntax at the original opcode offset
and retains the wire value and consumed cursor. A lone extended prefix
reports truncation at the missing byte. Standalone LNot uses one byte.
Only the three negated comparisons consume a second byte.

The loader canary covers all 256 single bytes, all 256 extended suffixes
and all 256 LNot lookaheads at a nonzero offset, plus an empty input.
The success masks, token classes, values and consumed lengths come from
the pinned Rust MethodContext::opcode running on those streams. This
lexical coverage applies independently of whether a method can execute
a recognized instruction. [Loader cases](../../../../../tools/checks/acpi/loader/names/wire_tokens.omg)

## Pinned namespace regression tests

The relative-path API tests exercise five namespace operations, both upward
searches and scope-first resolution. The absolute controls insert and read
the Integer 7 and resolve `_STA` under `\_SB.DEV0`.
[Native path checks](../../../../../tools/checks/acpi/operator/pinned/pinned_paths.omg)

The two original `tests/name_search.rs` DSDTs each contain 84 bytes. One
declares `\RAMX` inside the device and uses the relative name `RAMX` in
its Field declaration. The other declares the region at the root and
names `\RAMX` explicitly in the device. Both install `\AMW0.WFUN` as a
32-bit field at bit zero of the same SystemMemory range, base 0x1000 and
length 0x100. The native loader checks the region object ID directly.
[Field bindings](../../../../../tools/checks/acpi/loader/names/pinned_name_search.omg) · [Fixture hashes](../test-scenarios.json)

## NameString wire forms

The decoder recognizes NullName (0x00), DualNamePrefix (0x2E) and
MultiNamePrefix (0x2F). All nonempty forms read segments through the same
four-byte NameSeg decoder. The native suite exercises 76 names, comparing
each segment and the first unread byte with the pinned Rust NameString parser.
The cases cover unprefixed names, a root prefix, one parent prefix and the
maximum 16 parent prefixes. MultiName counts range from one through 16.
Truncating the last segment fails at all 72 nonempty names. For a zero-count
MultiName the Rust parser accepts an empty path. Cathedral reports BadEncoding
at the count under the ACPI SegCount range of 1 through 255.
[Wire fixtures](../../../../../tools/checks/acpi/operator/namespace/wire_names.omg)
