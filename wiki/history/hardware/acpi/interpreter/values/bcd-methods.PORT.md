# FromBCD and ToBCD through the method executor

The executor consumes a TermArg and a target for each BCD opcode, converts
within the system DSDT Integer width, and writes the result to the selected
target. A null target permits use as an expression. An invalid digit or an
unrepresentable result reports `BadEncoding` before the destination changes.

At the pinned rust-osdev/acpi revision
`257aa561aa190f1cfe2de5d1a4f0af9d09ff1db5`, the decoder collects a
TermArg and a target. The two retirement functions match only a single
operand. Six valid methods evaluated through a fresh public Rust interpreter
each returned `InternalError` at that match, including the null-target cases.
The source map records Cathedral's primary AML behavior for these two anchors.

## Results

A single iASL 20250404 table contains eight methods. Cathedral and ACPIExec
were each run with 32-bit and 64-bit DSDT revisions.

| Operation | 32-bit result | 64-bit result |
| --- | --- | --- |
| FromBCD of 0x87654321 | 87654321 | 87654321 |
| ToBCD of 87654321 | 0x87654321 | 0x87654321 |
| FromBCD of 0x1234, read back the named target | 1234 | 1234 |
| ToBCD of 1234, read back the local target | 0x1234 | 0x1234 |
| Nested FromBCD and ToBCD of zero | 0 | 0 |
| ToBCD of 9999999999999999 | rejected | 0x9999999999999999 |
| FromBCD of 0x4a | rejected | rejected |
| ToBCD of 100000000 | rejected | 0x100000000 |

ACPIExec reports `AE_AML_NUMERIC_OVERFLOW` for the rejected inputs. The native
suite also calls the methods successively on one live Program and checks the
named destination after each rejected write. [Method cases](../../../../../../tools/checks/acpi/method/operators/bcd_methods.omg)
