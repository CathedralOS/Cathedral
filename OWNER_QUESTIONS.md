# Owner questions

Only unresolved owner-level Cathedral semantic, compatibility, architecture,
or trust decisions belong here. Settled decisions live in the
[specification](wiki/spec/README.md); implementation work and deliberately
deferred research do not.

Before adding a question:

1. Name the concrete product or implementation requirement that is blocked.
2. Cite the specification owners and machine-readable contracts checked and
   found silent.
3. Separate the owner choice from ordinary engineering or extraction work.
4. State the viable choices, their invariant and compatibility consequences,
   and a recommended answer.

A missing specification page is not by itself an owner question. Neither is an
implementation difficulty. Record design conflicts and oddities as they are
encountered when they expose an owner choice affecting an active requirement
or architecture boundary. Ordinary documentation corrections can be fixed
directly; recommendations here remain proposals until accepted.

Questions are a mutable decision queue, not stable contract identities. Code,
tests, and settled documentation must cite the specification clause produced by
the answer rather than an owner-question number. Resolving a question updates
the specification and affected source contracts in the same change, then
removes the question. Git retains the discussion history.

Existing `Key Questions` and `Open Questions` in design chapters are design
inventory. They are not automatically owner questions under this narrower
standard.

## Open questions

### What may a replacement Files app discover by default?

The [Windows Files panel](tools/native-desktop/UTILITIES.md) already
receives saved Notes from its owner. It can send one approved revision
to a new instance. Moving that workflow to an independently replaceable
Files app on the guest requires deciding what it can list *before* the
user picks a document. Even names, counts and previews reveal information.
Saving a file in Folio currently leaves it private to that installation.

[Supplied services and storage](wiki/spec/execution/components_and_matrices.md#supplied-services-and-storage)
separates a launch from its grants and forbids making requests as a child.
[Hierarchy metadata](wiki/spec/storage/realms_and_objects.md#names-and-media-types-are-hierarchy-metadata)
limits enumeration to an authorized view. The [Storage wire contract](source/platform/contracts/storage/storage.omg)
provides scoped `ENTRIES`, `PUBLISH` and `COPY`. The
[reference interaction contract](source/platform/contracts/reference/main.omg)
defines no default document audience. Neither contract designates ordinary
private saves as documents for a sibling to discover.

* **Export on demand.** The source app offers a selected revision to the
  owner. Files cannot browse it while the source is closed unless the user
  previously exported a copy. Existing private collections stay private.
* **A separate Documents realm.** The user grants Files a view of this
  collection. Apps explicitly publish there, so Files can browse it after
  they close. The grant exposes the collection to the chosen Files program
  until revoked. Existing private records need an explicit copy to appear.

**Recommendation** — use a separate, optional Documents realm for browsing,
with one-time exports for individual transfers. Give neither Files nor the
destination implicit access to app-private collections. Keep the current
Windows panel scoped as it is until the guest default is settled. Layout,
CXE admission and delivery of an already authorized copy can proceed
independently.
