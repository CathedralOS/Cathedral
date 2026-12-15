# AML method execution

## Bounded dispatch

ACPI-005 is **tested** within the [Program limits](../../pipeline/resource-limits.PORT.md).
The [engine](../../../../../../source/platform/libraries/acpi/interpreter/execution/engine.omg) adapts the pin's
[do_execute_method](https://github.com/rust-osdev/acpi/blob/257aa561aa190f1cfe2de5d1a4f0af9d09ff1db5/src/aml/mod.rs#L457-L1829).
One turn decodes a term or target, retires an operation, or completes
a block or frame. The [decoder](../../../../../../source/platform/libraries/acpi/interpreter/execution/decode_execution.omg) handles literal
and computed values, declarations and named invocation. [Operand roles](../../../../../../source/platform/libraries/acpi/interpreter/execution/operators/operator_specs.omg)
select the next argument. [Retirement](../../../../../../source/platform/libraries/acpi/interpreter/execution/frames/retire.omg) delivers values to the
enclosing operation, redirects control or leaves explicit work for a caller.
The same turn limit covers nested calls. [Program](../../../../../../source/platform/libraries/acpi/pipeline/program.omg)
also checks the returned graph.

The [wire sweep](../../../../../../tools/checks/acpi/loader/names/wire_tokens.omg)
checks all 256 byte values alone and after 0x5b and 0x92.
The [operation sweep](../../../../../../tools/checks/acpi/method/operators/control/operation_shapes.omg)
checks fixed arities across the three code ranges and decodes one turn
for each of the 64 fixed operations at both Integer widths. It verifies
the original opcode position, next cursor, input and destination counts
and Fatal's two immediate operands. A zero in this test table means
the code has no fixed layout in operator_specs. Named calls, ObjectType,
declarations and sized objects have separate dispatch paths. Semantic
tests in the [method suite](../../../../../../tools/checks/acpi/method/main.omg)
continue past this first turn.

## Historical baselines

The generic execution baseline at `c4a8b03` is described by [generic execution](generic.PORT.md).
It passes ObjectStore through the pipeline and transports canonical data using
Operand/Binding metadata. The original integer contract and verification below
are retained as historical milestone documentation; their integer-only API,
allocation limits and old receipt hashes do not describe the current executor.
The [archived checkpoint](https://github.com/CathedralOS/Cathedral/tree/f44fa2571184605842b40e997c5cc015eda2bc39/tools/ports/acpi/interpreter/generic-execution)
preserves the earlier inputs and receipts.

## Method and table frames

[Native frame checks](../../../../../../tools/checks/acpi/method/fixtures/frame_contracts.omg)
exercise the bounded adaptation of [MethodContext and Block](https://github.com/rust-osdev/acpi/blob/257aa561aa190f1cfe2de5d1a4f0af9d09ff1db5/src/aml/mod.rs#L2862-L3085).
The complete [inventory](../../inventory.json) tracks this work separately
from the historical integer-only snapshot below.

Both paths [initialize the current span](../../../../../../source/platform/libraries/acpi/interpreter/execution/frames/frames.omg) in a fresh frame.
The [module loader](../../../../../../source/platform/libraries/acpi/pipeline/initialization/module_initialization.omg) keeps scope and
locals between statements. A table statement cannot request method declaration
semantics. Method entry checks the retained declaration, span and arity before
binding arguments. AML encodes Arg0 through Arg6 and Local0 through Local7.
The pin allocates an extra argument slot with no corresponding opcode.
An object argument retains its ID. Inline integers use the active AML width.

The [executor](../../../../../../source/platform/libraries/acpi/interpreter/execution/engine.omg) borrows the same source across blocks. The
program counter and exclusive end use absolute byte offsets. A saved
[control block](../../../../../../source/platform/libraries/acpi/interpreter/execution/frames/control.omg) holds the enclosing limit and where to resume.
Finishing a scope restores its parent, a true If skips its Else, and a
While returns to its predicate. Package and VarPackage keep their own
[constructor state](../../../../../../source/platform/libraries/acpi/interpreter/execution/packages/package_literals.omg) while evaluating size expressions.

The [operation stack](../../../../../../source/platform/libraries/acpi/interpreter/execution/operands/operands.omg) accepts values followed by up to two
targets. A standalone result has no consumer. A contribution in the wrong
position returns InvalidState and leaves the operation intact. The tests
check the eighth block and sixteenth operation, then reject the next push
without losing the current continuation. The Rust `retire_op` trace is
omitted. The engine still pops completed operations and dispatches them
to [execution](../../../../../../source/platform/libraries/acpi/interpreter/execution/frames/retire.omg) or method invocation.

### Pending operations

The stack records the cursor before advancing past the opcode. On a
failed AML retirement the [method result](../../../../../../source/platform/libraries/acpi/interpreter/execution/engine.omg) keeps both the
current cursor and the [opcode, start and source unit](../../../../../../source/platform/libraries/acpi/interpreter/execution/execution_model.omg).
Offsets index the retained AML snapshot. A decoder failure, a synthetic
call or Package size operation, and a turn limit carry no such opcode.
As in the pin's Operation and AmlError, this separates an operation
from the reason it failed. Cathedral groups some object type failures
as UnsupportedValue and reports routing and resource faults separately.

In the [nested Divide test](../../../../../../tools/checks/acpi/method/operators/control/operation_faults.omg),
ACPIExec 20250404 reports opcode 0x78 at offset 3 inside FAIL.
At both integer widths this is byte 16 of the TermList, with the cursor
at byte 25 before the outer Add target. After GOOD sets the divisor
to one, both evaluators return 18.

The [operation constructor](../../../../../../source/platform/libraries/acpi/interpreter/execution/operands/operands.omg) starts each opcode with empty
value and target slots. [Fixed arities](../../../../../../source/platform/libraries/acpi/interpreter/execution/operators/operator_specs.omg) describe the
arguments still to decode. An internal method call records its identity,
flags and span separately so all seven arguments fit. A branch or sized
object records the source window and enclosing end. For Fatal, the
[decoder](../../../../../../source/platform/libraries/acpi/interpreter/execution/decode_execution.omg) admits a ByteData and DWordData before
its final TermArg. The native check stops before retirement. It checks
truncation, little-endian order and a clean Divide in the same stack slot.

Packages use [constructor state](../../../../../../source/platform/libraries/acpi/interpreter/execution/packages/package_literals.omg) and
[size expressions](../../../../../../source/platform/libraries/acpi/interpreter/execution/packages/package_size_terms.omg). Their members consume the
object budget independently of the seven method arguments. Names in
declarations can be reread from checked offsets in the retained unit.
These choices adapt the pin's four OpInFlight constructors. Resolution
of individual operand roles is tracked separately.

iASL 20250404 with `-oa` produced the following 82-byte TermList after
header removal. ACPIExec 20250404 and the native method tests at both
widths return 0x35 for MAIN and 3 for PSIZ.

```asl
DefinitionBlock ("", "DSDT", 2, "CTHDRL", "OPERANDS", 1) {
    Method (SEVN, 7) {
        If (LEqual (Arg0, Zero)) {
            Return (Add (Arg1, Add (Arg2, Add (Arg3, Add (Arg4, Add (Arg5, Arg6))))))
        }
        Return (Ones)
    }
    Method (MAIN, 0) {
        Return (Add (0x20, SEVN (Zero, One, 2, 3, 4, 5, 6)))
    }
    Method (PSIZ, 0) {
        Local0 = 3
        Local1 = Package (Local0) { 0x22, 0x33 }
        Return (SizeOf (Local1))
    }
}
```

## Historical integer milestone: scope and status

`cathedral-acpi-execution` executes a bounded integer subset of real AML method
bytes using the sibling parser's retained `Span`, `Path`, `Namespace`, `Value`
and stable object IDs. It depends on `cathedral-acpi-aml` and the previously
verified `cathedral-acpi-interpreter` integer helpers. No production build imports
this package. This is a partial ACPI-005 milestone; packages, generic references,
fields and complete value semantics remain pending. It does not complete ACPI-006.

The public entry is `engine::run_method(input, length, unit, space, definitions, method_path,
arguments, count, size, budget)`. Input is a borrowed initialized `[u8;1024]`, with
an explicit logical length and retained unit identity. The caller supplies a
constructed namespace and retained method-definition observations, and selects
32/64-bit integer width from the definition block revision. No physical pointer or table mapping is accepted. Every method
span must belong to that unit and lie inside its initialized bytes. Multi-unit
source ownership/dispatch remains pending.

`definitions` is a borrowed `[MethodDefinition;64]` indexed by stable object ID.
The shared observation type now lives in `aml::model`.
Each present observation records that ID, original absolute method-name path
(the initial execution scope), flags and retained source span. The caller must capture it when declaring the
method and retain it independently of subsequent names/aliases/rebinding. The
executor checks ID, flags and the complete live Method span against it, validates
the scope/span, and uses its scope for initial and nested calls. Missing or
mismatched observations return MethodDefinition. Current entry paths and alias
flags never establish definition scope. These are inert caller-supplied semantic
observations, not unforgeable provenance or authority tokens. The
[single-source pipeline](../../pipeline/PORT.md) now captures them at declaration
and retains its own initialized source snapshot; the low-level entry still
requires caller-retained source and observations.
A caller that supplies fabricated definition observations is outside this API
contract; the executor cannot reconstruct historical scope from a bare namespace.

## Pin and licensing

Derivative translation of `rust-osdev/acpi` 6.1.1 at
`257aa561aa190f1cfe2de5d1a4f0af9d09ff1db5`; original copyright 2018 Isaac Woods,
modified under `MIT OR Apache-2.0`. The parent [fixture/license audit](../../PORT.md#pin-licensing-and-exceptions),
[retained licenses](../../../../../../licenses/rust-osdev/acpi) and
[root notice](../../../../../../THIRD_PARTY_NOTICES.md) were reviewed before copying.
Only crate-owned ordinary ASL tests and audited source are used. No firmware dump,
external uACPI/global-lock sample or unpinned corpus is copied.

[Inventory](inventory.json) snapshots every lexical anchor and pinned file hash
for `src/aml/mod.rs`, `object.rs` and `namespace.rs`. Generic upstream functions
remain pending when this package implements only integer/control suboperations.
No omission erases later interpreter work. The distinct helper/parser inventories
retain their own completed anchors; this narrow inventory does not override them.

## Source and behavior map

| Pinned concept | Omega implementation | Actual scope |
| --- | --- | --- |
| `MethodContext`, `new_from_method`, method invocation | `frames.omg`, `engine.omg`, `runtime_model.omg` | Seven argument/eight local slots, checked span/arity, nested integer calls, explicit return/fallthrough. |
| `OpInFlight`, `Argument`, operand contribution | `execution_model.omg`, `operands.omg`, `decode_execution.omg` | Finite expression stack, integer operands, up to two targets; generic operand/value forms pending. |
| `Block`, `BlockKind`, executor control arms | `control.omg`, `retire.omg` | If/Else, While, Break, Continue, Return, Noop. No table/scope/package declaration execution. |
| `ResolveBehaviour`, namespace lookup | `execution_names.omg`, parser APIs | Integer reads and existing name targets; lexical parent search and aliases. Generic references and declaration binding pending. |
| `do_binary_maths`, `do_unary_maths`, `do_logical_op`, BCD | `operator_specs.omg`, `retire.omg`, integer helper dependency | Actual integer op retirement and target writes, including Divide's two results. Generic Object conversions/comparisons pending. |
| `do_store`, `do_copy_object` | `targets.omg` | Integer/Uninitialized local/argument/existing named targets. Store mutates the existing ID and preserves object linkage; no insert/rebind. Other object/reference behavior pending. |

The decoder accepts Zero/One/Ones and byte/word/dword/qword constants, integer
name/argument/local values, method calls, Add/Subtract/Multiply/Divide/Mod,
shifts, bitwise operations, bit searches, logical/comparison operations,
Increment/Decrement, FromBCD/ToBCD, Store/CopyObject and the controls above.
Unsupported encodings return an explicit result; there is no successful stub.
`Revision`, conversion bytecodes, RefOf/DerefOf/Index, package/string/buffer
execution and fields remain unsupported even where separate pure helpers exist.

Primary references: [ACPI 6.6 AML grammar](https://uefi.org/specs/ACPI/6.6/20_AML_Specification.html)
and [ASL operator definitions](https://uefi.org/specs/ACPI/6.6/19_ASL_Reference.html).
These define encoding and behavior, not ABI or grant authority.

## Profile, effects and deviations

The supplementary [public Rust interpreter probe](https://github.com/CathedralOS/Cathedral/blob/f44fa2571184605842b40e997c5cc015eda2bc39/tools/ports/acpi/aml-public-execution/README.md)
loads synthetic AML and calls the pinned public evaluator for 49 finite fixture
cases. Twenty-four agree on successful values and requested namespace effects;
the remaining records retain corresponding errors and documented differences.
Thirty cases have explicit exclusions for host services, nontermination, direct
storage edits or Cathedral caller limits. All completed observations make zero
device/time/synchronization callbacks. This is separate host Rust evidence,
without Omega native or firmware execution.

- Input capacity is 1024 initialized bytes; namespace capacity is 32 entries and
  64 objects inherited from the parser. This executor never grows/rebinds either.
- At most four active method frames, sixteen pending expressions and eight
  control blocks per frame. Caller fuel is 0–1024 execution turns shared by all
  calls/loops. Each active dispatch turn consumes one; bounded parsing/lookup
  work inside it is not charged as separate turns. Zero fuel returns WorkLimit;
  a request over the supported cap returns Capacity. Depth has its own outcome.
- Arguments are integer values; locals and unused arguments begin Uninitialized.
  Method fallthrough returns an uninitialized slot. A void call as a statement
  is permitted; using its result as an operand rejects. The pin internally has
  eight argument slots; this profile exposes the seven AML argument slots.
- Calls retain their source span and flags and require a matching definition
  observation for the original scope, including calls through aliases or names
  rebound with `namespace::bind`. An observation survives original-name removal
  or replacement because it belongs to the stable object ID. A directly
  method-private Serialized declaration participates in the invocation's
  synchronization stack. Shared Serialized methods require an OS provider.
  Returning or failing retires the invocation's temporary name bindings.
- Frame span comparisons stage start/end/unit as typed scalar locals. A direct
  record-field ordering with a `u64::MAX` start produced the wrong rejection in
  the pinned evaluator; the canonical maximum-start/end cases guard this source
  form. No Omega source is changed. See the [related minimal comparison probe](https://github.com/CathedralOS/Cathedral/blob/f44fa2571184605842b40e997c5cc015eda2bc39/tools/ports/acpi/aml/fields/reproduce-field-comparison.py).
- Integer width, wrapping, bitwise Not, bit positions, shift/BCD failures follow
  the documented helper profile and primary corrections. Divide parses/stores
  remainder first, quotient second, following AML grammar; the pin assigns these
  targets in the opposite order. Integer CopyObject remains a narrow value copy.
  The public pin also returns InternalError for the valid unary/BCD fixture
  encodings because retirement extracts fewer arguments than dispatch collects;
  the bounded executor follows the complete AML operand/target forms.
- Existing aliases keep identity across Store. No object is reallocated. Slot
  writes preserve `Object.has_next/next`; arbitrary shared references and object
  type replacement are future work. Null targets discard arithmetic results;
  Store/CopyObject/Increment require a real target.
- A frame caches at most sixteen immutable byte offsets to resolved entry/object
  IDs. Hits recheck namespace/entry/object bounds and identity. Values are always
  reread. This is valid because bytes/scope and namespace bindings cannot change
  in this profile; a future declaration/rebinding executor must invalidate it.
- Namespace writes are **not transactional**. Earlier successful stores remain
  after a later error or fuel exhaustion. Fault offset is the current dispatch
  cursor, not a promise of the exact offending source token.
- If validates the adjacent Else envelope before selecting a branch. Truncated,
  malformed or out-of-scope controls reject. This bounded profile is not a full
  AML compatibility/error-code specification.

## Service boundary and integration

OperationRegion values produce UnresolvedRegion when consumed. Shared Serialized
calls produce UnresolvedSynchronization. Stall and Sleep evaluate an Integer delay before requesting the timing
service. Fatal reads its raw ByteData type and little-endian DWordData code,
then evaluates its Integer TermArg before returning UnresolvedService. A method
call in that argument may change the namespace. Invalid and truncated operands
report their own errors. The 88-byte iASL DSDT supplies type 0x82, code
0x34567890 and argument 0xabcd. A recording handler on the pinned Rust
interpreter observed all three values and one call to the argument method.
Cathedral verifies the decode, the same method count and the service boundary
at both integer widths. Module initialization rolls back on the service fault.

Live timing, fatal notification and shutdown require a host adapter. Grants
for field access, mapping, PCI configuration and firmware invocation have
separate bounds and lifetime requirements. [Adapter specification](../../ADAPTER.md)

## Test translation and verification

The fixtures hand-encode AML using the primary grammar. They execute actual Omega
bodies, not a Python behavioral model. Existing namespaces/method spans are seeded
using the parser's public data model. This verifies that representation seam but
is not yet a loader-to-executor pipeline test, an iASL compilation or an external
interpreter differential test.

`logical_not.asl` supplies its complete MAIN body. `method.asl` supplies FOO and
its invocation/store; synthetic MAIN wraps the top-level tail. `incdec.asl` and
all four `while.asl` statement scenarios seed their Name declarations and execute
statements inside a synthetic method. Added return/read assertions inspect results.
They are translated scenarios, not execution of complete ASL definition blocks.
Case metadata distinguishes those from original malformed/boundary scenarios.

**Historical constant-evaluator stage passed:** `check_frame_const.py` proves valid
observed method admission and rejection of a `u64::MAX` start through the real
`observed_frame`/`new_frame` bodies. Changing the expected rejection inside the
body produces `TEST_RESULT == 1` and the required failing contract. Compiler:
clean Omega `eaa7993a23623cd8fabf45350340479c5c9c7879`, binary SHA-256
`2ac9ce5859896c4689ed54ac55f79dd211050a530fe03e3d475cc543b9b523c4`.
The separate whole-bytecode const runner is optional; its earlier Return/Add and
While successes preceded the definition-observation refinement and are not a
fresh const proof of the final executor.

**Historical checked-interpreter stage passed:** all 79 scenarios and 79 changed-body
controls pass on the fixed source, including both maximum span offsets,
cross-scope method aliases, original-name replacement/removal, a non-alias `bind`
entry and missing definition observations. The complete retained-package run took
280.577 seconds after the shared declaration-observation type move. The largest observed evaluator usage was 71,787 units;
every run reports zero filesystem operation attempts.
[Retained evidence](https://github.com/CathedralOS/Cathedral/blob/f44fa2571184605842b40e997c5cc015eda2bc39/tools/ports/acpi/interpreter/execution/verification.json)
binds the historical source/fixture hashes, all selected machine outcomes, the dependency
lock and exact runner identity. `verify_record.py` verifies this correspondence.

The Cathedral test harness uses the pinned manager's source inspection pipeline
and `checked_interpreter::interpret_entry` on the retained checked bodies. Its
separate 10,000,000 evaluator-step ceiling is test machinery; the AML executor's
caller fuel remains unchanged. This is a distinct stage from constant requires
proofs and native execution. Rust harness SHA-256:
`e6d0aee6b4dddbbf34a60cffbe8f158643cc5c4d100f9e20f0481f75f52890be`, built with
`rustc 1.100.0-nightly (a69a63265 2026-09-03)` from the clean Omega revision above.
The retained Cargo lock reproduces its dependency selection offline.

Omega native ABI/artifacts, iASL/external interpreter comparison, firmware/hardware
and production integration are not run. Full generic values/references, packages,
fields, conversions and dynamic namespace behavior,
multi-unit source lifetime management and external service policy remain pending.

## AML execution without a kernel debugger

A host can explicitly select `NoDebugger` during table preparation. A write to
Debug then discards the destination after evaluating its source. This applies
to Store and to output targets such as both destinations of Divide. BreakPoint
advances as a Noop. ObjectType(Debug) still returns 16. Reading a FieldUnit to
produce a Debug value still requires the region service. RefOf and CopyObject
retain their target grammars. The existing preparation entry point keeps
`RequireService` for callers that have not specified the debugger state.
[ACPI 6.6 Debug](https://uefi.org/specs/ACPI/6.6/19_ASL_Reference.html#debug-debugger-output)
and [BreakPoint](https://uefi.org/specs/ACPI/6.6/19_ASL_Reference.html#breakpoint-execution-break-point)

The hosted upstream runner selects `NoDebugger`. The unmodified
`complex_package.asl` now returns zero, including its final write of the
eight-level package to Debug. The other 27 outcomes in the original MAIN
suite agree with their earlier observations. A separate DSDT checks an argument
side effect, a package write, Divide, ToInteger, ObjectType and the region
boundary. A second table executes Store and BreakPoint during module loading.
[Executable fixtures](../../../../../../tools/checks/acpi/method/operators/control/debug_output.omg)

## Event signals and waits

Each Event object owns a 64-bit pending-signal count in the Program.
Aliases and references share the same counter. Signal adds one and Reset clears
all pending signals. Wait evaluates its timeout, then consumes one available
signal and returns zero. A zero timeout on an empty event returns Ones in the
current integer width. A positive or indefinite wait on an empty event
requires the scheduler and returns UnresolvedService. Signal reports Capacity
if the counter is full. Method-local events have invocation lifetime.

When a wait needs the scheduler, the request includes the primary name of
the Event and its effective timeout. Aliases and references identify the
same Event. A method-local name survives in the report after the method
namespace retires. Timeouts from 1 through 65,534 specify milliseconds.
Values of 65,535 and above wait indefinitely after conversion to the DSDT
Integer width. For example, 0x100000001 requests one millisecond with
32-bit Integers and an indefinite wait with 64-bit Integers.

The public runner passed 156 checks across both widths and three table
arrangements, including nested Load rollback, polling and invalid operands.
With the original Rust interpreter at the pin, a 65,534 ms wait timed out
after 6,554 simulated 10 ms sleeps. Values at and above the cutoff still
acquired the signal posted by the handler on its 6,600th sleep. ACPICA
agreed on both the immediately available signal and the empty poll.
[ACPI 6.6 Wait](https://uefi.org/specs/ACPI/6.6/19_ASL_Reference.html#wait-wait-for-a-synchronization-event)

A 280-byte iASL table covers paired signals, alias reset, polling, timeout
method effects and method-local events. The pinned Rust interpreter agrees
on repeated signals and acquiring a signaled event with a positive timeout.
It skips the acquisition attempt for a zero timeout. Cathedral and ACPICA
consume an available signal in that case as specified in ACPI 6.6 §19.6.149.
The pinned interpreter also accepts a local reference from RefOf, where ACPICA
reports AE_AML_OPERAND_TYPE. The hosted method canary checks both integer
widths, including counter saturation, type rejection and cleanup.

## Notify operand evaluation

Notify resolves its SuperName without invoking a method or accessing a field.
Its value is an Integer TermArg. The receiver can be a Device, Processor or
ThermalZone. In the 173-byte iASL fixture, ACPICA reports three notifications
with value 0x80 and the value method runs three times. Cathedral reaches the
host service boundary on the same three receivers. An alias identifies the
original device. A missing name, incorrect receiver type and noninteger value
have distinct outcomes. Module initialization discards its staged namespace
on a service fault. Host notification delivery requires an adapter.

## Load source and destination

DefLoad decodes a source NameString and a destination Target. It resolves a
named buffer or region identity without invoking a named method. An Index
destination can evaluate a method while selecting its element. A SystemMemory
OperationRegion or a region field requires the granted region reader. A whole
region in a different address space is rejected. A buffer requests installation
into the running Program. Before device initialization, a width-initialized
Program publishes the verified table and writes Ones to the destination.

The 267-byte DSDT contains a 43-byte SSDT. ACPICA loads the SSDT from the
buffer alias, defines XVAL with value 42 and sets the result to Ones. Its
indexed-destination variant updates the second package element and calls the
index method once. The pinned Rust interpreter reports an internal argument
type error on the simple Load. Cathedral distinguishes a missing service from a
missing region and tests the target selection, side effects, source grammar and
type checks at both integer widths. The same program can also install
caller-supplied tables through [secondary definition blocks](../../pipeline/PORT.md#loading-secondary-definition-blocks).

A Buffer operand to Load is checked against the SSDT signature, header
length and checksum before requesting installation. Truncated tables
report Truncated and malformed headers report BadEncoding. ACPICA rejects
the checksum and overlong declarations, and accepts a DSDT signature in
the same Buffer. Cathedral requires an SSDT under ACPI 6.6 §19.6.77.
An initialized Program can install a supplied Buffer through
[append_buffer](../../pipeline/PORT.md#loading-a-definition-block-from-an-aml-buffer).

## Method-private mutexes

Acquire and Release resolve their SuperName to a mutex identity. Acquire
reads the timeout as two little-endian bytes. The interpreter can acquire
a mutex declared directly under an active method because its synchronous
invocation exclusively owns that declaration. A child method can reenter
the same mutex through an argument. Shared table mutexes require the
synchronization provider.

The invocation tracks up to 64 acquisitions across all active frames.
It permits recursive acquisition, enforces nondecreasing sync levels and
requires reverse release order, including for equal-level mutexes.
A successful private Acquire returns Integer zero. An unowned release,
an ordering violation or a method exiting with one of its private mutexes
held reports InvalidState. A fault or work limit discards the invocation's
ownership records. The existing limits on turns, names and objects still
apply. [Private mutex fixture](../../../../../../tools/checks/acpi/method/synchronization/private_mutexes.omg)

ACPICA and Cathedral return zero from the original 329-byte DSDT through
an alias and a nested call. ACPICA rejects unowned release and descending
acquisition. It permits release out of order at the same level and cleans
up a mutex held at exit. Cathedral follows the reverse-order and release
requirements of ACPI 6.6 §§19.6.89 and 19.6.117. The pinned Rust interpreter
passes timeouts 0, 41983 and 65535 to the recording handler and releases
the same handles. It contributes no integer result from Acquire, so the
method's addition fails with an Uninitialized operand.

## Shared mutex requests

Explicit AML Acquire and Release on a shared mutex return
`UnresolvedSynchronization`. The returned request identifies the operation,
the mutex's primary absolute name when available and its four-bit SyncLevel.
An alias selects the same receiver. The predefined firmware Global Lock
has a distinct target, including when referenced through an alias. Acquire
preserves its two-byte WordData timeout, including zero for a poll and
65535 for an indefinite wait. Release carries only the target.

The interpreter captures these values before a failed method or table load
discards its namespace. A consumer can inspect the pending operation without
acquiring a lock or retaining an object index into that namespace.
[Public reporting](../../../../../tools/checks/acpi/method-upstream.md#timing-and-fatal-service-requests) · [Mutex assertions](../../../../../../tools/checks/acpi/method/synchronization/private_mutexes.omg)

## Method-private Serialized calls

A Serialized method declared directly under its executing owner has one
synchronous caller chain. On entry the interpreter verifies the method's
canonical declaration, span, arguments and flags, then acquires its object ID
at the SyncLevel in the upper four flag bits. Entry shares the ordering and
64-acquisition limit with private Mutex objects. Returning releases the
implicit acquisition. Recursive calls retain the outer acquisition. An order
violation reports InvalidState, and a failed invocation discards its stack.
Table-defined methods and declarations placed outside the owner's private
scope require the synchronization provider.

The 377-byte DSDT exercises sequential, nested, recursive and equal-level
calls, failure cleanup, and both directions of interaction with Acquire.
ACPICA 20250404 returned 3, 42, 2 and 9 for GOOD, NEST, RECU and EQLV.
It rejected all three descending-level cases with AE_AML_MUTEX_ORDER.
The pinned Rust interpreter returned 4 for GOOD, reported a Reference
operand for RECU, and admitted the descending-level calls. Its recording
handler observed the explicit Acquire and Release operations.
[Native regression](../../../../../../tools/checks/acpi/method/synchronization/private_serialized_methods.omg)

## Computed result targets

Concatenate, ConcatenateResTemplate, Mid, ToBuffer, ToDecimalString,
ToHexString, ToInteger and ToString can write to an Index expression.
A package slot takes the result value and type. A byte destination receives
the low byte of an Integer or the first byte of a String or Buffer. The
parent expression receives the full result. Destination selection runs once.
Byte and String result allocation, assignment and parent contribution use
the same staged store as simple destinations.

A 452-byte iASL DSDT exercises all eight operators, a computed index with
an observable counter, an out-of-range package slot, and a Mid expression
whose two-byte result writes one byte to a Buffer. The 32-bit and 64-bit
Cathedral and ACPICA runs agree. The pinned Rust interpreter rejects these
computed stores with StoreToInvalidReferenceType.
[Native method fixtures](../../../../../../tools/checks/acpi/method/objects/references/indexed_results.omg)

Index and CondRefOf can also use a package element as their reference
destination. Replacing the original value is visible through the stored
reference on a later call. With a missing CondRefOf source the index
expression still executes once and the existing destination survives.
ACPICA and Cathedral agree on the values 7 and 17, the counter increment,
and the errors for byte destinations and out-of-range package slots. The
pinned Rust evaluator reports StoreToInvalidReferenceType for both stores.
[Reference target fixture](../../../../../../tools/checks/acpi/method/objects/references/indexed_references.omg)

### Operand roles and RefOf destinations

[OperandRole](../../../../../../source/platform/libraries/acpi/interpreter/execution/operators/operator_specs.omg) adapts ResolveBehaviour and
[the operand selection rule](https://github.com/rust-osdev/acpi/blob/257aa561aa190f1cfe2de5d1a4f0af9d09ff1db5/src/aml/mod.rs#L2996)
to the bounded operation stack. Decode distinguishes values, SimpleName,
SuperName, the conditional source of CondRefOf and optional targets. Match
comparison bytes and the Load NameString have separate roles. The bounded
[Package parser](../../../../../../source/platform/libraries/acpi/interpreter/execution/packages/package_literals.omg) consumes member lists directly.

When an output accepts RefOf, [retirement](../../../../../../source/platform/libraries/acpi/interpreter/execution/operands/reference_of.omg) passes the
resolved location to its parent. A Local or Arg stays a frame binding.
In a value position RefOf still produces a reference. Increment and
Decrement reject the explicit reference as an unsupported operand.
CopyObject still requires a SimpleName.

The 223-byte [REFTARG TermList](../../../../../../tools/checks/acpi/method/objects/references/reference_destinations.omg)
was compiled by iASL 20250404 with optimizations off. At both widths
ACPIExec and the native suite returned 0x22 through an alias, 0x23 from
the Add case, 23 decimal combining the Divide results, 0x42 and 0x55
through Local0 and Arg0, and 0xba through a byte field. The following
DerefOf read the saved remainder of 2. Increment failed with
AE_AML_OPERAND_TYPE in ACPICA and UnsupportedValue in Cathedral.

### Saved Index references

The bounded [Index executor](../../../../../../source/platform/libraries/acpi/interpreter/execution/operators/index_execution.omg) adapts `do_index` from
`src/aml/mod.rs` at rust-osdev/acpi `257aa561`. Position conversion uses the
DSDT Integer width. The executor stages the reference, destination write
and result before publishing any of them. It retains a distinct Index kind
for package targets, where the Rust pin also uses RefOf.

A 186-byte TermList saves the result in Local0 before updating the source.
At both DSDT revisions, ACPICA 20250404 and the native Linux x86-64 suite
on Omega `51901d1fca68` gave the following results in order.

| Method | Observation | Result |
| --- | --- | --- |
| BUFF | Read the saved byte after replacing a three-byte Buffer | `0x55` |
| STRG | Read the saved character after changing `abc` to `xyz` | `0x79` |
| PACK | Read the saved member after writing through a second Index | `0x77` |
| FROM | Overwrite Local0 and read the original Buffer's last byte | `0x66` |
| LAST | Read String position 2 | `0x7a` |
| PAST | Read String position 3 | Cathedral `Bounds` with no result, ACPICA `AE_AML_STRING_LIMIT` |

### Store through a saved reference

`Store (Value, DerefOf (Index (Package, Position)))` evaluates Position
once. The [decoder](../../../../../../source/platform/libraries/acpi/interpreter/execution/decode_execution.omg) accepts DerefOf at the Store
destination. [DerefOf](../../../../../../source/platform/libraries/acpi/interpreter/execution/operands/dereference.omg) selects a location only when the
result is itself a RefOf or Index reference. An ordinary element cannot
become a write target just because it has an object ID. A surviving
namespace binding uses normal named conversion. Private cells and package
elements allow type replacement. An indexed Buffer byte takes the low byte.

The [native fixture](../../../../../../tools/checks/acpi/method/objects/references/indexed_references.omg)
uses a 389-byte TermList assembled by iASL 20250404 with `-oa`. Revisions
1 and 2 have identical AML after header removal. For the methods below,
ACPIExec 20250404 and Cathedral returned the following results.

| Method | Result |
| --- | --- |
| MAIN | DATA becomes 0x55 |
| BYTE | BUFF[1] becomes 0x34 |
| PACK | DEST[1] becomes 0x78 |
| CONV | DATA converts the String to Integer 0x2a |
| PRIV | Local0 becomes a String, type 2 |
| CNT0 | The index method ran once |
| BAD0 | Rejected scalar destination, InvalidTarget in Cathedral |
| COND and TEST | ACPICA reports AE_AML_OPERAND_TYPE. Cathedral rejects the source earlier with BadEncoding |
| PAST | AE_AML_PACKAGE_LIMIT in ACPICA, Bounds in Cathedral |
| READ | PKG0[1] remains 0x22 |

```asl
DefinitionBlock ("", "DSDT", 2, "CTHDRL", "REFELEM", 1) {
    Name (PKG0, Package (2) { 0x11, 0x22 })
    Name (DATA, 0x11)
    Method (MAIN, 0) {
        Store (RefOf (DATA), Index (PKG0, Zero))
        Store (0x55, DerefOf (Index (PKG0, Zero)))
        Return (DATA)
    }
    Method (COND, 0) {
        Store (RefOf (DATA), Index (PKG0, Zero))
        If (CondRefOf (DerefOf (Index (PKG0, Zero)), Local0)) {
            Return (DerefOf (Local0))
        }
        Return (Zero)
    }
    Method (TEST, 0) {
        Store (RefOf (DATA), Index (PKG0, Zero))
        Local0 = RefOf (DerefOf (Index (PKG0, Zero)))
        Return (DerefOf (Local0))
    }
    Name (BUFF, Buffer (2) { 0x11, 0x22 })
    Name (CNT0, Zero)
    Method (NEXT, 0) {
        Increment (CNT0)
        Return (Zero)
    }
    Method (BYTE, 0) {
        Store (Index (BUFF, One), Index (PKG0, Zero))
        Store (0x1234, DerefOf (Index (PKG0, NEXT ())))
        Return (DerefOf (Index (BUFF, One)))
    }
    Name (DEST, Package (2) { Zero, One })
    Method (PACK, 0) {
        Store (Index (DEST, One), Index (PKG0, Zero))
        Store (0x78, DerefOf (Index (PKG0, Zero)))
        Return (DerefOf (Index (DEST, One)))
    }
    Method (CONV, 0) {
        Store (RefOf (DATA), Index (PKG0, Zero))
        Store ("2A", DerefOf (Index (PKG0, Zero)))
        Return (DATA)
    }
    Method (PRIV, 0) {
        Local0 = 0x11
        Store (RefOf (Local0), Index (PKG0, Zero))
        Store ("2A", DerefOf (Index (PKG0, Zero)))
        Return (ObjectType (Local0))
    }
    Method (BAD0, 0) {
        Store (0x66, DerefOf (Index (PKG0, One)))
        Return (DATA)
    }
    Method (READ, 0) { Return (DerefOf (Index (PKG0, One))) }
    Method (PAST, 0) { Store (0x88, DerefOf (Index (PKG0, 2))) }
}
```

### Indirect result destinations

The [operand rules](../../../../../../source/platform/libraries/acpi/interpreter/execution/operators/operator_specs.omg) select the destination role from
the parent opcode and argument position. The decoder and both Index and
DerefOf retirement use the same rule. In an output slot, DerefOf may
return a reference saved in a Package. In a value slot, DerefOf continues
to supply the value. Increment and Decrement read their target before
writing, so the indirect result rule excludes them.

The [native checks](../../../../../../tools/checks/acpi/method/objects/references/indexed_results.omg)
use this 276-byte TermList from iASL 20250404 with `-oa`. Revisions 1
and 2 produce identical bytes after header removal. On both revisions
ACPIExec 20250404 returned 0x42 from MAIN, 0x2d from DIV0 and 0x34 from
CONV. DIV0 combines the remainder and quotient as decimal digits to
distinguish their targets. INCR and BAD0 both produced AE_AML_OPERAND_TYPE.
READ returned 0x22 and PASS returned 0x23.
Cathedral matched each returned value. INCR stops during target decoding
with BadEncoding and BAD0 reports InvalidTarget for the ordinary byte.

```asl
DefinitionBlock ("", "DSDT", 2, "CTHDRL", "DESTS", 1) {
    Name (PKG0, Package (2) { Zero, Zero })
    Name (DATA, Zero)
    Name (REM0, Zero)
    Name (BUFF, Buffer (2) { 0x11, 0x22 })
    Method (MAIN, 0) {
        Store (RefOf (DATA), Index (PKG0, Zero))
        Add (One, 0x41, DerefOf (Index (PKG0, Zero)))
        Return (DATA)
    }
    Method (DIV0, 0) {
        Store (RefOf (REM0), Index (PKG0, Zero))
        Store (RefOf (DATA), Index (PKG0, One))
        Divide (0x1D, 5, DerefOf (Index (PKG0, Zero)), DerefOf (Index (PKG0, One)))
        Return (Add (Multiply (REM0, 10), DATA))
    }
    Method (INCR, 0) {
        Store (Index (BUFF, One), Index (PKG0, Zero))
        Increment (DerefOf (Index (PKG0, Zero)))
        Return (DerefOf (Index (BUFF, One)))
    }
    Method (CONV, 0) {
        Store (Index (BUFF, Zero), Index (PKG0, Zero))
        ToBuffer (0x1234, DerefOf (Index (PKG0, Zero)))
        Return (DerefOf (Index (BUFF, Zero)))
    }
    Method (READ, 0) { Return (DerefOf (Index (BUFF, One))) }
    Method (BAD0, 0) { Add (One, One, DerefOf (Index (BUFF, One))) }
    Method (PASS, 0) { Return (Add (DerefOf (Index (BUFF, One)), One)) }
}
```

## Normal Field requests at the region boundary

When AML presents an Integer, String or Buffer to a named Field, the pending
request preserves the evaluated source while method-private names and storage
are still available. An alias identifies the same Field. A byte source keeps
its kind, exact logical length and contents before any field-width conversion.
Normal, Bank and Index fields support byte sources in SystemMemory, SystemIO,
PCI configuration and EmbeddedControl. Bank and Index requests retain their
selector and payload register descriptions. An SMBus or GenericSerialBus
BufferAcc write keeps its transaction-specific request. Earlier failures,
including an unresolved Field read used to produce the source, surface first.

At both DSDT widths the public runner reported the first request from twelve
methods. They include an aliased Field, a source-producing method, a private
Buffer, one-byte and 256-byte sources, empty values, and three String targets.
ACPICA ran the same methods with its simulated region. For the single-byte
source 0xB7, ACPICA's final 80-bit field value had nine padding bytes. The
pending request in Cathedral preserved the single source byte. A native
counter fixture checks that evaluation stops immediately after the request.
[Field request regression](../../../../../../tools/checks/acpi/method/fields/buffers/field_buffer_requests.omg)


The original `tests/operation_region.rs::test_region_in_method` declares a SystemMemory region inside RDWR from Arg0. The recording Rust handler writes and then reads 0xa5 at 0x40000, then at 0x50000 on the second call. Calling Cathedral's RDWR with each of those arguments returns a separate request for the same byte and value at the corresponding address. In both cases the named Field and OperationRegion have left the namespace when the caller receives the request. The original MAIN stops at its first Store, at TermList offset 0x26. [Native method and lifetime checks](../../../../../../tools/checks/acpi/method/fields/field_requests.omg)

When evaluation of a named Field operand requires a region read, the request identifies the same Field and OperationRegion with a Read operation. A separate DSDT declares a word field at bit 7 inside READ, then returns it through an alias. Its caller receives the 0x60000 address and eight-bit field after the private names retire. ACPICA returned zero from its initially empty simulated region.

An integer-producing arithmetic operator can also reach a named Field as its
result destination. The request includes the normalized value at the first
write that needs a region service. Divide presents the remainder before the
quotient. When the remainder target is ordinary RAM, its successful change
survives a later quotient request. Increment and Decrement first report the
named Field read. A source Field read or a zero divisor prevents any result
write from being reported.

In a 308-byte DSDT with two adjacent WordAcc fields, ACPICA 20250404 wrote 22
for addition, 2 for the remainder of 17 / 5, 3 for its quotient, and 4 for
Ones + 5 after width normalization. Cathedral reports those values and their
respective word offsets at both integer widths.
[Arithmetic Field requests](../../../../../../tools/checks/acpi/method/fields/regions/arithmetic_region_requests.omg)

### Resuming arithmetic Field accesses

At the [completion boundary](../../../../../../source/platform/libraries/acpi/pipeline/fields/field_completion.omg), Increment
and Decrement keep the resolved Field and opcode across the first read.
For wide fields the low bytes supply the AML Integer. Divide retains the
evaluated quotient target across a pending remainder write. The last target
must complete before the parent receives the full-width arithmetic result.
A copied SDT can supply a read. It cannot acknowledge a write.

The [UPDATE fixture](../../../../../../tools/checks/acpi/method/fields/transfers/normal_method_fields.omg)
uses a 171-byte TermList compiled with iASL 20250404 and optimizations off.
At DSDT revisions 1 and 2 ACPICA returned 16 for an increment through an
alias of a four-bit Field followed by adding the truncated zero, Ones for
decrementing zero, 1 for a 72-bit increment, 256 for an Add with a byte
target, 3 for 17 / 5 with two Field targets and 6 after adding the quotient
stored in Local0. The scripted Omega handler checks those results and
the order of reads and writes. It changes the upper nibble before Preserve,
supplies a high byte outside the Integer for the wide case, and stops on
missing or out-of-order acknowledgements. No live provider is installed.

### Conversion and byte result destinations

The named field check precedes ordinary data replacement for explicit
conversions. [ToInteger](../../../../../../source/platform/libraries/acpi/interpreter/execution/conversion/to_integer_execution.omg) writes the Integer and
[byte results](../../../../../../source/platform/libraries/acpi/interpreter/execution/operands/byte_result.omg) stage a String or Buffer. A BufferField
updates its original backing. A region Field retains a detached request
and contributes the staged result only after all passes complete. The
64-object limit is checked before requesting any writes.

The [CONVERT and BACKING fixtures](../../../../../../tools/checks/acpi/method/fields/field_result_targets.omg)
use the same methods with a DWordAcc location at 0x40000 or a four-byte
BufferField. At both DSDT revisions, iASL and ACPIExec 20250404 and the
Omega canary agree on the expression results of ToInteger, ToBuffer,
ToHexString, Concatenate and Mid. BufferField readbacks are 1234,
0x11223344, 0x35417830, 0x44434241 and 0x48474645.

ACPICA's simulated region also contained those packed values. Cathedral
uses the [FieldUnit source policy](../../field_sources/PORT.md) for the
scripted region. Each String character takes a separate write, and an
eight-byte ToBuffer result requires two four-byte writes. A missing
acknowledgement leaves the result pending. With one free object slot,
an incomplete ToBuffer leaves it free, a completed result consumes it,
and the next attempt fails before issuing another write.

## Bank selection at the Field service boundary

A named BankField read or integer Store retains two ordered parts of the
request. First the selector's normal Field takes the declaration's evaluated
BankValue. The payload then reads or stores at its own bit position in the
banked region. Each part retains its own OperationRegion, declaring scope,
access flags, bit range and connection metadata. A bank selector that
itself requires indirect field resolution remains outside this profile.

In the original `tests/bank_fields.rs` MAIN, the recording Rust handler
wrote zero to the selector byte at 0x40000 and 0xa55a to the payload word at
0x40006. Cathedral reports this first pair at TermList offset 0x69. A separate
202-byte DSDT gives the method a SystemIO selector byte at port 0x81 and an
eight-bit payload starting at bit 20 in SystemMemory. Returning the field
through its alias retains both descriptions after the method scope closes.
The Word Store requires one partial Preserve read. ACPICA read zero from
its simulated region, wrote and read back 0xa5, and evaluated the BankValue
method twice across the two calls.
[Original and method-private fixtures](../../../../../../tools/checks/acpi/method/fields/transfers/banked_requests.omg)

## Indexed Field requests

On a direct named IndexField read or integer Store, the result retains the
logical Field, index register and data register. The registers carry their
own declared address spaces, bit offsets and access widths. A register pair
may belong to the calling method and may span two OperationRegions.

The logical access width determines the aligned byte offset written to the
index register for each datum. For a ByteAcc indexed field behind a declared
WordAcc data register, the index can advance one byte at a time. The existing Bank/Index protocol planner checks each required offset
against the selector field width. It also validates both register declarations
and reports their individual failures. It tracks the data masks, update rule, partial Preserve reads and
requested lock as metadata. Executing the method stops at UnresolvedRegion.
[ACPI 6.6 §19.6.64](https://uefi.org/specs/ACPI/6.6/19_ASL_Reference.html#indexfield-declare-index-data-fields)

The five original `tests/index_fields.rs` tests passed with the pinned Rust
recording handler. On their complete MAIN methods, Cathedral retains the
first Store operand and the corresponding register pair. In the misaligned
ByteAcc case, indices 1 and 2 use upper and lower nibbles, respectively.
With the two previous bytes supplied by the original handler, the native
merge produces 0x6a and 0x0b.

A 171-byte DSDT positions a DWordAcc field at byte one. ACPICA's field trace
writes indices 0 and 4. Cathedral uses the same aligned indices. The pinned
Rust implementation starts at `bit_index / 8` for this case. The fixture
also checks both integer widths, a retired private alias, register
addresses in two spaces and a selector too narrow for the second datum.
[Native request and mask checks](../../../../../../tools/checks/acpi/method/fields/transfers/index_requests.omg)

The same binding accepts BankField requests. It emits Select and ReadDatum
for a read. For a partial Preserve write it emits Select, ReadDatum, Select,
WriteDatum. Each operation retains the original bank value. [Canonical bank and index action semantics](../../field_protocol/PORT.md)

## GenericSerialBus Store input

BufferAcc writes pass a transaction Buffer to the serial-bus handler. The
handler can return a separate response. On an unresolved direct named Store,
Cathedral retains the complete input Buffer alongside the Field and its
OperationRegion. The connection descriptor is captured separately. Neither
snapshot borrows the declaring method's objects. The caller receives
UnresolvedRegion and the input value survives unchanged.
[ACPI 6.6 §5.5.2.4.7.1](https://uefi.org/specs/ACPI/6.6/05_ACPI_Software_Programming_Model.html#declaring-genericserialbus-fields)
· [Request types](../../../../../../source/platform/libraries/acpi/interpreter/execution/fields/field_request.omg)

The 295-byte iASL DSDT writes a five-byte Buffer through a Field alias.
A literal, Local0, a nested method's private Buffer and an indexed byte
update all produce their current bytes, including zero padding. The native
check reads the first snapshot again after the original source changes.
The hosted runner also exercises a separate caller SSDT and Buffers of
zero, one and 256 bytes. At 257 bytes the constructor reports Capacity
before Store. A serialized method requiring synchronization, a failed
source lookup, CopyObject, a String source and other region types produce
no serial Buffer write. A Field read on the source side stops first.
[Native fixture](../../../../../../tools/checks/acpi/method/fields/controllers/serial_store_buffers.omg)

ACPICA 20250404's simulated region handler received Word protocol writes
at offset 0x20. Its source Buffer remained 00 00 54 16 CC after the first
write and read back as 00 00 5A 16 CC after the explicit byte update.

## Integer conversion in If and While predicates

The interpreter evaluates each predicate using the DSDT integer width before
choosing its branch. An eight-byte Buffer with only bit 32 set is false in a
revision-1 DSDT and true at 64 bits. The String "A" converts to hexadecimal
ten and the String "0" to zero. Method and table-scope conditions share the
same conversion. A While predicate that returns "A" and then a zero Buffer
runs its body once and evaluates its predicate twice.
[If](https://uefi.org/specs/ACPI/6.6/19_ASL_Reference.html#if-conditional-execution) · [While](https://uefi.org/specs/ACPI/6.6/19_ASL_Reference.html#while-conditional-loop) · [Implicit source conversion](https://uefi.org/specs/ACPI/6.6/19_ASL_Reference.html#implicit-source-operand-conversion)

ACPICA 20250404 matched those branch choices at both widths. Cathedral's
existing empty operand rule reports Empty for a zero-length Buffer or String.
ACPICA rejected the empty Buffer and treated the empty String as zero.
Both rejected a Package. The pinned Rust interpreter rejected the six
String and Buffer method cases. Seven integer controls covering nested
branches, skipped Else arms and an absent Else agreed across the three
interpreters. The source inventory maps the two original DEF_ELSE_OP
lookaheads to the bounded Else envelope check.
[Native predicate suite](../../../../../../tools/checks/acpi/method/operators/control/conditional_predicates.omg)

## Timer reads and debugger stops

The Timer opcode returns an unresolved `ReadTimer` request at the point
where AML needs a monotonically increasing count of 100-nanosecond ticks.
A host servicing the request supplies time since boot. The pinned Rust
interpreter reads its clock once per Timer evaluation and divides elapsed
nanoseconds by 100. With a recording handler, 99 ns yielded zero ticks,
100 and 199 ns each yielded one, and the maximum u64 nanosecond reading
yielded 184467440737095516 ticks.

A BreakPoint statement requests debugger entry in the service-requiring
profile. It completes immediately in the detached-debugger profile. A
skipped branch never requests debugger entry. BreakPoint in an operand
position reports BadEncoding. The pending operation survives method return
propagation and failed table initialization.
[Native method fixture](../../../../../../tools/checks/acpi/method/operators/control/timing_operands.omg) · [Pinned implementation](https://github.com/rust-osdev/acpi/blob/257aa561aa190f1cfe2de5d1a4f0af9d09ff1db5/src/aml/mod.rs#L1380)

## Arguments at the timing and fatal service boundary

When AML reaches Stall or Sleep, the pending request retains the computed
Integer and its unit. For Fatal it retains the immediate ByteData type,
little-endian DWordData code and evaluated Integer argument. The request
comes from the frame that stopped, including when the caller entered another
method or loaded a definition block. A failed table initializer discards its
staged namespace after capturing the values. An operand that fails earlier
produces its own error.

The native method suite checks Sleep(2 ms), Stall(3 µs), a String converted
to a one-millisecond Sleep, and Fatal type 0x82, code 0x34567890, argument
0xABCD. The computed operands each execute their counter method once. A
recording handler in the pinned Rust interpreter supplied comparison values.
Delivering the request requires a host handler.
[Timing regression](../../../../../../tools/checks/acpi/method/operators/control/timing_operands.omg) ·
[Fatal regression](../../../../../../tools/checks/acpi/method/operators/control/fatal_operands.omg)

The hosted runner also exercised an argument of 0x1122334455667788.
The pinned handler recorded all 64 bits for both interpreter revisions.
Cathedral normalizes the number to the DSDT Integer width, yielding
0x55667788 for revision 1. This difference applies equally to Stall, Sleep
and the Fatal argument. The fixed Fatal type and code keep their encoded
width. [AML operand grammar](https://uefi.org/specs/ACPI/6.6/20_AML_Specification.html#deffatal)

## Notification receivers at the service boundary

Notify captures the receiver kind, its primary namespace path when present,
and the evaluated Integer. Resolving the primary name before frame retirement
preserves the declaring path through aliases and method-local Device names.
An unnamed receiver carries its kind and value. Event delivery requires the
host's notification handler. [ACPI 6.6 §19.6.95](https://uefi.org/specs/ACPI/6.6/19_ASL_Reference.html#notify-notify-object-of-event)

For a nested Device named `\PARN.CHD0`, both an alias and a second calling
method report the primary receiver and value 0x80. The Processor and
ThermalZone cases report their own kinds. ACPICA's global handler observed
all four notifications. A method-local Device named `\MAIN.TMP0` produces
value 0x81 in both interpreters. Primary and nested table initialization
retain the request across rollback. A bad receiver or value produces its
operand error before a notification is recorded.
[Native checks](../../../../../../tools/checks/acpi/method/operators/control/notify_operands.omg)

## Shared Serialized method entry

When a shared Serialized method needs its implicit mutex, the execution result
carries the method's absolute declaration path and four-bit SyncLevel. A call
through an alias identifies the original declaration. The provider request
precedes the first instruction of the callee. A caller can inspect it after a
direct invocation, a nested call, or the rollback of a definition block loaded
by AML. An invocation-private Serialized method still runs under its existing
local lock when its declaration is confined to the calling frame.

The pinned Rust interpreter reported matching argument counts, serialization
flags and all 16 SyncLevels for the declaration and alias. It ran the argument
and the method body once each. Cathedral stops before entering the shared
method. The hosted comparisons check both AML widths, argument-count errors,
a Timer in the argument, skipped calls, private calls and two levels of Load.
[Native method checks](../../../../../../tools/checks/acpi/method/synchronization/private_serialized_methods.omg)

The [frame constructor](../../../../../../source/platform/libraries/acpi/interpreter/execution/frames/frames.omg) retains the evaluated arguments while
waiting for serialization. The [engine](../../../../../../source/platform/libraries/acpi/interpreter/execution/engine.omg) keeps a nested callee
at the first inactive stack index. This preserves the declaration scope,
argument identities and initial program counter without advancing the
active depth. An invocation-private method consumes that same frame after
its local gate succeeds. A shared request still stops ordinary execution.
The [single-caller test](../../../../../../tools/checks/acpi/method/synchronization/global_lock_execution.omg)
supplies simulated completions for the pinned Global Lock fixture only.

## Values written to Debug

With a debugger service selected, execution first evaluates the source of a
Debug write. The pending host request carries the width-normalized Integer
or a snapshot of the String or Buffer, including its kind and logical length.
Method-private objects can retire before the caller examines the request.
Each byte object uses the interpreter's existing 256-byte limit. A Package
request contains up to 64 detached members in breadth-first order. For a
Package member the first child and the count identify a contiguous range.
Integers retain the DSDT width. Strings and Buffers retain their own logical
bytes in a shared 16,384-byte snapshot. Empty packages and uninitialized
members remain distinguishable. The capture
publishes the complete tree only when every member fits and has a supported
data value. Host delivery and continuation remain separate work.

At both AML Integer widths, the native runner matched all 246 member records
from 16 ACPICA evaluations. The fixtures cover a nested call, a method-local
Package, missing members and a Package holding forty 256-byte Buffers. All
10,240 Buffer bytes survived the final method return to the caller.

The same path covers arithmetic output targets. For `Divide(17,5,...)`,
the remainder target receives 2 and the quotient target receives 3.
ACPICA 20250404 reported those values. The recording Handler in
rust-osdev/acpi `257aa561` reversed the two writes and agreed on the other
12 payloads. The independent comparison evaluated all 14 methods in ACPICA
with both 32-bit and 64-bit tables. It included empty strings, embedded zero
bytes, both Divide targets, explicit conversion, and a method-local Buffer.
The public runner also retained the first request when initialization entered
one or two nested Load operations.

## Region fields reached by DerefOf

A String path or a Package NameString reached through Index can identify a
normal, banked or indexed Field. A value consumer receives the corresponding
Read request. An explicit RefOf preserves the field's identity for Return
and ObjectType. ObjectType reports FieldUnit (5) without accessing a region.
A caller that adds one to the returned field requests the value there.
The public method runner reports UnsupportedValue when asked to export the
descriptor itself.

When both the Field and its OperationRegion were declared in a method that
has returned, a subsequent numeric use fails. Cathedral reports
Uninitialized and emits no register request. ACPICA reported
AE_AML_OPERAND_TYPE for that method. Both implementations also reject a
String pointing to an absent name.
[Field reference fixtures](../../../../../../tools/checks/acpi/method/objects/deref_field_values.omg)
