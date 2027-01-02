# Matrix hosting and app imports

[Platform guide](index.md) · [Specification](../../spec/README.md)

## World

[Source](../../../source/platform/libraries/matrix/world/)

Start at [main.omg](../../../source/platform/libraries/matrix/world/main.omg): `request` serves an authenticated child, `owner_command` and `source_command` serve the owning program, and [upstream.omg](../../../source/platform/libraries/matrix/world/upstream.omg) adopts a parent's poll. A World takes a grant from above, places up to five children, and routes attenuated input so no child sees past its grant. The same record serves both root adapters and nested matrices. Caller identity always comes from the receiving connection, never packet fields. Follow the [Matrix wire definitions](../../../source/platform/contracts/reference/matrix.omg) across the process boundary.

- [level.omg](../../../source/platform/libraries/matrix/world/level.omg): core state and rules—adopt a parent grant, place/revoke children, drop departed occupants, hit-test pointers (higher surface ranks win), cancel streams everywhere delivered, and move keyboard focus per group. A new parent epoch invalidates all placements and input bindings; a lost grant is not repaired by a later regrant alone.
- [geometry.omg](../../../source/platform/libraries/matrix/world/geometry.omg): grants, placements, and clipping to the parent's bounds and key mask.
- [children.omg](../../../source/platform/libraries/matrix/world/children.omg): per-child view state—an epoch advancing only when extent or keys change, child-local channel/group names, per-stream queues drained in order within a group and fairly across groups, POLL replies, binding directory with descriptions, child capacity cap, and per-pointer cursor preferences.
- [events.omg](../../../source/platform/libraries/matrix/world/events.omg): bounded per-stream FIFO (16 events plus one boundary slot, trailing-motion coalescing, overflow to CANCEL), packing each event into one word with sequence number and emitting channel descriptions before the first event.
- [description.omg](../../../source/platform/libraries/matrix/world/description.omg): checks bounded channel labels (valid controls and nonempty, canonically padded UTF-8 without control characters).
- [surfaces.omg](../../../source/platform/libraries/matrix/world/surfaces.omg): surface names and rank quotas—owners assign rank ranges inside the World's allowance; children create named surfaces (up to 64-rank ledger, bounded by owner grant); paint, image, cursor, and erase updates clip and translate upward. Retained updates replay after geometry changes, and retired surfaces owe erasures upward.
- [demand.omg](../../../source/platform/libraries/matrix/world/demand.omg): combines parent demand, child visibility, and pending owner frame requests to drive ticket-by-ticket frame handshakes.
- [input/main.omg](../../../source/platform/libraries/matrix/world/input/main.omg): admits streams into groups and tracks capture, buttons, held keys, descriptions, and positions. [input/pointer.omg](../../../source/platform/libraries/matrix/world/input/pointer.omg) hit-tests, selects on press, captures drags, and translates coordinates. [input/keys.omg](../../../source/platform/libraries/matrix/world/input/keys.omg) delivers to group focus under the child's key mask and suppresses keys held across focus switches.
- [input/registration.omg](../../../source/platform/libraries/matrix/world/input/registration.omg): owner-registered groups and channels (register, inject, select, retire). Retired names stay charged until every recipient consumes the boundary; groups free after their last channel, and names are never reused.
- [input/producer.omg](../../../source/platform/libraries/matrix/world/input/producer.omg): grants a child private channels in a private group (authenticated by connection and generation, with optional focus right), named by ordinal.
- [input/describe.omg](../../../source/platform/libraries/matrix/world/input/describe.omg): locks a channel's description before any recipient binds it. [input/cursor.omg](../../../source/platform/libraries/matrix/world/input/cursor.omg) resolves the active cursor for a stream. [input/capacity.omg](../../../source/platform/libraries/matrix/world/input/capacity.omg) turns capacity pressure into stream cancellation and reports headroom.
- [layout.omg](../../../source/platform/libraries/matrix/world/layout.omg): lets one owner-chosen controller move all live views atomically and lets the owner snapshot and reissue the controller's placement, surface range, and grant to a replacement. Preparing captures authority, parent grant, and child bindings without mutating them; preview translates content or stages clears; commit revalidates before applying. Callers own publication and rollback; these owner records are never child capabilities.
- [management.omg](../../../source/platform/libraries/matrix/world/management.omg): delegates one sibling slot to a manager—queries mint a ticket bound to that exact task and connection to authorize termination.
- [launches.omg](../../../source/platform/libraries/matrix/world/launches.omg): stores bounded launch receipts local to the recording endpoint and exact child handle.
- [names.omg](../../../source/platform/libraries/matrix/world/names.omg): separates locally registered names from inherited ones.
- [batch.omg](../../../source/platform/libraries/matrix/world/batch.omg): one bounded presentation batch per connection (64 entries, matching the wire cap so nested multi-app relays never hit a tighter limit): BEGIN opens a revision, updates stage once per surface with sealed image payloads, COMMIT publishes or repeats the last revision, and errors poison the batch. Owners release payloads before clearing; transfer and retirement share this bound.
- [scopes.omg](../../../source/platform/libraries/matrix/world/scopes.omg): subtree storage delegation—binds a child's storage link to a source and scope object, exposes a binding revision, authenticates and stamps requests, and folds two-word scopes after one cached upstream read-only containment check.

The host program chooses placement, slots, and lifecycle; World enforces attenuation using only reference protocol contracts with zero syscalls. The [independent matrix](../distribution/labs/matrix.md#independent-omega-matrix) is its first consumer. Callers must size their stack for `World` (the stock matrix sets its stack in its native package).

The [hosted FIFO test](../../../tools/hosted/matrix/world) queues a pointer event, reads it back, checks coordinates, view epoch, channel, and group, and exercises the full World package. Run from the Cathedral root:

```sh
omega packages update --project tools/hosted/matrix/world --target linux_x86_64
omega run --target linux_x86_64 tools/hosted/matrix/world/build.omg
omega build --target linux_x86_64 --build-dir build/matrix-world-test tools/hosted/matrix/world/build.omg
build/matrix-world-test/omega-program
```

## Declared services

[Source](../../../source/platform/contracts/imports/)

Start at [main.omg](../../../source/platform/contracts/imports/main.omg). `decode` validates the complete bounded record;
`bind` matches up to four typed `Import` records against an owner's offered mask.
[types.omg](../../../source/platform/contracts/imports/types.omg) owns the boundary values. Matching returns a `Binding`:
success and the matched mask, malformed declaration, missing required interface,
or incompatible required version. Refusals retain the relevant contract ID;
they publish no binding.

Decoding descends into [record.omg](../../../source/platform/contracts/imports/record.omg) for the header, all active entries
and unused zero padding. Its initialized 168-byte input and explicit length cover
the existing 144-byte `CTHIMP01`/`02`/`03` records and 168-byte `CTHIMP05` profile.
Other lengths and versions refuse. The header constants encode those ASCII names
as little-endian words. Broker startup, channel/descendant demand and optional
page/surface demand are decoded metadata, never authority. Reserved bits, excess
entries, non-boolean required flags, malformed intervals and duplicates refuse.
Only use the output when `decode` returns true, and only its first `count` entries.

Known interfaces currently have version 1. Unknown optional interfaces remain
absent; unknown required interfaces refuse. A composite mask is not an interface
identity. Duplicate identities and invalid version intervals are malformed.
Matching keeps the reference's ordered refusal behavior; image decoding validates
all declaration syntax separately before admission.

This package has no distribution dependency, process identity, allocation or
endpoint lookup. A matched bit says only that the supplied offer satisfies that
declaration. Actual authority and provider behavior remain separate. The API uses
typed records; the stock matrix's temporary native packet is not this contract.

The [capability request rules](../../spec/execution/components_and_matrices.md#capability-requests)
also cover requests made after startup. The `required` bit governs launch
admission. It encodes neither prompt timing nor a user's approval.

The stock Matrix offers interaction and storage, and workspace or user slots may
also offer playback (contract 32, version 1). A playback grant authorizes stream
operations on the existing broker connection. Brokered startup may additionally
offer input production. Capture is available through other hosts. Programs
without a declaration keep their original two required interfaces. See the
[stock import policy](../../../source/distribution/matrix/service/children/launch/imports.omg).

Service record discovery starts at [image.omg](../../../source/platform/contracts/imports/image.omg). `begin_image` and
`advance_image` request bounded byte spans from one immutable image, then return
absent, found or malformed. The caller supplies each requested span exactly.
Terminal scans refuse further replies.

For [CTHIMG01](../../../source/kernel/contracts/executable.omg) the first read
establishes the target, ABI, stack and both region bounds. A second read
at the start of the read-only region identifies the mandatory record.
The owner reads the full declaration from that same image. A missing
record or one extending into passive artwork fails discovery.

For ELF the scanner checks the ELF64 header and
the complete table of at most 16 program headers, inspecting read-only load
segments for a supported record and noting the stack size a `PT_GNU_STACK`
header declares, which a funder reads from the scan beside the record. Unknown
versions, duplicate records, truncated ranges and overflow refuse, including
bad segments after an earlier match. This is declaration discovery, not the
kernel's executable validation.

The [manifest tool](../../../tools/packaging/user/manifest/build.omg) encodes
the declaration. The Matrix supplies checked reads from the sealed mapping.
Its [declaration adapter](../../../source/distribution/matrix/process/children/launch/declaration.omg)
unpacks bytes and publishes metadata only after full validation. Discovery does
not substitute for content validation. Host tests in
[matrix-policy-test](../../../tools/hosted/matrix/policy/main.omg)
verify versions, optionality, duplicates, unknown identities, record forms,
truncation, metadata, ELF boundary failures, and reply sequencing. This is
implementation evidence for the existing bounded protocol, not a new manifest format.

## Native app requests

A native app starts with a borrowed [kernel gate](../../../source/platform/libraries/user-runtime/kernel.omg).
Its [runtime](runtime.md) reads the startup environment and establishes
the owner connection. Follow [service acquisition](../../../source/platform/libraries/user-runtime/services/acquire.omg)
to see how the app uses its granted connector. The [connection state machine](../../../source/platform/libraries/user-runtime/connection/main.omg)
handles setup, exchange and release. A service declaration alone grants
no authority.

[Signal](../../../tools/packaging/examples/signal/main.omg) shows a complete
entry point in a separate [app workspace](../../tools/packaging/programs.md#build-in-a-separate-workspace).
