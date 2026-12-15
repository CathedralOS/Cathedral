# Native Cathedral executables

## Representation and compatibility

Cathedral owns its long-term executable format and the execution ABI between
a native program and its environment. This covers applications, matrices
and platform services. Firmware entry and kernel boot images are outside
this contract.

ELF is a transitional encoding. Cathedral makes no permanent compatibility
commitment to ELF headers, linker conventions or file layout. The program
image and its launch requirements must remain expressible independently of
those details. A toolchain may continue to use ELF internally.

An installed Cathedral system, a nested matrix and a conforming foreign host
must be able to use the same compiled artifact without relinking. This
requires support for its encoding, instruction set, CPU features and Cathedral
ABI. Each launch remains subject to local admission policy and available
grants. The host supplies the Cathedral ABI even when its own applications
use a different ABI. Cross-architecture execution requires separate support.

## Validated program image

Every supported encoding must describe the same facts, either directly or
through bound metadata. The execution boundary checks the target instruction
set, CPU features and ABI version. It validates each region's access rights,
initialized bytes and zero-filled extent, checks that the entry point lies
in executable code and verifies the stack and startup requirements.

Malformed ranges, incompatible targets and unsupported encodings fail before
any program code runs. The mapped bytes must come from the validated backing.
Private writable state belongs to the instance. The choice of decoder cannot
weaken [program isolation](isolation.md).

## Launch requirements and authority

Admission binds the image to its manifest, including resource requirements,
requested capabilities and required or optional service imports with their
version ranges. These declarations confer no authority. The launching owner
sets the ceiling for each instance within its own grants. A broker resolves
imports through [scoped application bootstrap](components_and_matrices.md#scoped-application-bootstrap).

The execution boundary establishes the
[native gate](components_and_matrices.md#native-gate-issuance-and-hosted-execution).
Two launches of identical code may observe different clocks, providers or
virtual objects. Neither the encoding nor the code's identity selects a
provider or entitles the instance to the enclosing machine's resources.

## Changing encodings

Installation binds the executable to immutable, content-addressed objects.
Re-encoding a release changes the affected content references. The new
artifact must pass admission before publication, even if its program version
and entry point are unchanged. A failed conversion leaves the previous
selection usable. Existing instances retain their original backing under
[installation and component-owned activation](updates.md).

## Experimental x86-64 encoding

[CTHIMG01](../../../source/kernel/contracts/executable.omg) is the first
single-file implementation of this contract. The conventional suffix is
`.cxe` (Cathedral executable). Earlier `.cth` files use the same bytes.
The loader dispatches by magic. A rename changes neither admission nor
service authority. This version covers the fixed-address
Omega x86-64 app profile. Toolchains can still use ELF internally. Other
ISAs, writable initial regions, dynamic linking and relocations require
a different profile or encoding.

The header consists of eight unsigned little-endian 64-bit words.

| File offset | Meaning |
| --- | --- |
| 0 | Eight ASCII bytes `CTHIMG01` |
| 8 | Target 1, the baseline Cathedral x86-64 instruction set |
| 16 | Startup and gate ABI 1 |
| 24 | Exact file length including the two resource slots |
| 32 | Absolute address of the first instruction |
| 40 | Stack size in pages, from 1 to 256 |
| 48 | Initialized code size in bytes, strictly positive |
| 56 | Initialized read-only size in bytes, at least 144 |

A page is 4096 bytes. Producers clear the rest of the header page. The
loader leaves the entire header page unmapped. Code starts at file offset
4096 and maps read/execute at `0x0000008000000000`. Read-only data starts
at the next page boundary after the last code byte and maps read-only,
non-executable, at the same displacement from the code base. The two
regions together occupy at most 496 pages after rounding. Only initialized
bytes enter the mapping. The loader zeroes each partial page's tail.
The entry point must lie inside the initialized code. The stack is private
and non-executable. All other target and ABI values are reserved.

The read-only region starts with one complete
[service declaration](../../../source/platform/contracts/imports/record.omg).
The [platform reader](../../../source/platform/contracts/imports/image.omg)
checks its extent against this region. An unknown or missing declaration
fails discovery. No legacy default applies. The kernel validates geometry
independently of service selection.

Exactly 64 unmapped bytes follow the initialized read-only region. The
first 32 carry an optional `CTHICO01` and the final 32 an optional
`CTHTIT01` in the [catalogue format](../../architecture/distribution/apps/chooser.md#launcher-presentation-records).
Producers zero absent slots. Malformed decorations confer no authority
and can be ignored. A file must end there. A kernel code object can
also have exactly the final page's allocation padding. The decoder
uses the logical file length in either case.

The [Omega user linker](../../../tools/omega-user/README.md#build-a-cathedral-executable)
can produce this layout directly from the entry, component and imports.
The [packager](../../../tools/elf-trim/README.md#build-a-cathedral-image)
checks that both initialized regions retain their original addresses and
contents. It generates no executable instructions. A successful conversion
supplies neither a signature nor proof of program behavior. The installed
object covers the entire resulting file, including the passive slots.
Longer-term object boundaries, relocations and admission evidence remain
open.
