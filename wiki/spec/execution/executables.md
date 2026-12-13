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

This contract leaves the binary layout, object boundaries, relocation
scheme and representation of admission evidence open.
