# World

Start at [main.omg](main.omg): `request` serves an authenticated child, `owner_command` and `source_command` serve the owning program, and [upstream.omg](upstream.omg) adopts a parent's poll. A World takes a grant from above, places up to five children, and routes attenuated input so no child sees past its grant. The same record serves both root adapters and nested matrices. Caller identity always comes from the receiving connection, never packet fields. Wire definitions live in `source-rs/platform/libraries/matrix/world/`.

- [level.omg](level.omg): core state and rules—adopt a parent grant, place/revoke children, drop departed occupants, hit-test pointers (higher surface ranks win), cancel streams everywhere delivered, and move keyboard focus per group. A new parent epoch invalidates all placements and input bindings; a lost grant is not repaired by a later regrant alone.
- [geometry.omg](geometry.omg): grants, placements, and clipping to the parent's bounds and key mask.
- [children.omg](children.omg): per-child view state—an epoch advancing only when extent or keys change, child-local channel/group names, per-stream queues drained in order within a group and fairly across groups, POLL replies, binding directory with descriptions, child capacity cap, and per-pointer cursor preferences.
- [events.omg](events.omg): bounded per-stream FIFO (16 events plus one boundary slot, trailing-motion coalescing, overflow to CANCEL), packing each event into one word with sequence number and emitting channel descriptions before the first event.
- [description.omg](description.omg): checks bounded channel labels (valid controls and nonempty, canonically padded UTF-8 without control characters).
- [surfaces.omg](surfaces.omg): surface names and rank quotas—owners assign rank ranges inside the World's allowance; children create named surfaces (up to 64-rank ledger, bounded by owner grant); paint, image, cursor, and erase updates clip and translate upward. Retained updates replay after geometry changes, and retired surfaces owe erasures upward.
- [demand.omg](demand.omg): combines parent demand, child visibility, and pending owner frame requests to drive ticket-by-ticket frame handshakes.
- [input/main.omg](input/main.omg): admits streams into groups and tracks capture, buttons, held keys, descriptions, and positions. [input/pointer.omg](input/pointer.omg) hit-tests, selects on press, captures drags, and translates coordinates. [input/keys.omg](input/keys.omg) delivers to group focus under the child's key mask and suppresses keys held across focus switches.
- [input/registration.omg](input/registration.omg): owner-registered groups and channels (register, inject, select, retire). Retired names stay charged until every recipient consumes the boundary; groups free after their last channel, and names are never reused.
- [input/producer.omg](input/producer.omg): grants a child private channels in a private group (authenticated by connection and generation, with optional focus right), named by ordinal.
- [input/describe.omg](input/describe.omg): locks a channel's description before any recipient binds it. [input/cursor.omg](input/cursor.omg) resolves the active cursor for a stream. [input/capacity.omg](input/capacity.omg) turns capacity pressure into stream cancellation and reports headroom.
- [layout.omg](layout.omg): lets one owner-chosen controller move all live views atomically and lets the owner snapshot and reissue the controller's placement, surface range, and grant to a replacement. Preparing captures authority, parent grant, and child bindings without mutating them; preview translates content or stages clears; commit revalidates before applying. Callers own publication and rollback; these owner records are never child capabilities.
- [management.omg](management.omg): delegates one sibling slot to a manager—queries mint a ticket bound to that exact task and connection to authorize termination.
- [launches.omg](launches.omg): stores bounded launch receipts local to the recording endpoint and exact child handle.
- [names.omg](names.omg): separates locally registered names from inherited ones.
- [batch.omg](batch.omg): one bounded presentation batch per connection (64 entries, matching the wire cap so nested multi-app relays never hit a tighter limit): BEGIN opens a revision, updates stage once per surface with sealed image payloads, COMMIT publishes or repeats the last revision, and errors poison the batch. Owners release payloads before clearing; transfer and retirement share this bound.
- [scopes.omg](scopes.omg): subtree storage delegation—binds a child's storage link to a source and scope object, exposes a binding revision, authenticates and stamps requests, and folds two-word scopes after one cached upstream read-only containment check.

The host program chooses placement, slots, and lifecycle; World enforces attenuation using only reference protocol contracts with zero syscalls. The [independent matrix](../../../../distribution/lab/matrix-composition/README.md) is its first consumer. Callers must size their stack for `World` (the stock matrix sets its stack in its native package).

The [hosted FIFO test](../../../../../tools/omega-user/matrix-world-test) queues a pointer event, reads it back, checks coordinates, view epoch, channel, and group, and exercises the full World package. Run from the Cathedral root:

```sh
omega packages update --project tools/omega-user/matrix-world-test --target linux_x86_64
omega run --target linux_x86_64 tools/omega-user/matrix-world-test/build.omg
omega build --target linux_x86_64 --build-dir build/matrix-world-test tools/omega-user/matrix-world-test/build.omg
build/matrix-world-test/omega-program
```
