# Pinned upstream AML method runs

This hosted Omega canary executes an assembled DSDT or SSDT from standard
input through the public bounded Program. It calls the root method `MAIN`
with zero arguments and expects an Integer failure count. It validates the
table checksum, signature, exact length and 1024-byte TermList limit before
loading it. Fault offsets start at the first byte following the table header.

Use iASL and ACPIExec 20250404 and the ACPI revision pinned in the
[test inventory](../../../source/platform/libraries/acpi/test-scenarios.json).
Set `ACPI_PIN` to that checkout. For example,

```sh
omega --target linux_x86_64 --build-dir build/acpi-upstream tools/acpi-method-canary/upstream/build.omg
iasl -oa -p /tmp/buffer_logic "$ACPI_PIN/tests/buffer_logic.asl"
build/acpi-upstream/omega-program 32 < /tmp/buffer_logic.aml
acpiexec -b 'execute MAIN' /tmp/buffer_logic.aml
```

Supply the system DSDT Integer width, `32` or `64`. A DSDT input must agree
with the selected width. An SSDT uses the width supplied by its caller.
The runner exits with 0 for a zero failure count, 1 for a nonzero count, 2
for an invalid invocation, input table or return type, 3 for a namespace
load failure and 4 for a method execution failure. The interpreter retains
its 1024-turn work budget and its ordinary object and returned-graph limits.

| Upstream ASL | TermList bytes | Width | Cathedral result |
| --- | ---: | ---: | --- |
| `buffer_logic` | 690 | 32 | 0 |
| `to_x` | 592 | 64 | 0 |
| `package_sizeof` | 60 | 32 | 0 |
| `logical_not` | 11 | 32 | 0 |
| `string_logic` | 558 | 32 | Empty at 0x1dd while converting an empty String for LAnd |
| `to_integer` | 502 | 64 | Encoding at 0xa4 for a decimal String with leading whitespace |
| `complex_package` | 205 | 64 | UnresolvedService at 0xca after GPKG returns, when MAIN writes the Package to Debug |
| `fields` | 265 | 32 | UnresolvedRegion at 0xd1 on the first SystemMemory FieldUnit read |

ACPIExec returned zero for each of these inputs using its emulated regions.
Cathedral enforces the ACPI 6.6 prohibition on implicit conversion of a
zero-length String to Integer. Its explicit ToInteger path selects the
documented strict decimal/hex parsing profile. The submitted DSDT or SSDT
cannot grant access to a memory or I/O region.
[Implicit conversion](../../../source/platform/libraries/acpi/interpreter/implicit-integer.PORT.md) ·
[Explicit conversion](../../../source/platform/libraries/acpi/interpreter/string_numbers.PORT.md)

The nested Package in `complex_package` now completes with its original
Local-sized VarPackage and Buffer initializers. In a separate control, four
Noops replace only `Store(Local0, Debug)` starting at offset 0xc6. MAIN then
returns zero. The unmodified table retains its Debug service boundary.
[Nested-size and rollback checks](../nested_sizes.omg)

The pinned `package_sizeof` regression has its own
[reference-expression fixture](../size_references.omg). The remaining ASL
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

### Embedded String Store examples

The runner also executed two original `const ASL` tables from
`tests/uacpi_examples.rs` at the same pin, each with a 32-bit DSDT.
In `implicit_case_semantics`, storing an Integer to a named String made
MAIN return 0xFFFFFFFF in both Cathedral and ACPIExec. In
`buffer_size_mutability`, two String stores grew their destinations and
both engines returned zero. These are engine observations. The inventory
retains the Rust test status and the external source-origin review.
