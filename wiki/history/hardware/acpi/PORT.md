# ACPI source inventory and partition (ACPI-000)

## Scope and status

The pinned corpus contains 52 Rust files. Its current source map records 900
translated, 77 omitted and 604 pending source anchors. The fixture inventory
records 63 native translations, one Rust-only omission and two pending
cases among the 66 Rust tests. It includes compiled AML from
18 of 19 standalone ASL/AML assets. The remaining captured PC BIOS table
requires firmware redistribution rights.
[Source dispositions](inventory.json) · [Test and asset records](test-scenarios.json)

### Bounded AML core

ACPI-004 and ACPI-005 are **tested** for the [bounded Program profile](pipeline/resource-limits.PORT.md).
The six files under `src/aml/` have 320 source anchors. Of these, 286 map
to implementations and 34 have recorded omissions. The omissions include
Rust trait plumbing, allocator and synchronization details, formatting,
lexical false positives and the live handler registry. The wider inventory
also covers platform integration, Rust tools and tests.

The [static loader](aml/PORT.md) retains declaration spans and aliases.
The [module loader](../../../../source/platform/libraries/acpi/pipeline/initialization/module_initialization.omg) adds executable
terms, retaining each table only on successful completion. See the
[dispatch loop](interpreter/execution/PORT.md#bounded-dispatch) for
method, package and field execution. All three layers use ordinary owned
data. Physical access, live host services, concurrent method execution and
device changes after the initialization walk remain outside this profile.

The native checks cover the upstream semantic groups with the
[recorded differences](#five-tests-with-different-reference-results).
Two upstream uACPI cases (`ref_to_local` and `copy_object_to_self`) remain
pending in the test inventory. Neither is counted as passing. The captured
BIOS table is also excluded from native coverage. The current results
below supersede the standalone checkpoint notes for the combined path.

The Field read, output and write entries now cover the complete bounded
sequence from the [resolved request](../../../../source/platform/libraries/acpi/interpreter/execution/fields/field_request.omg)
through normal, bank or index transfers to [value delivery](../../../../source/platform/libraries/acpi/pipeline/fields/field_completion.omg).
The [arithmetic checks](interpreter/execution/PORT.md#resuming-arithmetic-field-accesses)
include operations with two successive transfers. The original detached
component reports retain their narrower historical scope. Native access
and acquiring a required lock remain external services.

The [method and table frame tests](interpreter/execution/PORT.md#method-and-table-frames)
cover scope, source spans, argument binding, operation order and nested blocks.
The [operation checks](interpreter/execution/PORT.md#pending-operations)
include seven-argument calls, variable Package sizes and decoded immediates.

### Checked definition blocks

The [table index](../../../../source/platform/libraries/acpi/pipeline/tables/definition_blocks.omg) adapts
[`tools/aml-test-tools/src/tables.rs`](https://github.com/rust-osdev/acpi/blob/257aa561aa190f1cfe2de5d1a4f0af9d09ff1db5/tools/aml-test-tools/src/tables.rs).
Each entry pairs a decoded SDT header with its content range in the immutable
input. The [hosted runner](../../../tools/checks/acpi/method-upstream.md#loading-a-dsdt-with-its-ssdts)
requires a nonempty sequence, valid signatures and checksums. It rejects a
declared length past the end of the input before taking a slice. Installed
tables share a 1,024-byte AML budget across 16 slots. Catalogs and located
SDTs use their own admission checks after the first DSDT.
The [native constructor](pipeline/PORT.md#copied-platform-tables) shares
the source and work limits with the profile. Table streams skip repeated
images after comparing the complete header and AML.

The [native checks](../../../../tools/checks/acpi/method/fixtures/block_checks.omg)
exercise both limits, malformed trailing data, bad lengths and checksums,
standalone SSDTs, table order and content offsets.

### Raw opcode tests

The [hosted wrapper](../../../../tools/checks/acpi/method/fixtures/opcode_fixture.omg)
builds a zero-argument MAIN around the original four opcodes from
[stray_opcodes_test.rs](https://github.com/rust-osdev/acpi/blob/257aa561aa190f1cfe2de5d1a4f0af9d09ff1db5/tests/stray_opcodes_test.rs).
It passes a TermList directly to the native loader. SDT construction
and handler plumbing in the upstream runner remain separate work.
The [PkgLength encoder](../../../../tools/checks/acpi/method/objects/packages/package_length.omg)
adapts both functions in the pin's `tools/aml-test-tools/src/pkglength.rs`.
Raw lengths can reach 0x0fffffff. A package payload can reach 0x0ffffffb
because the encoded size includes its own four bytes. The encoder returns
a zero byte count on overflow. A valid raw zero takes one byte.

Linux x86-64 checks cover every width transition, the last 1,016-byte
method body that fits the 1,024-byte input and the first oversized body.
The pin's stray One test passed. At both AML widths the native fixture
returns Integer zero and rejects an expected String. Other controls check
a changed Integer, different String contents and lengths, a truncated
String and a Buffer with the expected String's bytes.

### Package names and String lookup

All four [package name tests at the Rust pin](https://github.com/rust-osdev/acpi/blob/257aa561aa190f1cfe2de5d1a4f0af9d09ff1db5/tests/package_name_references.rs)
now have native fixtures. The [method suite](../../../../tools/checks/acpi/method/fixtures/tables/pinned_package_reference.omg)
reads the Rhino device's `LED0[1][3][1][0]` and verifies both the stored
scope and the resolved target of `^LEDS`. The forward reference resolves
to a different device under the same bus. The [EDU suite](../../../../tools/checks/devices/edu-register/routing/pinned_link_objects.omg)
covers routed link objects.

At both AML widths the original `GET0` method returns the eight bytes
of `\_SB.FOO`. In a control, FOO names BAR and BAR names the Integer BAZ.
One `DerefOf` returns BAR's String `\_SB.BAZ`. ACPICA 20250404 and the
Linux x86-64 method suite on Omega `51901d1fca68` agree on both results.
The bounded [executor](../../../../source/platform/libraries/acpi/interpreter/execution/operands/dereference.omg) also handles
explicit RefOf and Index operands. [Region fields](interpreter/execution/PORT.md#region-fields-reached-by-derefof)
require an explicit read completion when consumed as values.

### Five tests with different reference results

These translations keep the original AML and test the observable differences
under Cathedral's [compatibility policy](../../../spec/boot/firmware_compatibility.md#resolving-aml-compatibility-questions).
The original Rust tests pass at the pin. The following results were tested
on Linux x86-64 with Omega `51901d1fca68` and ACPICA 20250404. All 22 TermLists
assembled with `iasl -oa` at DSDT revisions 1 and 2 matched the native fixtures.

In [three DerefOf methods](../../../../tools/checks/acpi/method/fixtures/tables/pinned_returns.omg)
the Rust pin accepts a numeric BufferField and returns zero. ACPICA reports
`AE_AML_OPERAND_TYPE`. Cathedral returns `UnsupportedValue` with no result at
offsets 35 (direct), 36 (local after Store) and 34 (saved to Local0).
Supplying `RefOf(BF00)` instead gives zero in both interpreters. Changing
the source byte from `0xaa` to `0xab` then gives one.

Both [IndexField methods](../../../../tools/checks/acpi/method/fields/buffers/indirect_field_traces.omg)
return zero. In the mixed-width method, ACPICA and Cathedral use 16-bit
transactions for the declared WordAcc register. The Rust handler supplies
8-bit data, so only its first selector matches. In the misaligned method,
ACPICA and Cathedral repeat the selection between each Preserve read and
write. The Rust sequence matches the first two commands and then omits the
next selector. Both mismatches leave the method at `UnresolvedRegion`.
The full simulated sequences complete in 12 and 20 operations respectively.
The tests exercise the hosted handler without accessing hardware.

### Five inline AML object tests

The opcode and method suites exercise all five inline tests from the pinned
`src/aml/object.rs` module. They copy fifteen bits between independent
buffers, convert a five-byte buffer to an Integer, extract nine unaligned bits,
and convert a 36-bit field from each of the two original backing buffers.
The resulting five-byte copy is `fd de 01 00 00`. The 36-bit fields yield zero
at the 32-bit Integer width and `0xf00000000` at the 64-bit width.
[Original Rust module](https://github.com/rust-osdev/acpi/blob/257aa561aa190f1cfe2de5d1a4f0af9d09ff1db5/src/aml/object.rs#L608) · [Omega operator fixtures](../../../../tools/checks/acpi/operator/pinned/pinned_objects.omg) · [AML methods](../../../../tools/checks/acpi/method/fixtures/tables/pinned_object_fields.omg)

All five original Rust unit tests passed. The public Cathedral runner, the
pinned Rust interpreter and ACPICA 20250404 also agreed on 30 method results
across both DSDT widths, using the original bytes and two sets of changed
source and destination bytes.


The ACPI-001 header milestone passed 65 original semantic scenarios and
three negative controls. The subsequent q35 firmware checks cover the table
discovery path used by the EDU guest.
[Header verification](tables/headers.PORT.md) · [Firmware checks](../../../tools/checks/devices/edu-register.md)

The implemented ACPI-001 slice covers initialized-byte RSDP/SDT headers,
checksums and RSDT/XSDT entries within its explicit 4096-byte input profile.
Fixed tables and topology have separate scope/verification reports in
[fixed.PORT.md](tables/fixed.PORT.md) and [topology.PORT.md](tables/topology.PORT.md).
Those slices pass 291 and 77 original Omega semantic scenarios respectively,
each with three body-mutating controls. The [AML helper slice](interpreter/PORT.md)
passes 150 integer/byte scenarios and three body controls. The [static AML layer](aml/PORT.md)
passes 27 semantic cases and 27 body controls for bounded parsing, declarations
and namespace behavior. [Field declaration metadata](aml/fields/PORT.md) adds
18 cases and 18 body controls for all three declaration families and five
FieldList forms. The [integer executor](interpreter/execution/PORT.md) passes
79 checked-interpreter pairs; [declaration capture and owned-source execution](pipeline/PORT.md)
adds 22 pipeline pairs and current parser/field regressions.
The supplementary [public interpreter probe](https://github.com/CathedralOS/Cathedral/blob/f44fa2571184605842b40e997c5cc015eda2bc39/tools/ports/acpi/aml-public-execution/README.md)
records 49 finite Rust loader/evaluator observations, including 24 successful
value/state agreements. Corresponding errors, pin differences and thirty
explicitly excluded fixture rows remain separately recorded.
The [resource parser](resources/PORT.md) adds 210 checked-interpreter pairs, four
constant-evaluation pairs and 187 actual public Rust observations, including
64 normalized supported-result agreements. It checks bounded envelopes, all
pin-supported descriptor families including GPIO/I²C, aggregate dispatch and
strict template termination/checksum. Other defined families retain explicit
unsupported spans. Runtime fields and complete object/context behavior remain
pending. No count implies full AML compatibility.
The [UEFI adapter](../../../../source/kernel/boot/uefi/firmware/acpi/q35_tables.omg)
uses the [fixed table package](../../../../source/platform/libraries/acpi/tables/build.omg) for fixed ACPI data and bounded physical copies.
Keep this package independent of AML. The separate
[userspace driver](../../../architecture/platform/firmware.md#optional-acpi-compatibility-driver) imports the Q35
resolver to evaluate the copied DSDT and report the observed GSI.

## Pin, licensing and exceptions

- [rust-osdev/acpi](https://github.com/rust-osdev/acpi), exact commit
  `257aa561aa190f1cfe2de5d1a4f0af9d09ff1db5`, package version 6.1.1.
- The verification commands below accept a separate checkout of that revision.
- Manifest spells `MIT/Apache-2.0`; README explicitly grants the dual license.
  Preserve `MIT OR Apache-2.0` for derivative translations and modified-file
  notices. Root licenses retain `Copyright (c) 2018 Isaac Woods`.
- The source inventory and fixture records carry SHA-256 digests for the pinned
  Rust sources, bytecode assets and license evidence. [Source inventory](inventory.json) · [Fixture records](test-scenarios.json)
- Retained texts: [licenses/rust-osdev/acpi](../../../../licenses/rust-osdev/acpi).
  Root notice: [THIRD_PARTY_NOTICES.md](../../../../THIRD_PARTY_NOTICES.md).

The crate grant is not treated as a blanket grant for external fixtures:

| Input | Audit finding / handling |
| --- | --- |
| `tests/pc-bios_acpi-dsdt.asl` | Disassembled firmware with Intel ACPICA disassembler notice; firmware origin/license unresolved. Hash/scenario metadata only; no fixture import or translation. |
| `tests/uacpi_examples.rs` | The pinned source credits nine uACPI README examples. Their MIT origin, retained license and seven compiled fixtures are documented below. |
| `tests/global_lock.rs::uacpi_global_lock_test` | MIT-licensed uACPI test with four recursive acquisitions and releases. The Rust adaptation omits the locked region-field write. [Source and execution results](#global-lock-test-origin) |
| External uACPI suite | Not present or pinned by this checkout; no suite/source license or execution result inferred. |
| `tools/no-alloc-check` | README credits an external zulinx86 example; implementation would require that provenance review before translation. Only metadata inventoried. |
| Remaining crate-authored tests | Root grant reviewed; no separate external origin identified in the audit. This is not a claim to have proved provenance beyond the available source notices. |

Some tools lack their own Cargo license field; metadata inventory does not
copy those implementations or settle external-example licensing. Actual
translation must retain the origin of every imported dependency or fixture.

## Exhaustive maps

- [inventory.json](inventory.json): all **52 Rust files, 1,581 lexical anchors**
  under `src/`, `tests/`, `tools/`, including the excluded no-allocation tool.
  Every anchor has partition labels, queue tasks and an implementation status.
  Target paths and code fragments were checked against the current Omega sources,
  including the partial mappings on pending Rust anchors.
  The table/topology/static-AML/helper slices overlay only translated anchors; their narrow omissions do
  not remove future work from this complete corpus.
- [partitions.json](partitions.json): per-file SHA-256, categories, queue tasks,
  and observed allocation/concurrency/unsafe/host-I/O indicators.
- [test-scenarios.json](test-scenarios.json): **66 Rust tests, three ignored**,
  **19 ASL/AML assets**, hashes, named ASL methods and provenance exceptions.
  The [native upstream fixture results](../../../tools/checks/acpi/method-upstream.md)
  identify the assembled TermLists that have run through the public Program API.

The lexical index binds complete file hashes but does not expand macros or
pretend to be a Rust semantic parser. Symbol partition labels describe work;
a file can contain multiple kinds. Indicators are review aids, not inferred
proofs that a function is pure or safe.

## Partition and ownership

| Source surface | Work partition | Destination / constraints |
| --- | --- | --- |
| `rsdp.rs`, `sdt/mod.rs`, `sdt/*.rs` | Byte/table facts and table parsing | ACPI-001/002; initialized bounded bytes, explicit little endian and structural lengths; no reference cast into untrusted input |
| `lib.rs::AcpiTables`, `AcpiTable` | Discovery plus physical handler boundary | Split entry decoding/selection from mapping and table custody; addresses remain data |
| `address.rs` | GAS representation/validation plus `MappedGas` access | Retain region-space/access-width facts; do not translate raw volatile mapping into ambient access |
| `registers.rs` | Fixed-register operations and status/control bits | Facts can translate independently; read/write effects, event enabling and sleep control are later boundaries |
| `platform/{interrupt,numa,pci}.rs` | Platform topology | ACPI-003 inert CPU/controller/NUMA/PCI-region descriptions, without controller/MMIO authority |
| `platform/mod.rs` | Topology plus platform control | Split pure descriptions from event initialization, ACPI mode transition and AP wakeup mailbox writes |
| `aml/mod.rs` cursor/opcode/package/name parsing | AML syntax | ACPI-004 bounded deterministic input and namespace construction |
| `aml/mod.rs` interpreter/method operations | AML execution | ACPI-005 arithmetic/conversions/control flow/packages/fields; ACPI-006 work/recursion/output limits |
| `aml/namespace.rs` | Namespace plus compatibility policy | [Platform adapter](ADAPTER.md#firmware-identity) supplies native identity and verified interface claims |
| `aml/object.rs` | Value algorithms plus shared mutable object ownership | Preserve semantics through explicit bounded storage/ownership; no unchecked translation of `Arc<UnsafeCell>` or the global `ObjectToken` convention |
| `aml/resource.rs`, `aml/pci_routing.rs` | Resource decoding and routing results | Syntax/byte facts separate from `_PRT` evaluation and later authority grants |
| `aml/op_region.rs`, `Handler` | Handler callbacks | ACPI-007 named physical/MMIO/port/PCI/time/wait/mutex/debug/fatal boundaries; none installed by parsing |
| `tools/` and test infrastructure | Host-only test adapters/compiler runners | Never target code. `iasl`, filesystem/process execution, real dump access and external test suites need separate harness treatment |

## Allocator, concurrency and policy assumptions

Default Cargo features enable `alloc` and `aml`. The no-allocation core can
find/enumerate raw tables, while platform extraction uses allocator-parametric
vectors and defaults to `Global`. AML adds vectors, strings, BTreeMap, Box,
Arc and SmallVec. A translation must select explicit capacities/allocators and
exhaustion outcomes; neither parser input nor firmware supplies allocation rights.

The interpreter coordinates namespace/region maps with spinlocks and a single
object mutation token, uses atomic event/global-lock state, and has explicit
unsafe Send/Sync assertions. `Handler` owns reentrant mutex operations and
infinite-wait timeout 0xffff. The pin documents that balanced method-exit mutex
release is not enforced. These assumptions require a Cathedral ownership/work
model; copying Rust marker traits cannot establish it.

The [physical mapping test](https://github.com/rust-osdev/acpi/blob/257aa561aa190f1cfe2de5d1a4f0af9d09ff1db5/src/lib.rs#L763-L770)
passed at the pin. Despite its name, the generic bound checks only `Send`.
The test never calls the helper, constructs a mapping or transfers it.
The inventory omits this compile-time Rust check and Rust test-module
declarations. Physical mapping and transfer still require the
[adapter's ownership and lifetime checks](ADAPTER.md).

`MAX_NAME_PATH_INDIRECTIONS = 8` bounds one name-resolution chain, not all AML
work. Loops, recursion, namespace growth, object allocation and returned data
require separate budgets, now supplied by the bounded Program profile
([ACPI-006 resource audit](pipeline/resource-limits.PORT.md)). The upstream test README names several
external tests that can hang; they must become timeout/exhaustion scenarios,
not be silently deleted or counted as passing.

Upstream `_OS` identifies Windows NT and `_OSI` uses a hardcoded list. Cathedral
instead follows [native ACPI identity](../../../spec/boot/firmware_compatibility.md#native-acpi-identity).
The separate upstream `AcpiQuirks::ignore_xsdt` table selection choice remains
subject to adapter review.

## Test partitions and evidence limits

The 66 Rust test records include unit bit-copy/conversion/resource tests,
namespace lookup, fields/index/bank access, operation-region mocks, global-lock
concurrency, packages/references, malformed opcode handling and host helper
checks. The default upstream run ignores three tests. Each was selected
individually with `cargo test --test <suite> <name> -- --ignored --exact`
at 257aa561 with iASL 20250404. The inventory retains the ignore flags.

| Test | Pinned Rust result | Cathedral observation |
| --- | --- | --- |
| `test_buffer_field_implicit_conv` | Passed | A053 base 0, length 4096, field A at byte 24 |
| `reference_rebind_semantics` | InvalidOperationOnObject at Store on a Reference | Local0 remains 123 and Local1 becomes 321 |
| `increment_decrement` | ObjectNotOfExpectedType, expected Integer and got Reference | Stops at offset 10 |

The [region fixture](../../../../tools/checks/acpi/method/namespace/module/module_regions.omg)
retains the entire TermList of the 96-byte SSDT. At both AML widths,
changing ADAT[4] to 0xa7 changes the base to 0xa7 even with nonzero
neighbors. Index 16 fails with Bounds. The field binds to A053 without
reading memory. The Rust handler expects only mutex construction, which
the bounded loader replaces with an inert Global Lock object.

ASL scenarios cover buffers/strings, integer conversions, methods/scopes,
packages, field creation, control flow, thermal/power objects and multi-table
loading. Their content is not copied into this milestone. Future tests must
retain valid/malformed cases and actual expected observations; script exit zero
alone is insufficient. In particular, the upstream uACPI adapter returns success
for unsupported `resource-tests`; that path must never become positive coverage.
The no-alloc-check executable is build-only by design and must not be run.

No upstream Rust tests, ASL compiler, AML interpreter, Omega parser, simulator
or hardware checks were run for this inventory milestone. This is not an Omega
language blocker. Missing future implementation remains ordinary queue work.

## Pinned Rust verification

The upstream workspace’s default unit and integration tests passed on
Linux x86-64 at `257aa561aa190f1cfe2de5d1a4f0af9d09ff1db5`. Cargo ran
63 tests and honored three upstream ignore attributes. All 66 results map
to their original source path and function. The adapter’s single passing
test checks filename replacement. [Test inventory](test-scenarios.json)

The [host path fixture](../../../../tools/checks/acpi/method/fixtures/adapter_path.omg)
translates `change_exec_name` and its test from
[`tools/uacpi-test-adapter/src/main.rs`](https://github.com/rust-osdev/acpi/blob/257aa561aa190f1cfe2de5d1a4f0af9d09ff1db5/tools/uacpi-test-adapter/src/main.rs#L91).
The pinned Rust test and Linux x86-64 Omega fixture both replace
`/a/b/c/uacpi-test-adapter.ext` with `/a/b/c/aml-tester.ext`.
The fixture accepts either path separator, preserves the last extension
and limits input and output to 256 UTF-8 bytes each. Tests include a
leading dot, trailing dot, missing filename, invalid encoding, NUL,
an exact fit and input and output overflow. This is a pure host test.
It performs no path search or process launch and runs no external suite.

Run the following from the upstream checkout with Rust nightly
`cb1dc3302` (2026-12-11) and iASL 20250404 on PATH.

```sh
cargo test --workspace --lib --tests
```

The separate Cathedral runner checks assembled AML through the Omega Program.
For the touchpad _CRS method it returned all 47 ACPIExec bytes and satisfied
both assertions from the Rust regression. [Named-method verification](../../../tools/checks/acpi/method-upstream.md#named-methods-in-pinned-fixtures)

## Verification

From the Cathedral root, set `ACPI_CHECKOUT` to a checkout of the pinned
rust-osdev/acpi revision. These commands verify the 52 Rust files and all 19
standalone ASL/AML assets, including the PC BIOS source kept upstream.

```bash
acpi_inventory="$PWD/source/platform/libraries/acpi"
(
  set -eo pipefail
  cd "${ACPI_CHECKOUT:?set ACPI_CHECKOUT to the pinned rust-osdev/acpi checkout}"
  test "$(git rev-parse HEAD)" = 257aa561aa190f1cfe2de5d1a4f0af9d09ff1db5
  jq -r '.files | to_entries[] | "\(.value.sha256)  \(.key)"' "$acpi_inventory/inventory.json" | sha256sum --check --strict
  jq -r '.bytecode_assets[] | "\(.sha256)  \(.path)"' "$acpi_inventory/test-scenarios.json" | sha256sum --check --strict
)
```

The current Linux method suite runs the AML interpreter at both integer widths.
The larger native fixtures use an unlimited stack for this process.

```sh
omega --target linux_x86_64 --build-dir build/acpi-method-canary tools/checks/acpi/method/build.omg
(ulimit -s unlimited && build/acpi-method-canary/omega-program)
```

The loader and scalar operator suites have their own Linux build roots. The
resource canary accepts original byte vectors on standard input, and the public
method runner accepts assembled firmware tables. [Loader](../../../../tools/checks/acpi/loader/build.omg) · [Operators](../../../../tools/checks/acpi/operator/build.omg) · [Resource vectors](../../../tools/checks/acpi/resource.md) · [Public AML runner](../../../tools/checks/acpi/method-upstream.md)

The original source-anchor and partition audits are available with their
historical tooling. [ACPI inventory audit](https://github.com/CathedralOS/Cathedral/blob/f44fa2571184605842b40e997c5cc015eda2bc39/tools/ports/acpi/inventory.py) · [Source-anchor audit](https://github.com/CathedralOS/Cathedral/blob/f44fa2571184605842b40e997c5cc015eda2bc39/tools/ports/inventory.py)

[Canonical AML reference kernels](aml/objects/object-references.PORT.md) add full and
transparent unwrap and six reference kinds, with stable-ID allocation, shallow
payload copy and complete package-chain validation. Their 160 checked pairs,
five const pairs and 116 actual public immutable Rust observations pass, alongside
146 existing parser/executor/pipeline/field regression pairs. Generic opcode
execution remains pending.

[Owned AML byte storage](aml/storage/byte-storage.PORT.md) adds explicit Source/Owned
String and Buffer cases, a detached 64×256-byte arena, atomic byte copies and
field operations, stable Index identities and affine Program ownership. Its
138 checked pairs, 306 existing regression pairs, eight const pairs and 21
labelled Rust observations pass. The current regression receipts are under
[the archived owned-byte regressions](https://github.com/CathedralOS/Cathedral/tree/f44fa2571184605842b40e997c5cc015eda2bc39/tools/ports/acpi/aml/owned-bytes/regressions); earlier model-dependent receipts
remain historical with their original hashes. Generic opcode dispatch remains
pending. The source-map count is unchanged: these are partial Object/interpreter
components and an already translated bit-copy dependency.

[Canonical object queries](aml/objects/object-queries.PORT.md) add a single-budget mixed
name/reference resolver, numeric ObjectType and validated String/Buffer/Package
SizeOf components. The query suite passes 96 checked pairs, 306 existing
regression pairs, three const pairs and 44 public Rust observations (41 numeric agreements, two explicit errors and
one caught load panic). Namespace get/bind guards now stage IDs and counts as
u64 locals to reject malformed maximum IDs on the pinned evaluator. Generic
query opcode retirement and absent payload kinds remain pending.

[Detached PCI interrupt routing](pci_routing/PORT.md) translates the pinned routing
file's pure behavior into strict package decoding, first-match selection,
source-scoped link lookup, inert `_CRS` requests and physical SourceIndex resource
selection. The 117 checked pairs validate all 32 route slots, exact request paths
and all 4096 resource bytes. Shared unsigned-count guard fixes also pass fresh
96 query and 27 parser pairs; earlier receipts retain their original hashes. The separate public
Rust probe retains its 101 observations and documented pin differences. AML
method evaluation and interrupt installation remain caller boundaries. No live
access or completed generic AML routing service is implied.

[ASL textual names](aml/namespace/name-text.PORT.md) adds bounded parse/format conversion
into canonical paths, with lowercase folding, underscore padding and explicit
prefix/segment grammar. All 150 checked pairs, three const pairs and 84 actual
public Rust observations pass. The tests include full initialized outputs and
35 canonical guard regressions. Six new source anchors are translated; two Rust
formatting hooks are deliberately omitted. Namespace lookup and generic DerefOf
execution remain separate work.

[Method/device metadata](aml/objects/object-metadata.PORT.md) translates ten pure
MethodFlags/DeviceStatus anchors. All 448 actual public Rust observations agree
with Omega across 56 checked pairs and one constant pair. Decoding retains each
status bit independently; synchronization, firmware validity and enumeration
policy remain caller responsibilities.

[Byte literal preflight](interpreter/execution/byte-literals.PORT.md) adds
StringPrefix and constant-size Buffer admission using the canonical parser and
byte storage. It enforces active-block bounds and source-unit identity, normalizes
BufferSize to the frame integer width, and publishes no value or cursor on failure.
All 75 checked pairs, three constant pairs and 47 actual public Rust observations
are retained against the current used source closure. Dynamic BufferSize,
Package and generic executor dispatch remain pending; the aggregate source-map
counts are unchanged.

[Namespace-level removal](aml/namespace/namespace-removal.PORT.md) adds transactional
subtree entry removal while preserving a same-path object, external aliases and
stable object storage. Its 44 checked pairs, two constant pairs and 12 actual
public Rust observations pass, including full 32-entry and depth-16 cases.
Malformed flat namespaces fail before mutation; no-op requests preserve all slots.
Object reclamation and AML Unload remain separate lifecycle work.

[Normal Field access geometry](field_access/PORT.md) adds complete aligned
region-relative footprints, initialized chunk plans, read-shape metadata and
scalar extraction/update arithmetic. Its 451 checked pairs, three constant pairs
and 362 actual public synthetic-memory observations retain source-bound evidence.
Requested GlobalLock and Preserve-read requirements remain explicit; plans convey
no access permission. Runtime/provider integration remains pending, so aggregate
source-map counts are unchanged.

[Detached Bank/Index sequencing](field_protocol/PORT.md) adds independently
validated register geometry, aligned Index selectors and ordered logical
read/write actions. Its 204 checked pairs, three constant pairs and 60 public
Rust observations pass with exact retained inputs. The public comparison keeps
32 explicit differences; selector overflow rejects before a recipe and lock
requirements remain unmet. Payload transfers, namespace installation,
synchronization and provider/opcode execution remain pending. ACPI-005 and
aggregate source-map counts are unchanged.

[Implicit String-to-Integer conversion](interpreter/values/implicit-integer.PORT.md) adds
the primary Table 19.7 hexadecimal prefix rule, with 630 checked pairs and three
constant pairs. This pure helper does not change upstream anchor counts or finish
implicit operand/target conversion dispatch.

[Primary Integer/Buffer-to-String conversion](interpreter/values/implicit-strings.PORT.md)
adds fixed-width Integer text and spaced byte pairs, with 334 checked pairs and
three const pairs. Aggregate Store/conversion anchors remain pending.

[Canonical object conversions](aml/operators/object-conversions.PORT.md) add direct
ObjectStore preflight with 207 checked pairs, three constant pairs, 100 actual
public Object calls and 66 actual explicit Interpreter observations. The native
operator suite also covers strict Integer, String and Buffer access and the
direct Object buffer and integer conversions. The pinned Integer rule
validates a wide BufferField before narrowing. Generic reference/context/target
integration remains separate work.

[Detached normal Field read assembly](field_values/PORT.md) recomputes geometry
and constructs complete Integer/Buffer results from supplied numeric words. All
301 checked pairs, three const pairs and 259 actual public Rust reads pass.
Outputs retain unmet lock requirements and exact zero tails. Region access and
object/evaluator integration remain pending; aggregate source counts are unchanged.

[Primary implicit conversion dispatch](aml/operators/implicit-conversions.PORT.md) composes
the canonical helpers for all nine direct Integer/String/Buffer combinations.
All 239 checked pairs and three constant pairs pass. Results are detached and
fully initialized; existing-target extent policy, reference/Field resolution and
Store execution remain pending. Aggregate source counts are unchanged.

[Detached BufferField reads](aml/storage/buffer-field-values.PORT.md) return Integer or
Buffer from canonical Source/Owned backing using the Definition Block's bit width.
All 281 checked pairs, three constant pairs and 136 actual public Object calls
pass. One source anchor is translated; strict complete-field bounds and the
pinned byte-versus-bit shape correction are documented. Runtime field dispatch
and conversion integration remain pending.

[Detached normal Field write assembly](field_writes/PORT.md) turns already-converted,
exactly field-sized bits into complete native-width numeric write records. All
454 checked pairs, three constant pairs and 126 actual public Rust probes pass.
Geometry, payload/count checks, Preserve input requirements and unmet lock metadata
are retained. Source conversion/repeated writes, provider access, Bank/Index and
Store/evaluator integration remain pending; aggregate source counts are unchanged.

[Selected normal Field write chunks](field_writes/chunks.PORT.md) expose one
native-word recipe while sharing the bulk extraction/merge implementation. The
separate source-bound corpus passes 175 chunk pairs and the 454 original bulk
pairs, with 126 public Rust observations replayed. This supports later per-chunk Preserve sequencing; provider execution and
Store retirement remain pending.

[Direct object comparisons](aml/operators/object-comparison.PORT.md) compose primary
right-hand conversion with unsigned Integer and lexical String/Buffer ordering.
The 278 checked pairs and three constant pairs verify all type combinations and
complete source admission. Native tests now cover the pinned same-type
comparison, including length-first Buffer ordering. Field evaluation and
logical opcode retirement have separate coverage.

[Field source sequencing](field_sources/PORT.md) prepares one normalized Integer payload,
ordered Buffer pieces, or individual String characters for a normal Field.
All 315 checked pairs, three constant pairs and 38 public Rust observations pass;
the observations retain the pin's single-pass and String-rejection differences.

Empty-source and terminator choices are documented primary-profile interpretations.
Repeated execution, provider/lock access and Store integration remain pending;
aggregate source counts are unchanged.

[Inline Integer Field payloads](field_sources/inline.PORT.md)
expose the shared Integer conversion without a temporary namespace object. All
168 scalar pairs and 315 original object-source pairs pass with exact source and
binary verification. Interpreter Field writes and provider integration remain pending.

[Single-payload Field write sequencing](field_writes/transfer.PORT.md) retains
one admitted payload, orders Preserve reads before their writes, and advances
only on matching acknowledgements. All 102 continuation pairs and eight selected
unchanged assembly pairs pass with exact source/binary verification. Failure
preserves acknowledged-effect counts. Interpreter retirement and providers
remain pending.

[Direct basic-data Concatenate](aml/operators/object-concat.PORT.md) composes all Integer/String/Buffer
pairings with primary right-hand conversion, little-endian integer encoding and
complete admission before combined capacity checks. All 314 checked pairs and
three constant pairs pass. The [executor](../../../../source/platform/libraries/acpi/interpreter/execution/operators/concat_execution.omg)
selects the conversion, applies the target and contributes the result.

[Atomic BufferField byte writes](aml/storage/buffer-field-writes.PORT.md) stage already-converted payloads,
validate the full field and backing, and publish only after String encoding checks.
All 189 whole-store behavior/control pairs, three representative constant pairs
and 89 actual public Object method observations pass. One bounded source anchor
closes; source conversion, target handling and Store execution remain pending.

[Direct Buffer/String Mid](aml/operators/object-mid.PORT.md) validates complete canonical backing,
preserves the source type and slices without overflowing index + requested length.
All 315 checked pairs and three constant pairs pass, including malformed tails
before empty selection and full zero output tails. Parameter evaluation,
reference policy, target writes and opcode retirement remain pending; aggregate
source counts are unchanged.

[Mid opcode execution](interpreter/execution/mid.PORT.md) adds scalar/byte operand conversion, independent owned
expression results and staged target publication. All 116 new and 199 retained
regression pairs pass with exact source/binary verification. The 64 public Rust observations
retain 33 value/state agreements and explicit pin differences. This remains
a partial ACPI-005 component.

[Direct Buffer ToString](aml/operators/object-to-string.PORT.md) admits complete backing before selecting the
ASCII prefix ending at NUL or the requested maximum. All 195 checked pairs and
three constant pairs pass. The 44 public Rust observations retain 33 agreements
and 11 documented NUL/UTF-8 differences. Reference evaluation, target writes and
opcode execution remain pending; aggregate source counts are unchanged.

[Explicit numeric String composition](aml/operators/object-numeric-strings.PORT.md) handles direct Integer, String
and Buffer sources for decimal/hexadecimal formatting. All 255 checked pairs,
three constant pairs and 102 actual public opcode observations pass; the public
record retains 100 String results and two pinned literal-construction panics.
Explicit formatting and width/capacity differences are documented. Operand
resolution, target writes and opcode retirement remain pending; counts are unchanged.

[Direct String-name lookup](aml/namespace/string-lookup.PORT.md) joins canonical String admission, textual
ASL name parsing and scoped namespace search, returning an object ID and path.
All 97 checked pairs and three constant pairs pass, including scope validation,
error precedence and all initialized path segments. The [method tests](#package-names-and-string-lookup)
also check one-step String lookup during execution.

[Positive-extent Buffer preparation](aml/storage/buffer-target-values.PORT.md) originally prepared Integer/nonempty String bytes for a caller-supplied
Buffer extent, preserving that extent through truncation and zero padding. All
204 checked pairs, three constant pairs and 54 public replacement observations
pass; the public record distinguishes seven agreements, 25 differences and 22
excluded-policy observations. The [current named Store rules](../../../spec/boot/firmware_compatibility.md#store-into-an-ordinary-named-buffer)
also cover empty Strings, zero-length targets and Buffer sources.

[Direct logical results](aml/operators/object-logic.PORT.md) compose primary Integer truth conversion and
left-directed relational comparison over canonical basic values. All 346 checked
pairs and three constant pairs pass, including exact 32/64-bit Boolean results,
full right admission and malformed-tail errors. Operand/reference evaluation and
context retirement remain pending; aggregate source counts are unchanged.

[Direct object descriptions](aml/objects/object-descriptions.PORT.md) supply twelve nonbasic
Concatenate labels without evaluating their payloads. The original 115 checked
pairs and three constant pairs covered eleven labels. The method suite also
checks a FieldUnit descriptor in both operand positions. The pinned resolver
adds complete ASCII byte text, decimal Integers, lexical names, references
and the two metadata-only labels.

[Direct arithmetic results](aml/operators/object-maths.PORT.md) admit canonical Integer/String/Buffer
operands before width-normalized mathematics. All 506 checked pairs and three
constant pairs pass, including separate quotient/remainder results and semantic
conversion, divide-by-zero and BCD failures. Target writes, operand/reference
evaluation and opcode retirement remain pending; aggregate counts are unchanged.

[Package Index construction](aml/storage/package-index.PORT.md) validates the advertised member chain and
allocates one fresh RefOf wrapper preserving the selected element's identity.
All 65 complete-store checked pairs, three bounded constant pairs and 19 public
Index observations pass. The [executor](interpreter/execution/PORT.md#saved-index-references)
also evaluates the source and stages the target Store and opcode result together.

[Direct BufferField source writes](aml/storage/buffer-field-store.PORT.md) compose Integer/Buffer/String
admission with atomic backing updates. All 226 complete-store checked pairs,
three representative constant pairs and 116 public Store observations pass.
The public record retains ten width differences and 24 String-source panics;
shared source/backing identity is checked safely in Omega. Target/reference
policy and opcode retirement remain pending; aggregate counts are unchanged.

[Expanded canonical byte Index validation](aml/storage/byte-index.PORT.md) checks the existing byte_storage constructor without adding a second implementation.
All 117 complete-store checked pairs, three bounded constant pairs and 44 actual
public Index observations pass, covering two-slot allocation, failure preservation,
transparent references and fresh field/reference identities. The [method suite](interpreter/execution/PORT.md#saved-index-references)
checks the selected byte after replacing the backing Buffer or String.

[Description-aware Concatenate](aml/operators/object-concat-described.PORT.md) combines these labels with canonical basic-data conversion.
The historical corpus covered 472 checked pairs, three constant pairs and 52 pinned opcode observations.
Integer followed by a described object now concatenates two width-sized Integers.
The second is zero under the standard implicit hexadecimal conversion.
Aggregate source counts are unchanged.

[Pinned object replacement](aml/storage/named-value-store.PORT.md#pinned-object-replacement)
converts a detached byte snapshot into the destination type. Native checks
cover all nine type pairs and failures before publication.

[Atomic named-value Store](aml/storage/named-value-store.PORT.md) admits existing direct Integer/String/Buffer destinations, prepares canonical conversion,
and publishes only after success. All 305 whole-store checked pairs, three constant
pairs and 297 actual public Store observations pass. Destination identity and links
are retained; full-value byte storage is reset or replaced atomically. The bounded
Buffer exclusions remain partial; subsequent executor integration is described
below. These component receipts retain their original scope and source counts.

[Generic method execution](interpreter/execution/generic.PORT.md) transports preloaded Integer/String/Buffer/Package/reference data through methods,
Return, Store and CopyObject using stable ObjectStore IDs and private bindings.
At checkpoint `c4a8b03`, canonical replay passed 55 generic, 79 unchanged integer and 22 unchanged pipeline
pairs, plus 103 boundary pairs and one constant-evaluator pair.
[CopyObject now detaches nested Package data](interpreter/execution/generic.PORT.md#package-copies)
before publishing the target. The native suite matches ACPIExec for writes to
named, Local and reference-argument copies at both AML widths.
[Package Store](interpreter/execution/generic.PORT.md#store-into-a-package)
also detaches observable members, including indexed destinations. A new
Local can take ownership of a private literal or immediate method result
within the existing 64 slots. The named Store expression result follows
the documented destination rule and differs from ACPIExec. ACPI-005 remains
in progress.

[Scalar named Store](aml/storage/named-value-store-scalar.PORT.md) adds current-store destination admission and an inline Integer entry without
a temporary object allocation. All 504 checked pairs and six constant pairs pass,
including the unchanged 305 object-source cases and complete-store failure
preservation. Existing target types and positive Buffer extents are retained.
Generic named-target routing is implemented in the subsequent
[executor integration](interpreter/execution/named-store.PORT.md);
the scalar receipts retain their original scope and source counts are unchanged.

[Named Store executor integration](interpreter/execution/named-store.PORT.md) composes the canonical conversion kernels into Store and arithmetic named targets,
preserving destination types and atomic failure behavior. Named Store expressions
now contribute converted stored data, following ACPI 6.6 §19.6.132. All 255
checked behavior/control pairs pass: 44 bytecode, 30 complete-state bridge, 25
target-dispatch, 55 generic, 79 integer and 22 pipeline pairs. CopyObject and
Local/Arg bindings retain their existing contracts. Broader bytecodes, field
evaluation remain pending; ACPI-005 and aggregate source
anchors stay open.

[Equal-extent named Buffer Store](aml/storage/named-buffer-store.PORT.md) admits Buffer sources when both logical extents match, including zero, self-store
and source padding. All 97 new and 504 retained complete-state behavior/control
pairs pass in the recorded isolated worktree, with 12 public Rust observations.
Those exact production and fixture hashes match the integrated source at
`ea4557d`; this is retained worktree evidence, not a canonical-path rerun.
The subsequent [named Store rules](../../../spec/boot/firmware_compatibility.md#store-into-an-ordinary-named-buffer)
preserve a nonempty target's length and let an empty Buffer adopt a Buffer source's length.
Aggregate source anchors remain pending.

[Zero-length Buffer destination conversion](aml/storage/zero-buffer-store.PORT.md) retains zero extent for Integer and fully admitted String sources. The 86
focused checked behavior/control pairs and six public Rust observations remain
bound to their isolated worktree. Their production and fixture hashes match the
integrated source at `3a74b52`. Storing an empty String now clears a nonempty
Buffer and preserves its length.

[Returned object graph quotas](aml/objects/result-graph.PORT.md) share one object/byte budget across the public Program result, validate nested
backing and preserve reference identity. The recorded isolated worktree passed
49 pure-kernel, 27 Program and three supplemental behavior/control pairs. Result
rejection preserves prior execution effects and exact step/fault diagnostics.
ACPI-006 is complete for the current single-source bounded Program profile;
[the resource audit](pipeline/resource-limits.PORT.md) records limits, evidence
and the distinct low-level engine contract. The combined canonical Store suites
passed all 58 bytecode and 38 complete-state bridge pairs with graph validation
and equal/zero-length Buffer support installed.

[ObjectType execution](interpreter/execution/object-type.PORT.md) inspects names,
Local/Arg bindings and Debug through the canonical metadata helper, including pure Scope
lookup and method noninvocation. Its isolated checkpoint `5bbaf37` passed 53 bytecode
and 12 complete-state decoder pairs, with 37 public Rust observations. [Explicit
ToInteger execution](interpreter/execution/to-integer.PORT.md) converts through the
canonical kernel and replaces the destination type while preserving target binding
rules. Its source-bound checkpoints passed 43 bytecode and 25 complete-state retirement
pairs. General reference constructors, field evaluation and the wider interpreter remain
open; these milestones do not complete ACPI-005.

The [canonical interaction suite](https://github.com/CathedralOS/Cathedral/blob/f44fa2571184605842b40e997c5cc015eda2bc39/tools/ports/acpi/interpreter/component-integration/README.md) passed 14 additional behavior/control pairs at both Integer widths with
normal Field installation, ObjectType and ToInteger combined. It covers type
replacement, Field metadata without region access, Field-target rejection,
Owned Local sources and seeded RefOf/Index argument redirection. Component
receipts retain their original source identities.

[Operation region descriptors](aml/namespace/operation-regions.PORT.md) cover the pinned
space conversion for all 256 inputs and record the source-level boundary
between namespace metadata and live provider dispatch.

## uACPI README examples

The header of the pinned Rust file identifies the source as uACPI commit
`1ca45f3`. Its full revision is `1ca45f34f3364344db0622615fb72a94a17b967a`.
The README contains the corresponding nine named examples. The upstream MIT
notice credits Daniil Tatianin. Cathedral retains it alongside the existing
Rust source licenses. The inventory records SHA-256 hashes of the README,
notice and seven original compiled DSDTs. [Original README](https://github.com/uACPI/uACPI/blob/1ca45f34f3364344db0622615fb72a94a17b967a/README.md) · [MIT notice](../../../../licenses/uacpi/LICENSE) · [Rust adaptations](https://github.com/rust-osdev/acpi/blob/257aa561aa190f1cfe2de5d1a4f0af9d09ff1db5/tests/uacpi_examples.rs)

The five fixtures below use the original revision-1 tables and their 32-bit
Integer width. Four have a MAIN method. The Rust column records explicit MAIN evaluations, including
the reference-rebinding case that upstream excludes from its default run.
The ACPICA column uses acpiexec 20250404.

| Rust example | Cathedral | Pinned Rust | ACPICA |
| --- | --- | --- | --- |
| Expressions within a Package | BadEncoding at AML offset 12 | 0 | AE_SUPPORT |
| Store through a local reference | 0xffffffff | InvalidOperationOnObject (Store, Reference) | 0xffffffff |
| Implicit cast on Store | 0xffffffff | 0 | 0xffffffff |
| Existing String extent | 0 | 0 | 0 |

The [native checks](../../../../tools/checks/acpi/method/fixtures/readme_examples.omg)
also run the same AML at the 64-bit Integer width. The two true comparisons
return 0xffffffffffffffff. The original comparisons alone cannot prove what
the Store wrote. Two controls keep the Store and return its destination.
Cathedral and ACPICA 20250404 give the following results with iASL `-oa`
and DSDT revisions 1 and 2.

| Control | 32-bit Integers | 64-bit Integers |
| --- | --- | --- |
| Store 0x4f4f46 in the named String TEST, then return TEST | `"004F4F46"` | `"00000000004F4F46"` |
| Store 321 in Local1 after it held RefOf(Local0), then return Local1 | 321 | 321 |

The original rebinding method separately checks that Local0 stays 123.
These observations leave the Rust differences above in the comparison record.

The fifth example, `package_outside_of_control_method`, takes a different
entry point. Its 49-byte DSDT stores a Package in Local0 during module
initialization and indexes that local into Debug. The pinned Rust test passed.
Cathedral loaded the table with NoDebugger and reached UnresolvedService when
Debug required a provider. A separate fixture stored the indexed Integer in a
namespace object and returned one from MAIN. ACPIExec 20250404 reported
AE_AML_INTERNAL at Store and AE_AML_UNINITIALIZED_LOCAL at Index in the
original table. Its later successful query for the predefined `_REV` does
not establish that the initializer completed.

Two further README examples distinguish a local's reference from its Integer
referent. In `multilevel_references`, the pinned Rust test returned zero.
Cathedral stopped at offset 29 with UnsupportedValue and ACPICA reported
AE_AML_OPERAND_TYPE at LEqual. Reading through a second explicit DerefOf
made the comparison return zero in both engines. In the module-level
`increment_decrement` example, Cathedral stopped at offset 10 and ACPICA
reported AE_AML_OPERAND_TYPE at Increment. The Rust pin ignores this test.
Incrementing the Integer local directly produced 124 in an authored
module-initialization control. The two original DSDTs are 65 and 46 bytes.
[Native tests](../../../../tools/checks/acpi/method/fixtures/readme_examples.omg) · [ACPI 6.6 DerefOf](https://uefi.org/specs/ACPI/6.6/19_ASL_Reference.html#derefof-dereference-an-object-reference)

The [native fixtures](../../../../tools/checks/acpi/method/fixtures/readme_examples.omg)
cover these seven examples, including the two tests ignored at the Rust pin.
The original Rust execution status and each outcome difference remain in
the [test inventory](test-scenarios.json). The global lock example and the
separate external test suite have independent provenance entries.

A second set of controls checks the values directly. ACPICA 20250404 and the
Linux x86-64 suite on Omega `51901d1fca68` agreed on all 14 results. The
159-byte TermList assembled identically at DSDT revisions 1 and 2.

| Method | Operation | 32-bit result | 64-bit result |
| --- | --- | --- | --- |
| PKG0 | Read the literal Package member 50 | 50 | 50 |
| PKG1 | Change the member to 51 | 51 | 51 |
| CAST | Store 0x5a5958 into a named String | `005A5958` | `00000000005A5958` |
| BIND | Store 0x1234 into Local1 after RefOf(Local0), then read Local1 | 0x1234 | 0x1234 |
| BASE | Repeat the Store and read Local0 | 123 | 123 |
| DREF | Follow two explicit references to a changed Integer | 124 | 124 |
| DECR | Decrement the Integer local directly | 122 | 122 |


## Global Lock test origin

The uACPI source and the Rust adaptation both acquire the Global Lock four
times and release it four times. The Rust adaptation removes the locked
SystemMemory field write and its progress messages. The upstream MIT notice
and the exact source and compiled DSDT hashes are recorded with the test.
[Original ASL](https://github.com/uACPI/uACPI/blob/1ca45f34f3364344db0622615fb72a94a17b967a/tests/test-cases/global-lock.asl) · [Rust adaptation](https://github.com/rust-osdev/acpi/blob/257aa561aa190f1cfe2de5d1a4f0af9d09ff1db5/tests/global_lock.rs) · [MIT notice](../../../../licenses/uacpi/LICENSE)

The pinned Rust test passed with its reentrant host mutex and iASL
20250404. The 193-byte DSDT returns UnresolvedSynchronization when Cathedral
enters serialized MAIN. Clearing only MAIN's serialization flag and repairing
the table checksum reaches Acquire at AML offset 0x4d. After resolving
the predefined mutex, it reports UnresolvedSynchronization at offset 0x53. The pure FACS word transitions have separate
coverage. A live Global Lock needs a granted FACS mapping, atomic exchange,
a thread-aware mutex and firmware notification on release when Pending is set.
[Global Lock adapter requirements](ADAPTER.md#facs-global-lock-exchange)

The [method canary](../../../../tools/checks/acpi/method/synchronization/pinned_global_lock.omg)
retains the 157-byte TermList from that DSDT. At both Integer widths it checks
the request to serialize MAIN at level 0, then the firmware mutex target
and timeout 65535 after clearing the flag. A separate iASL control moves
CHEK into the nonserialized MAIN and uses a private level-zero mutex.
Four acquisitions and four releases return zero. Changing the success
return from zero to two produces eight, so skipping an addition or taking
the failure branch cannot pass. Both controls run twice and restore the
namespace count after each call.

The [pure ownership model](../../../../source/platform/libraries/acpi/tables/fixed/global_lock.omg) adapts the acquisition
count in `src/aml/mod.rs` and the [ordered cases from tests/global_lock.rs](https://github.com/rust-osdev/acpi/blob/257aa561aa190f1cfe2de5d1a4f0af9d09ff1db5/tests/global_lock.rs).
All four original tests passed at the Rust pin. On Linux x86-64 with Omega
`51901d1fca68`, the [operator suite](../../../../tools/checks/acpi/operator/fields/global_lock_sequences.omg)
verified uncontended and nested ownership with simulated FACS words.
It also replayed the two callers' ordered requests, including the failed poll
and a 10,000 ms wait request. This replay does not test concurrent execution.
A failed compare on either acquisition or release returns only a retry decision.

The [threaded handoff](../../../../tools/checks/acpi/lock/main.omg) runs
the pinned A/B schedule in a separate Linux x86-64 process. A acquires
before starting the single resident worker B. The first dispatch completes
only after B observes A holding the word, checks its own zero-timeout poll
and returns the wait plan's 10,000 ms timeout. A checks the word and
releases, then dispatches that timeout back to B. B acquires and releases
on the same OS thread. Each exchange compares the owner tag and all 32
simulated FACS bits together. The coordinator joins B and verifies the
success reply and the original reserved bits. Dispatch completion supplies
the barriers. This exercises neither a wall-clock deadline nor a live FACS.

With Omega `51901d1fca68`, the following check passed 200 consecutive
runs. The process trace confirmed one worker thread. Changing A's release
to use B's owner tag trapped as expected. Omega `7c4e09cba19` refused
synchronization admission at machine 0, tag 152, including on a reduced
worker-pool example with no ACPI calls. Omega `f60505df4a11` also
refused the threaded handoff at machine 0, tag 152.

```sh
omega build --target linux_x86_64 --build-dir "$PWD/build/native-lock" tools/checks/acpi/lock/build.omg
timeout 8 build/native-lock/omega-program
```

The [single-caller simulation](../../../../tools/checks/acpi/method/synchronization/global_lock_execution.omg)
executes the original Rust fixture with both serialization flags intact.
The harness admits MAIN at level 0 and each of four CHEK calls at level
15. Each Acquire stops with timeout 65535 and contributes zero after the
simulated acquisition. The harness verifies depths 1 through 4 and 3
through 0, preservation of the reserved bits and an empty method lock stack.
The simulated FACS path makes two exchanges. The separate
[no-FACS path](ADAPTER.md#facs-global-lock-exchange) from the pinned
[acquisition and release helpers](https://github.com/rust-osdev/acpi/blob/257aa561aa190f1cfe2de5d1a4f0af9d09ff1db5/src/aml/mod.rs#L389)
makes zero. The operator tests reject switching paths during a hold and
check a second caller's poll, timed wait and wrong-owner release.
Each run shares a
256-turn budget. No firmware, scheduler or shared host mutex participates.

The hosted test uses one slot in place of the Rust test's single constant
mutex handle. The [inventory](inventory.json) maps its initialization,
acquire and release operations. It omits the unused mapping, memory,
port, PCI and timing callbacks that the Rust handler leaves unimplemented
or empty. The threaded run still uses a simulated FACS word.

The original returns zero. Changing only CHEK's success result at
TermList offset 58 from zero to two yields eight. ACPIExec 20250404
returns the same results with iASL `-oa`. The two 193-byte DSDTs differ
at byte offsets 9 (checksum) and 94 (result).

The same simulation enters the original serialized CHEK directly at
level 15. With ACPIExec 20250404 on revisions 1 and 2, zero returned zero
without a diagnostic. One and the selected width's Ones returned one
and emitted `Failed to acquire the global lock!`. Cathedral checks every
byte of that 34-byte String in the pending Debug request. With no
debugger, CHEK(1) completes with one and releases its serialized entry.
This tests the failure branch independently of MAIN's infinite timeout.

### Hosted command and response traces

The two pinned handler suites each exercise a byte port read followed by
a word port write. Cathedral's hosted canary checks all ten scenarios.
Exact-command matching compares the read address and the write address and
value. Listed-response matching supplies the byte from the script and
requires a Skip entry for the write. Both report the first extra or wrong
operation and an unfinished sequence. The original case uses ports 2 and 3.
[Trace matcher](../../../../tools/checks/acpi/method/fields/regions/port_trace.omg) · [Ten scenarios](../../../../tools/checks/acpi/method/fields/regions/port_handler_cases.omg)

A separate AML fixture requests a byte at port 2 and a naturally aligned
word Store of 4 at port 4. Two independent method calls expose those requests
through the public Program. At each DSDT width the pinned Rust interpreter's
test handler recorded the same port operations and returned 2 to the read.
The hosted matcher checks these observations without a physical I/O grant.
