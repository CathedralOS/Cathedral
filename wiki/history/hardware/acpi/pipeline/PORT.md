# AML declaration capture and bounded execution

This package connects the bounded static loader to the bounded generic method
executor. It adds no hardware access, firmware invocation, physical mapping or
production boot import. The [bounded Program profile](resource-limits.PORT.md)
is tested for ACPI-004 through ACPI-006.

## Source and licensing

The upstream reference is rust-osdev/acpi at
`257aa561aa190f1cfe2de5d1a4f0af9d09ff1db5`, MIT OR Apache-2.0, copyright 2018
Isaac Woods. The [AML port](../aml/PORT.md) and [inventory](../inventory.json)
retain the source and licensing audit. The adapter uses the translated
loader in `aml/loader.omg` and the [bounded executor](../interpreter/execution/PORT.md).
The original declaration capture notes describe the narrower static path.

## Declaration capture

`aml::model::MethodDefinition` is shared by the loader and executor. It contains
an inert observation: presence, stable object ID, original resolved method path,
flags and retained body span. The path is the initial method scope expected by
the existing executor, including the method name.

`load_with_definitions` records that observation at successful Method declaration
insertion, using the newly allocated object ID. It never reconstructs history
from an alias or the current spelling of a namespace entry. Alias retains its
existing object ID. Redeclaration allocates a fresh ID; original-name rebinding
does not erase the old observation. Objects are not reclaimed in this bounded
namespace profile.

Five supplementary [public Rust pipeline observations](https://github.com/CathedralOS/Cathedral/blob/f44fa2571184605842b40e997c5cc015eda2bc39/tools/ports/acpi/aml-public-execution/README.md#declaration-and-alias-witnesses)
exercise these encoded declarations through the pinned loader and evaluator.
Addition, nested calls and method redeclaration agree. Both cross-scope alias
cases return 22 in the pin, while this component's declaration-scope observation
returns 11; the difference also survives original-name rebinding. The record
preserves that distinction and makes no compatibility claim for those two cases.

Before publishing an insertion, the loader checks the ID is below 64 and its
observation slot is unoccupied. An occupied slot produces `InvalidState`; it
never silently overwrites a prior observation. A failed parse, exhausted budget
or later capacity failure returns both the original namespace and original
observation table. The original `load` signature and `LoadState` layout remain
compatible; that API discards observations and cannot recover them later.

The low-level observed loader takes ordinary namespace/observation values. Its
caller must preserve the immutable initialized source for every retained span,
including across incremental loads. A source unit integer alone does not prove
byte identity. It supplies no multi-unit source registry.

## Owned source wrapper

`prepare_program` takes an initialized `[u8; 1024]` by value, length, unit and
loader budgets. It retains that source snapshot, the ObjectStore and observations
in `Program`. `run_program` accepts no replacement input buffer: it executes
against the retained snapshot and mutates the retained ObjectStore. Changing the
caller's original input after preparation cannot replace this snapshot.

A failed preparation produces an unloaded program which execution rejects.
The static preparation wrapper retains its original source. The module loader
can append checked definition blocks to an initialized Program within the
same packed source image. The executor rejects foreign image units. `Program` and observations are ordinary
public semantic records, not unforgeable certificates: clients preserving a
prepared program must preserve its source snapshot and metadata. The executor
checks observed object ID, flags and span against the live Method payload.

## Limits and boundaries

The existing parser limits remain: 1024 initialized bytes, 32 namespace entries,
64 objects and fixed parsing budgets. The observation table has 64 slots indexed
by object ID. The executor retains four frames, bounded expression/block stacks
and a caller work budget capped at 1024. These are Cathedral policy bounds,
not ACPI maxima. The pipeline does not expand opcode support, dynamic namespace
semantics, field access, synchronization or handler behavior. Execution effects
are not rolled back on method failure; only static load is transactional.

## Verification stages

**Current generic replay:** the unchanged 22 pipeline scenario/control pairs pass
against the current ObjectStore execution bridge. See the source-bound
[generic manifest](https://github.com/CathedralOS/Cathedral/blob/f44fa2571184605842b40e997c5cc015eda2bc39/tools/ports/acpi/interpreter/generic-execution/manifest.json).

**Historical declaration milestone:** all 22 pipeline cases and 22 body controls pass on the final source
(380.560 seconds, maximum 75,688 evaluator units, zero filesystem attempts).
That milestone also passed 27 parser, 79 executor and 18 field-parser pairs.
The existing load-method/load-rollback and frame-admission/MAX-offset constant
proofs each pass their changed-body controls. Historical full const records
retain their original hashes; current full regressions use the distinct checked
interpreter stage.

`tools/ports/acpi/pipeline/check.py` checks authored package bodies with the pinned
Omega compiler libraries and executes the original Omega bodies through the
checked interpreter. Each scenario has a changed expected-value condition inside
its assertion body; the positive must return zero and the changed body must
return one without interpreter errors. The harness has a separate 10-million
interpreter-step ceiling, which does not alter the source-level parser or method
budgets. This is neither native execution nor a firmware test.

`--parser-regression` reuses all 27 existing parser assertion bodies and their
exact original mutations. Their imports/helpers are retained; only the test
entry spelling changes to select each body. The existing 79 executor scenarios
are rerun using their own harness. Representative original parser and frame
fixtures additionally use constant evaluation and checked requirements.

Exact outcomes, source hashes, compiler revision and harness hash are retained
in the companion verification records. Commands and remaining evidence are in
[the test README](https://github.com/CathedralOS/Cathedral/blob/f44fa2571184605842b40e997c5cc015eda2bc39/tools/ports/acpi/pipeline/README.md).

[Returned object graph quotas](../aml/objects/result-graph.PORT.md) apply one shared object/byte budget at the public Program boundary. Nested byte
backing and Package member chains are validated without evaluating references,
resolving names or copying the graph. The 49 pure-kernel, 27 Program and three supplemental behavior/control pairs
pass in the recorded isolated worktree. Rejected results expose no
value while preserving prior execution effects and diagnostics. The completed
[ACPI-006 resource audit](resource-limits.PORT.md) records the precise bounded Program profile
and low-level API boundary. No upstream source anchor is promoted by this
original composition.

## Optional named evaluation

The caller supplies an absolute path, up to seven arguments and a method
step budget. For a name missing from an existing level, `evaluate_if_present`
returns `Absent`. The required [evaluate](../../../../../source/platform/libraries/acpi/pipeline/evaluation.omg) entry reports
`MissingObject` with the complete requested path. The [EDU routing check](../../../../../tools/checks/devices/edu-register/routing/pinned_link_objects.omg)
requires `_PRT`. Device initialization can still omit `_STA` and `_INI`. A
missing ancestor reports its first missing level. If a method exists, the
caller receives the execution outcome, step count and fault offset, including
a failure to resolve a different name in the method body. Ordinary named
objects and aliases return an identity in the owning Program. This permits
inspection of a FieldUnit descriptor without issuing a region read.

A 132-byte original DSDT compared optional evaluation at the Rust pin for an
integer, its alias, a one-argument method, a device, a region, a field, two
missing leaves, a missing ancestor and a method that refers to a missing
object. ACPICA 20250404 also returned 42 and 49 for the method and alias and
reported AE_NOT_FOUND inside the failing method. The Cathedral suite checks
both DSDT Integer widths. For each entry, an error inside the failing method
retains the execution offset 47. The required entry also invokes the native
profile's only interface method, checking rejection of an Integer and a zero
result for the String `"Cathedral"`. [Executable fixture](../../../../../tools/checks/acpi/method/namespace/optional_evaluation.omg)

## Device initialization

The opt-in `device_initialization::initialize` stage runs after module loading.
It calls the root and system-bus initializers, then visits device, processor
and thermal levels in a bounded snapshot. All calls share one method-step
budget of at most 1,024. A present device gets its optional initializer.
An absent, functioning bridge admits its children. An absent, nonfunctioning
device prunes the subtree. An omitted device status defaults to present.
Power resource status describes whether power is on. It is independent of
device presence. [ACPI 6.6 §6.5.1](https://uefi.org/specs/ACPI/6.6/06_Device_Configuration.html#ini-init)
and [§7.2.4](https://uefi.org/specs/ACPI/6.6/07_Power_and_Performance_Mgmt.html#sta-power-resource-status)

The first failure records its path, outcome, method offset and consumed steps.
A method failure also retains its detached host request or Field request and
connection bytes. This includes values created in a nested method before its
private names retire. Earlier AML effects remain in the Program. A second attempt on that Program
reports `AlreadyStarted`. Invalid input bounds or a mismatched DSDT width
are rejected before the stage starts. Region reads stop at the existing
service boundary. The live kernel has no automatic invocation of this stage.

`device_initialization::requirement` looks up an absolute device path in
the completed walk. It returns `Initialized` for a present device after its
optional initializer succeeds, and `Unavailable` for an absent, pruned or
missing device. An invalid path, failed walk or repeated attempt returns
`Incomplete`, even if earlier devices initialized. Retaining up to 32 paths
avoids running a potentially stateful status method again. A successful
lookup does not establish that a driver or the hardware works.

In a 365-byte DSDT, the root, bus and four device initializers wrote the trace
`0x123469` under ACPICA 20250404. Pinned Rust wrote `0x1239`. Its combined
present-and-functioning condition skips the present-only device and the child
of the functioning bridge. A second, 212-byte DSDT gave `0x134` under both
reference interpreters for a processor, thermal zone and device. Its power
resource initializer did not run. The 160-byte region fixture stops at
`\\DEV0._STA` and retains the root initializer's change.
[Cathedral fixtures](../../../../../tools/checks/acpi/method/namespace/device_initialization.omg)

### Initializers reading a copied SDT

The opt-in [initialize_with_table](../../../../../source/platform/libraries/acpi/pipeline/initialization/device_initialization.omg) entry checks
the supplied table and address range before the one-shot walk starts.
A bad checksum leaves the walk available. The root, system bus and each
device share the same immutable copy and the existing total step budget.
Methods can consume a covered SystemMemory Field via nested calls. A
pending write or uncovered read still returns its path and request.

In [INITCOPY](../../../../../tools/checks/acpi/method/tables/device_table_reads.omg)
each initializer calls STEP, which increments a counter and returns the
first byte of the OEM1 signature. The status method reads the low OEM
revision byte. ACPICA 20250404 ran three initializers and one status
method at both DSDT revisions. The counter reached 240. The hosted runner
produced 240 with either a reserved or NVS copy. An alternate status method
increments the revision byte. The walk stops with 160 in the counter and
a pending write of 2 at offset 24.

This is the bounded initialization sequence from
[initialize_namespace](https://github.com/rust-osdev/acpi/blob/257aa561aa190f1cfe2de5d1a4f0af9d09ff1db5/src/aml/mod.rs#L278),
with the status and failure differences above. Both the pin and this
adapter leave global handler notifications outside the walk.

## Field requests during table initialization

A primary or secondary definition block that stops on a Field returns the
pending request and its connection bytes before discarding the candidate
Program. The request belongs to the frame that encountered the access. This
includes a method called by an initializer and an SSDT reached through nested
AML Load instructions. Failure to install a secondary table leaves the admitted
source ledger and namespace available to the caller.

With a SystemMemory region at 0x4200 and a 16-bit WordAcc Field at byte
offset 2, ACPICA 20250404 observed a read and a write of 0xA5 at 0x4202.
Cathedral reports the byte range 0x4202–0x4203 and one two-byte access.
A second fixture writes a five-byte Buffer through a named or inline I²C
connection. Its retained input is `00005416cc` and its slave address is
0x52. ACPICA reported that its serial region handler was unavailable at
module initialization.

The public runner prints these facts with `--field-request`. The module
diagnostic gives the offset in the packed TermLists. For a method whose Load
fails, the method diagnostic retains the calling instruction's offset while
the request identifies the field in the child. The native suite checks
rollback and absence of a stale request after a subsequent work-limit failure.
[Native initializer cases](../../../../../tools/checks/acpi/method/namespace/module/module_field_requests.omg)

## Loading secondary definition blocks

`module_initialization::prepare` retains the first definition block.
`secondary_tables::append` accepts a checked SSDT TermList and a caller-supplied
source identity before device initialization begins. All blocks use the DSDT
Integer width. Up to 16 blocks share the Program's 1,024-byte source array.
`Program.sources.ranges` records each identity and its start and exclusive end.
Methods, byte-backed objects and execution diagnostics use offsets into the
packed AML bytes. Appending preserves the existing prefix and all prior object
and method identities. Each block starts with its own loader cursor and locals.

A successful append publishes its entire namespace, declarations and module
effects together. Failure keeps the previous Program usable. Repeating the
same identity and bytes costs zero execution steps. Reusing an identity for
different bytes is an error. The API takes bytes from its caller. A running method can also request an OEM definition block from a supplied catalog. Unload and post-initialization hotplug still require separate handling.

The original 88-byte DSDT and two SSDTs (123 and 61 bytes including headers)
exercise cross-table calls and retained String and Buffer sources. The second
block changes the original counter to 3. A method in the third calls back
through the second and returns 7. All six observations matched ACPICA 20250404
and the pinned Rust interpreter. The Cathedral checks cover both integer
widths. A fourth table writes 99, declares a name and then requests a region
read. The failed append preserves the counter, source ranges and object count.
[Executable tables](../../../../../tools/checks/acpi/method/tables/secondary_tables.omg)

## Initial firmware namespace

The hosted DSDT runner calls `prepare_firmware`. It starts with the root,
the five standard scopes, the predefined Integer `\_REV` with value 2
and the predefined Mutex `\_GL`. This consumes eight of the 32 namespace
entries and two of the 64 object slots. A secondary table uses the same
objects. An attempted Alias with
`\_REV` as its destination fails with `NameCollision` and rolls back. The isolated `prepare` and
`prepare_with_debug_output` entry points start with only the root.

ACPI 6.6 §5.7.4 defines a value of 2 for an implementation that supports
ACPI 2 or later. Both DSDT integer widths observe that value. The
implementation-specific Revision opcode has its own definition. A
92-byte DSDT reopens the system-bus scope and reads the root value.
The pinned Rust interpreter and ACPICA both report 2. ACPICA also reports
object type 1. The OS identity strings and the host Global Lock have
separate policy and adapter requirements.

ACPI 6.6 §5.7.1 assigns the Global Lock AML type Mutex (9). The namespace
retains a distinct Global Lock value so aliases identify the same firmware
object. ACPICA and the pinned Rust interpreter return type 9 through both
names in an 89-byte DSDT. Obtaining
ownership also requires the shared FACS handshake and the host mutex.
[Global Lock contract](../ADAPTER.md#facs-global-lock-exchange) · [Executable checks](../../../../../tools/checks/acpi/method/synchronization/predefined_lock.omg)

### Native identity

To select the [native profile](../ADAPTER.md#firmware-identity), call
[`native_identity::prepare`](../../../../../source/platform/libraries/acpi/pipeline/initialization/native_identity.omg) with a reserved source
unit, the DSDT Integer width and the Debug policy. Check for `Loaded` before
appending the checked DSDT and SSDT terms with distinct source units through
[`secondary_tables`](../../../../../source/platform/libraries/acpi/pipeline/tables/secondary_tables.omg). The initial namespace uses 10 of
32 entries and four of 64 objects. The definitions occupy 25 of 1,024 source
bytes and one of 16 units. The ordinary firmware loader remains unprofiled.

The adapter defines the String `_OS` as `"Cathedral"` and a one-argument
`_OSI` method that returns Zero for each String. No interface group is approved. The ordinary
dispatcher checks arity and charges for execution, including calls during
module loading. The four predefined objects are read-only by object ID, so
an alias cannot change the answer. Replacement declarations fail the table
load. The driver cannot retry initialization with different answers.

The [method dispatcher](../../../../../source/platform/libraries/acpi/interpreter/execution/engine.omg) checks the
retained declaration path and the protected object ID. An alias of the
native query has the same contract. An unprofiled table can define a method
with the same spelling and its own argument behavior. An external call
with a wrong type fails before staging objects. Nested calls check the
evaluated argument before entering the method.

The native tests at both widths check root and all five Scope levels,
Integer `_REV` equal to 2, the distinct Global Lock object, the 25-byte
profile and its object and entry counts. With iASL `-oa` and ACPIExec
20250404, `_OSI (One)`, `_OSI (Buffer (1) { 0 })`, forwarding Integer
Arg0 and passing One to an alias all produced `AE_TYPE`. Cathedral
reports `UnsupportedValue` and no result. The String `"Example"` produced
zero, and an ordinary method returning its Integer argument produced one.

The [identity fixture](../../../../../tools/checks/acpi/method/fixtures/native_profile.omg)
uses a module-level query and two devices. With ACPICA 20250404 defaults,
`Windows 2015` returned Ones, `HIDE` initialized and `SHOW` stayed absent.
For a control at each DSDT width, substituting `OSID` and `QRY0` for ACPICA's
reserved objects let the same firmware run with the Cathedral String and a
method returning Zero. Only `SHOW` initialized and the trace changed from
1 to 2. Cathedral uses the reserved names directly. The profile must report
a required `HIDE` as unavailable and leave the active identity unchanged.

## Headerless table loading

The tested [native constructor](../../../../../source/platform/libraries/acpi/pipeline/initialization/native_identity.omg) takes a DSDT revision
and a Debug policy. It installs only the host profile. Width follows the
revision even when later streams have no header. This adapts the pin's
BaseInterpreter and new. The [Program](../../../../../source/platform/libraries/acpi/pipeline/program.omg) owns retained bytes,
definitions and namespace state, with exclusive mutation during each call.
It holds no FACS mapping, hardware registers or callable region handlers.

For the pin's load_table, pass a headerless AML TermList to
[load_table](../../../../../source/platform/libraries/acpi/pipeline/tables/secondary_tables.omg). Each call allocates a fresh source
identity within the 16-unit, 1,024-byte limit and stages all changes.
Repeated raw calls execute again. Use append with an explicit unit to
retry an installation, or the checked table API to recognize duplicate
images. As in the pin's initialize_namespace contract, finish loading
before starting device initialization. Hotplug is outside this profile.

The [test helper](../../../../../tools/checks/acpi/method/fixtures/test_infra.omg)
adapts tests/test_infra/mod.rs. It accepts iASL output with the SDT header
removed, runs an optional MAIN and retains the Program on success. The
default expected result is Integer zero. String "0", a nonzero return and
a truncated declaration fail. Further queries accept parsed absolute
paths with no arguments. Object identities stay with the Program.

iASL 20250404 with `-oa` produced RAWTEST and BUMPTEST. MAIN increments
CNTR and returns zero. Loading the increment module once and executing
MAIN gives READ = 2 in ACPIExec 20250404. The native tests run MAIN
first, verify 1, reject a zero-budget append, then observe 2 and 3
after two loads. They check both Integer widths and a late load refusal
after a successful device walk.

## Copied platform tables

[`copied_platform::from_tables`](../../../../../source/platform/libraries/acpi/pipeline/tables/copied_platform.omg) takes the complete
DSDT followed by zero or more SSDTs in platform order and a Debug policy.
It adapts the pinned `new_from_platform` and its inner table loader to
immutable copies. It accepts no physical address, FACS mapping, handler or
register grant. The caller can start device initialization separately.

Before executing any AML, the loader checks every signature, checksum,
length and input boundary. The native profile reserves one unit and 25
bytes, leaving 15 input blocks and 999 bytes of AML. These limits apply
before removing duplicate images. The DSDT selects the Integer width.
The profile and all modules share 1,024 turns. Each load receives at most
the remaining budget. Only `Loaded` carries a Program. A table failure
reports the zero-based input index and load diagnostic. The Rust pin logs
some failures and continues. Cathedral discards the partial namespace.

The [native suite](../../../../../tools/checks/acpi/method/tables/copied_platform.omg)
loads a 51-byte DSDT defining SAVE and MASK. The 76-byte SSDT stores the
result of MASK into SAVE and defines MAIN to read it. With iASL `-oa`
and ACPIExec 20250404, a revision 2 DSDT with a revision 1 SSDT produced
64 one bits. Reversing the revisions produced 32 one bits. Cathedral
matched both. A bad second checksum precedes invalid AML in the first
table. Correcting the checksum exposes the first failure. A separate
case identifies the second table's AML failure. Fifteen distinct empty
images fill the source slots. A sixteenth image and a 1,000-byte TermList
each exceed the native profile. An SSDT containing `While (One) { Noop }`
after the same DSDT reached WorkLimit at packed offset 0x2b in table 1.

Both hosted table-set modes [compare complete images](../../../../../source/platform/libraries/acpi/pipeline/tables/table_sources.omg).
Two copies of a 52-byte SSDT containing `Increment (SAVE)` produce one.
Changing only the second OEM revision and checksum produces two. These
results match ACPIExec. The lower-level explicit-unit append API retains
its separate retry semantics.

## Loading a definition block from an AML Buffer

`secondary_tables::append_buffer` accepts a Buffer object ID, source unit
and budgets on an initialized Program. It snapshots the logical Buffer,
validates the SSDT signature, declared length and checksum, and appends
only the declared TermList. An alias resolves to the same source. The
256-byte Buffer limit leaves up to 220 bytes of AML after the header.
An invalid input leaves the source ledger and namespace intact.

An iASL DSDT supplies a 43-byte SSDT through its Buffer alias. Both integer
widths install `\XVAL = 42` from its seven AML bytes. The same source unit
can be retried after the Buffer is materialized. Five trailing bytes stay
outside the installed table. [Executable fixture](../../../../../tools/checks/acpi/method/tables/load_operands.omg)

During an AML method on a width-initialized Program, Load evaluates its
destination once and snapshots the checked Buffer. The loader stages the new
TermList and stores Ones in the selected destination. It publishes those
changes together and resumes the caller with the remaining method budget.
The caller can immediately invoke newly installed methods. Existing method
names and objects keep their identities while each active frame retains its
own temporary bindings. A second AML load of the same header and payload
reports InvalidTarget. Source units supplied through the host append API
retain their documented retry semantics.

The loader retains all 36 header bytes for SSDTs installed from the host
table stream or an AML Buffer, and for OEMx blocks loaded from a catalog. Header, declared AML length, and
TermList bytes together identify an already loaded image. A host retry with
the same unit and complete image takes zero steps. A different header on
that unit reports NameCollision, even when the TermList matches. A host can
also supply the checked header for an earlier TermList-only installation by
retrying the same unit and bytes. This preserves the first execution.

An iASL SSDT increments an existing counter without declaring new names.
After the table stream installs it, a method attempts to load the same
53-byte image from a Buffer. ACPICA reports AE_ALREADY_EXISTS and keeps the
counter at one and the Load target at zero. Cathedral reports InvalidTarget
and retains both values. A changed OEM revision with an adjusted checksum
identifies a second valid image.
[Two-width identity and retry checks](../../../../../tools/checks/acpi/method/tables/installed_table_identity.omg)

In the iASL fixture the inner and outer methods declare private names.
ACPICA and Cathedral return 5 to the outer method, and the method installed
by the SSDT returns 49 for argument 7. Both systems preserve the result
from the first successful load on a duplicate request. OperationRegion input and changes after device initialization begins retain
their service boundaries. A module initializer can install a table from a
checked Buffer.
[Method and transaction checks](../../../../../tools/checks/acpi/method/tables/table_resume.omg)

## PCI configuration region address metadata

For a PCI_Config OperationRegion, `pci_region_address::identify` evaluates
`_SEG`, `_BBN` and `_ADR` at the region's declaring scope, in that order.
This matches the scope-local query at line 2835 of the pinned interpreter.
Named integers and zero-argument integer methods are supported. Optional
names default to zero, and the result identifies each missing property.
The three method evaluations share the caller's turn budget. A failure
identifies the property that failed and stops further evaluation. Segment,
bus, device and function must fit the PCI address fields before packing.

This query reports what AML declares. PCI enumeration and bridge bus
numbering establish the actual function for a configuration-space grant.
The query issues no configuration accesses. In particular, absence of
`_BBN` in a nested device means the scope-local query defaulted that field.

The original 142-byte test_region_in_pci_device DSDT declares segment 4,
bus 3, device 2 and function 1. Its Rust handler observes a byte write and
read at configuration offset 0x50. The Cathedral metadata query returns
0x00040311. Its method evaluator reaches UnresolvedRegion at the field
access. The second fixture verifies the order of three methods, defaulted
properties, narrowing failures and a single shared turn limit.
[Native checks](../../../../../tools/checks/acpi/method/fields/controllers/pci_addresses.omg)

## PCI configuration field locations

For a normal Field bound to PCI_Config, `pci_field_location::locate` returns
the region base, declared PCI address and complete Field plan. The plan retains
per-unit offsets, masks, update rule and Global Lock requirement. It checks
the full field against the declared region and all native units against the
4 KiB configuration space before it evaluates any address methods. PCI config
units can be one, two or four bytes and must be naturally aligned.

In the pinned PCI fixture, TEST.DATA uses one byte at 0x50 on 0004:03:02.1.
The Rust recording handler observes that offset for both the write and the
read. Cathedral reports the same address, offset and width. Ordinary method
execution still stops at UnresolvedRegion without a provider.

The [PCI word protocol](../../../../../source/platform/libraries/acpi/pipeline/regions/pci_field_words.omg) adapts the pin's native
read and write dispatch at src/aml/mod.rs lines 2714 and 2770. It resolves
the suspended field in a detached program copy so evaluating address
methods cannot change the running program. Keep the observation, including
presence flags, with the transfer. Reads use normal_field_read step and
accept. Each Store pass uses the same correlated Preserve reads and write
acknowledgements as memory and port fields. A copied Store source gets
another [function bounds check](../../../../../source/platform/libraries/acpi/pipeline/regions/pci_field_location.omg) before issuing
a pass. No handler registry is installed.

The [native method fixture](../../../../../tools/checks/acpi/method/fields/controllers/pci_method_words.omg)
requires all three address properties and checks the function, offset,
width and direction on every word. For the original TEST.RDWR call
inside MAIN, a wrong function stops before the write. A wrong read
offset or width stops after one accepted word. The original 0xa5
reply gives zero and changing that reply to 0xa4 gives AML Ones at
each Integer width.

In the iASL 20250404 `-oa` PCIWIDE fixture, PART writes 12 bits at
bit 12, converting 0x5123 and 0x7654 to 0xc123 and 0x76ab. Two further
reads return 0xabc. FULL uses AccessAs to write and read 0x12345678 at
0x44. Both results match ACPIExec 20250404 for revisions 1 and 2.
Changing the function on the sixth word or exceeding the DWord read
width leaves the access pending. GRAB requires a Global Lock, so the
script accepts no word for that field.

The pinned Rust test passed. ACPICA 20250404 returned zero after two accesses
to space 0x02 at each width. Its trace reports the space and count. The Rust
handler supplies the expected function, offset, direction, width and value.
No live PCI configuration access is involved.

The second fixture has a 12-bit locked field spanning the final two words of
a function. Its masks are 0xf000 and 0x00ff. Invalid alignment, a field that
extends past the function, a base of Ones, QWordAcc and SystemMemory all
leave the address method's invocation counter at zero.
[Native fixtures](../../../../../tools/checks/acpi/method/fields/controllers/pci_fields.omg)

## Loading an OEM definition block by name

A caller can supply `table_catalog::empty()` and register complete OEMx
definition blocks with `table_catalog::add`. Each of the 16 entries can hold
256 bytes including its header. Registration checks the signature, exact
length and checksum and copies the bytes. A Program retains the catalog when
another table is installed. The existing 16 installed blocks and 1,024 packed
TermList bytes still bound the resulting namespace.

A method's LoadTable searches in registration order. The signature and
nonempty OEM selectors are case sensitive. Empty OEM selectors match any ID.
A shorter selector matches a zero-padded header field. With a supplied
catalog, a miss returns Zero. A hit checks the selected namespace root,
installs the declarations and stores optional parameter data using AML Store.
The parameter can target an object declared by the new table. Only a successful
transaction publishes the table and returns Ones. Duplicate loads, missing
destinations and exhausted execution budgets leave the previous tables usable.
A caller without a catalog observes UnresolvedService.

The firmware preparer accepts a catalog before it starts the DSDT. A LoadTable
miss in a module statement, or in a method called by that statement, contributes
Zero to the suspended expression. The initializer resumes at the same AML
position with its remaining budget. A matching definition block is installed at its selected root. Each nested
initializer gets fresh locals and the remaining AML budget. The loader
reserves its source range and header before executing it, so an active table
cannot load itself. The parent resumes with its private bindings and the new
permanent definitions. A child failure discards the enclosing installation.

An iASL DSDT increments a counter while constructing the signature, stores the
lookup result, declares a name in the branch taken on Zero, and then performs a
second lookup as a standalone statement. With an empty catalog, ACPICA 20250404
reports 42 from the branch, one evaluation of the selector and a zero status.
[Module and method fixtures](../../../../../tools/checks/acpi/method/tables/catalog_loads.omg)

A second iASL DSDT calls a method which declares TEMP and loads a child
SSDT. That table doubles the counter and loads a grandchild which adds
sixteen and defines PLUS. The child then increments the counter once more.
ACPICA 20250404 and Cathedral report 24 to the caller, 19 for the counter,
Ones in the Load target, and 22 from PLUS. A repeated active image reports
InvalidTarget. The native test also exhausts a transaction's budget, checks
the original counter, then retries the same source unit. The catalog runner
admits a DSDT and fifteen nested OEM blocks in the sixteen source slots.
Requesting another block reports Capacity.
[Nested initializer and rollback fixture](../../../../../tools/checks/acpi/method/tables/nested_tables.omg)

The 524-byte DSDT calls a method in a 59-byte OEM1 definition block and
selects a second, 43-byte OEM1 by its table ID. ACPICA 20250404 returns 49 on
the first call, reports AlreadyExists on a duplicate, and returns Ones for
the second table. Loading into the system-bus scope returns 49. Parameter
assignment to the existing root counter returns 72. ACPICA reports NotFound
when a parameter names a newly declared object. Cathedral follows the
post-installation assignment order of ACPI 6.6 section 19.6.78. Its newly
declared integer receives 1 at the root or 12 under the system bus, so the
new method returns 44 or 55 respectively. The pinned Rust interpreter
reports LibUnimplemented on the catalog calls.
[Program fixtures](../../../../../tools/checks/acpi/method/tables/catalog_loads.omg)

## SystemMemory and SystemIO Field addresses

`linear_field_location::locate` resolves a normal named Field to the OperationRegion object captured when the table was loaded. It returns the space, declaring scope, inclusive native address interval, and the existing Field plan with each chunk's relative offset, bit mask, update rule and lock requirement. The inclusive last byte can represent the final byte of 64-bit memory. The x86 SystemIO profile accepts byte, word and dword accesses within ports 0 through 65535. SystemMemory also accepts qwords. Both check the complete declared region for address overflow and require native alignment. A Field may begin partway through a native word.

The pinned Rust `tests/normal_fields.rs` checks exact simulated handler calls. Its three original tables produce the following Cathedral results at both DSDT Integer widths.

| Table | Field A | Field B | Original simulated writes |
| --- | --- | --- | --- |
| Basic store and load | One word at memory 0x40000 | One word at 0x40002 | 0xa5a5 at both addresses |
| Narrow access | Two bytes at ports 0x40–0x41 | Two bytes at ports 0x42–0x43 | 0x5a followed by 0xa5 for each field |
| Unaligned field store | Bits 0–6 of the word at port 0x40 | Bits 7–14 of the same word | A Preserve read precedes each partial write. The values written are 0x0004 and 0x0204. |

With these tables the executing AML methods still report `UnresolvedRegion` on access. The existing PCI query shares the field-to-region lookup and keeps its own configuration-space limits and address methods. Bank and Index fields require their selector/data protocol. [Native tests](../../../../../tools/checks/acpi/method/fields/regions/linear_fields.omg)

## Embedded-controller Field offsets

The bounded linear Field query accepts effective ByteAcc on EmbeddedControl.
It checks the whole declared region against the 256-byte controller space,
then describes the byte offsets, masks and Preserve reads for the field.
AnyAcc and wider access types fail the controller width check. An access
request retains its declaring scope, access direction and lock requirement.
[ACPI 6.6 Field access types](https://uefi.org/specs/ACPI/6.6/19_ASL_Reference.html#field-declare-field-objects) · [Embedded controller address space](https://uefi.org/specs/ACPI/6.6/12_Embedded_Controller_Interface_Specification.html)

In the unmodified pinned `tests/thermal_zone.asl`, the five temperature methods
request reads of byte pairs 1–2, 3–4, 7–8, 9–10 and 11–12. Calling `_SCP(1)`
requests a one-bit Store at offset zero with one Preserve read. All six
observations passed with the isolated Program initializer at both Integer
widths. ACPICA 20250404 returned zero for the five simulated values and
read back one from MODE after `_SCP(1)`. The pinned Rust region paths
require a custom handler for EmbeddedControl.
[Pinned table](https://github.com/rust-osdev/acpi/blob/257aa561aa190f1cfe2de5d1a4f0af9d09ff1db5/tests/thermal_zone.asl) · [Pinned read and write paths](https://github.com/rust-osdev/acpi/blob/257aa561aa190f1cfe2de5d1a4f0af9d09ff1db5/src/aml/mod.rs)

With the standard firmware namespace, that complete 413-byte DSDT exceeds the
32-entry limit at TermList offset 0x13a. The public runner also exercised a
336-byte variant omitting the five unrelated `_TC1`, `_TC2`, `_TSP`, `_TZP`
and `_STR` declarations. A caller SSDT invoked the retained `_SCP` method.
The native regression uses a locked field spanning the final two controller
bytes and checks both masks, both Preserve reads and the outstanding lock.
[Regression fixture](../../../../../tools/checks/acpi/method/fields/controllers/controller_fields.omg)

## GenericSerialBus protocols and command values

The serial Field query describes one whole, byte-aligned virtual register
in a 256-byte GenericSerialBus region. Effective BufferAcc and a Connection
are required. The seven fixed access attributes and the three length-bearing
attributes map to the names in ACPI table 5.223. Both ExtendedAccessField
and the two-byte AccessField operands can encode a read length. The host
runner shows it for AttribBytes, AttribRawBytes and AttribRawProcessBytes.
[ACPI 6.6 §5.5.2.4.7](https://uefi.org/specs/ACPI/6.6/05_ACPI_Software_Programming_Model.html#declaring-genericserialbus-operation-regions)
· [AML FieldElement encodings](https://uefi.org/specs/ACPI/6.6/20_AML_Specification.html#accessfield)

Command-addressed protocols add the region base to the Field's absolute
byte offset, up to command 255. A second Connection continues the offset
within the Field declaration. A new Field declaration starts at the region
base. Quick and SendReceive have one commandless register at offset zero.
Raw protocols carry the encoded read length and omit the command byte.
The same query accepts the metadata from a read or a Buffer Store and
leaves handler execution at UnresolvedRegion. [Implementation](../../../../../source/platform/libraries/acpi/pipeline/regions/serial_field.omg)

An original 450-byte DSDT exercises all ten protocols. ACPICA 20250404
reported command addresses 20h, 21h, 22h, 28h, 29h and 2Ah, then 20h on
the new declaration. Its simulator reports internal handler offsets 2Bh
and 2Ch for raw accesses. The ACPI raw transfer sends no command byte.
The full table exceeds Cathedral's firmware-namespace entry budget.
A 326-byte version retains all the Field declarations and two query methods.
Both AML integer widths and a separate caller SSDT exercise the same fields.
The native suite also checks the last command, an overflow, compact lengths,
the region boundary and a missing Connection. [Native checks](../../../../../tools/checks/acpi/method/fields/controllers/serial_protocols.omg)

## SMBus field protocols and buffers

An SMBus OperationRegion packs the unshifted seven-bit slave address into
the high byte of its base and the initial command into the low byte. Its
length covers the remaining commands through 255. Each BufferAcc Field
occupies one byte-aligned virtual register. Quick and SendReceive use
register zero. Byte, Word, Block, ProcessCall and BlockProcessCall use the
initial command plus the Field's byte offset. SMBus gets its address from
the region itself. [ACPI 6.6 §13.2.3](https://uefi.org/specs/ACPI/6.6/13_System_Mgmt_Bus_Interface_Specification.html#declaring-smbus-operation-regions)

On a Buffer Store the interpreter retains the input bytes at the unresolved
access. The ACPI transaction buffer has a status byte, a length byte and
32 data bytes. Reads report the requested protocol and address. Completing
a transaction and returning controller status requires an SMBus handler.
[Field description](../../../../../source/platform/libraries/acpi/pipeline/regions/serial_field.omg)

With an initial command of 0x10 and a Field at byte offset 0x20, ACPICA's
simulated handler received the packed address 0x4230 for each of the five
command-addressed protocols. Quick and SendReceive reported 0x4200. The
native Word case retains all 34 input bytes and reads the original named
Buffer after both unresolved accesses. It also checks the last command for
slave 0x7F and rejects an out-of-range register or slave.
[Native regression](../../../../../tools/checks/acpi/method/fields/controllers/smbus_fields.omg)
