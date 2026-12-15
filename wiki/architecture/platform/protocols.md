# Service protocols

[Platform guide](index.md) · [Specification](../../spec/README.md)

## Matrix Bootstrap and Resource-Offer Contract

[Source](../../../source/platform/contracts/bootstrap/)

Shared wire constants, declared-import contract identifiers, bounded ring layout,
status codes, and checked one-shot immutable payload validation for
launch-established Matrix connectors and resource offers.

- `bootstrap.omg` defines the versioned ring framing, declared contract IDs,
  offer kinds, status codes, and pure checksum/validation helpers without
  depending on any implementation.

## Connection Contract

[Source](../../../source/platform/contracts/connection/)

The module defines the
local shared request/reply transport handshake constants, attachment kinds,
typed-grant correlation ID codec, and 80-byte frame encoder/decoder.

This package describes wire boundaries only and imports no implementations.

## Cathedral Self-Coordination Contract

[Source](../../../source/platform/contracts/coordination/)

Shared protocol constants, restriction bitmasks, endpoint validation, and
status codes for scoped self-coordination between related application instances
(`wiki/spec/communication/ipc.md#scoped-participation-and-identity`).

## Services Acquisition Contract

[Source](../../../source/platform/contracts/services/)

Defines scoped service-part acquisition packets and ceiling-checked selection
against resolved `cathedral_service_imports` grants.

This package describes wire boundaries only and imports no implementations.

## Matrix Contract

[Source](../../../source/platform/contracts/matrix/)

The module defines the
local-world 64-byte packet opcodes, tagged-poll correlation helpers,
multiplexed input event decoders, and packed `PRESENT_RECTS` rectangle codecs.

This package describes wire boundaries only and imports no implementations.

## Stock wire bindings

[Source](../../../source/platform/contracts/reference/)

[main.omg](../../../source/platform/contracts/reference/main.omg) names the wire subset used by installed Omega apps.
[matrix.omg](../../../source/platform/contracts/reference/matrix.omg) adds request families for the stock Omega matrix router.
[display.omg](../../../source/platform/contracts/reference/display.omg) names the compositor's six-word frames a root matrix
presents through.
[services.omg](../../../source/platform/contracts/reference/services.omg) names service acquisition and the provider's
selection among preallocated rights, mirroring the Rust services contract.
These are separate imports so matrix operation names do not collide with app host
commands. These declarations import no providers and expose no authority.
For changes to these bindings, check rectangle unpacking, input events,
storage attachment scopes and owner-only routing with their consumers.
These experimental values are not a commitment to the final specified input,
rendering or application bootstrap wire formats.

The storage leaves validate [directory rows](../../../source/platform/contracts/reference/storage/entries.omg) and
[canonical metadata](../../../source/platform/contracts/reference/storage/metadata.omg), name the
[operations](../../../source/platform/contracts/reference/storage/operations.omg) a delegated child may issue, and carry
the [scope stamping and hop deadline](../../../source/platform/contracts/reference/storage/scope.omg) a matrix applies on
the way to the provider. [Timing](../../../source/platform/contracts/reference/storage/timing.omg) mirrors
the provider/client deadline separation; the actual chooser process fixture
compares emitted deadlines against the Rust constants. Equal provider/client
expiry would retire nested links before the root can report a storage failure.

## Console Byte-Stream Contract

[Source](../../../source/platform/contracts/console/)

Pure wire boundary for Cathedral's userspace console byte streams
(`wiki/spec/execution/components_and_matrices.md#standardized-console-byte-streams`).

Defines the three `CONSOLE_STREAMS` service parts (`PART_STDIN = 0`,
`PART_STDOUT = 1`, `PART_STDERR = 2`), per-stream launch attachment masks, and
the fixed 8-word (64-byte) unidirectional IPC message codec (`DATA`, `EOF`,
`CLOSED`, up to 48 payload bytes per message). This contract has zero reaches
and depends on no implementation.
