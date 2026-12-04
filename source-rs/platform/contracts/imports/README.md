# Declared service imports

Start at [imports.rs](imports.rs): it matches a program's requested imports against the
services its owner offers. [image.rs](image.rs) finds the declaration inside sealed ELF
bytes. This contract imports no implementation and adds no kernel service names, lookup
syscalls, or PID-based checks. The
[bootstrap lookup](../../../../wiki/spec/execution/components_and_matrices.md#scoped-application-bootstrap)
returns only the caller's launch-authorized broker connection and never parses these
records; the startup-endpoint plumbing below must still migrate.

A declaration is a request limit, not a grant. Each entry specifies a contract, an
inclusive wire-version range, and required/optional status. The owner decides actual
grants: missing or incompatible required imports block launch before reservation or
spawn; optional imports stay absent; undeclared services are withheld. Bound services can
still fail or be revoked later—startup compatibility does not guarantee availability or
correct provider behavior.

The [component/matrix ownership contract](../../../../wiki/spec/execution/components_and_matrices.md)
defines parent ceilings and supplied-service rules. The Rust format below is bounded
implementation evidence, not the final manifest or matrix config schema.

## Current bounded representation

The stock matrix decodes records and matches declarations in
[Omega](../../../../source/platform/contracts/imports/README.md) via distribution
adapters. This Rust crate holds the wire layout, ELF locator, and independent parser and
matcher oracle for other Rust hosts. `record_from_elf` returns raw bytes without
validating them; callers must decode before matching or reading resource fields.
`from_elf` runs full Rust decoding for other hosts. Matching creates no rights.

`service_imports!` emits `CTHIMP01`; `service_bootstrap!` emits `CTHIMP03` for
[scoped acquisition](../services/README.md) and resource limits. `CTHIMP02` remains
accepted. Each has a header plus four records of four little-endian u64 words: contract,
min version, max version, and required (0/1), with unused entries zeroed. The linker
places this 144-byte record first in the read-only PT_LOAD segment so stripping debug or
section headers keeps it inside the sealed code object. The kernel validates the ELF
independently and ignores this record.

Implemented contracts (all wire version 1): INTERACTION (1: local input, surfaces, wake),
STORAGE (2: scoped object store), INPUT_PRODUCER (4: explicit input injection), and
CAPTURE (8: explicit masked capture). Those bits form the offer/withhold mask. `ALL`
offers interaction and storage; `SUPPORTED` includes production and capture without
granting either by default—both require brokered startup, an owner offer, and a
declaration. Unknown optional contracts are ignored; unknown required ones refuse launch.
This is not yet an extensible endpoint table or the final component manifest.

For stored programs,
[matrix admission](../../../distribution/matrix/service/children/admission.rs) maps the
sealed image, resolves imports, unmaps it, then reserves and installs only selected
connections. Owner `LAUNCH_IMPORTS` sets the offer mask for future launches in a slot. A
child's `LAUNCH` can narrow offers, never widen them. Code reads use the launcher's
realm; granting storage binds the child to its own subtree. No-storage launches receive
no storage endpoints or binding, and storage calls on the interaction endpoint fail.

Legacy startup uses a five-endpoint bundle: interaction pair, wake receiver, and optional
storage pair (three endpoints without storage, five with it).
[Runtime views](../../libraries/user-runtime/matrix/matrix.rs) expose required pairs or
`OptionalConnections` with an `Option` storage pair. Broker startup instead gives one
request/reply pair and transfers approved service endpoints on request. The compiler
checks view types, not whole-program reach or the honesty of arbitrary declarations.

Old binaries without a record use the **explicit legacy declaration** (interaction and
storage both required), keeping saved realms working without assuming old code handles
missing storage; withholding storage refuses them. Boot and catalogue lab launches keep
explicit wiring and do not enforce this store-launch rule. Legacy headless matrices still
multiplex storage onto interaction under a scoped binding, which withholding denies too.

## Visible proof

Notes and Colors use scoped acquisition in F5. Notes works without storage (keeping
editing and dirty-close protection); Colors requires it. The old launcher STORAGE toggle
is gone. `--service-imports undeclared` and `--service-imports incompatible` test
disposable Notes manifests without storage while Colors keeps persistence. No runtime
call can widen what was resolved from the sealed record.

Host tests check parsing, version matching, unknown contracts, missing required/optional
services, malformed records, and truncated ELFs. `desktop_test.py` checks the desktop and
cold reopen; `--matrix-storage-test` checks owner offers, child narrowing, refused
widening, retry, realm confinement, and revocation. Service discovery, lazy activation,
dynamic grants, and final manifest persistence remain separate work.

`CTHIMP03` packs import count in header bits 0..7, requested channels in 16..31, and
requested descendants in 32..47 (other bits zero). `service_bootstrap!(imports)` requests
zero channels/descendants; `service_bootstrap!(imports, channels, descendants)` sets
explicit limits. Stock admission grants the minimum of request and owner offer—these are
caps, not required minima, and add no services or executables, keeping leaf apps from
reserving a whole matrix's budget. Older formats keep owner-selected resource defaults.

`CTHIMP05` appends three little-endian u64 words after the 144-byte record: private
pages, reader pages, and surface demand, with the same header as `CTHIMP03` and brokered
startup. Retired positional `CTHIMP04` is rejected rather than treated as a broker. All
five resource fields are required minima here: stock admission refuses an insufficient
offer before spawn. Resource requests never widen imports, storage scope, CPU limits, or
code grants, and the owner still enforces conserving budgets. Earlier formats keep their
existing behavior.

The installed Nested program uses `CTHIMP05`. It is the same stock matrix binary;
`desktop-host` adds only this funding request so launching into an app slot does not give
it a leaf app's share. What the matrix runs still comes from its realm, not its build or
arguments, and environment authentication stays unchanged.
