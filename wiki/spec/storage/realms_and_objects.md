# Realms and objects

| Field | Value |
| --- | --- |
| Contract status | Current |
| Specification coverage | Partial |
| Implementation coverage | Partial |
| Last reviewed | 2026-10-25 |

## Scope

Following the owner's 2026-10-18 decisions, this contract defines independent
copies, path-based persisted references, queryable hierarchy metadata, and the
split between hierarchy and stored backing. It leaves internal object IDs, alias
semantics, and the production disk format open.

## Hierarchy and backing

The hierarchy holds the visible layout and references to content; backing stores
the underlying records and bytes. Hierarchy records may live in the object store
too, without collapsing namespace edges, physical placement, and access
authority into one concept.

An ordinary copy is independent. Copy-on-write is the default sharing model for
persistent hierarchy and content: copies may share backing, but writing through
either view must leave the other view intact. The original has no special right
to overwrite backing still used by a copy, and a clone does not follow later
source edits or template updates just because it came from them.

An implementation may initially share immutable hierarchy records under
independent roots and replace only records along changed paths instead of
eagerly copying all backing. That does not promise constant-time cloning:
authority, accounting, identity representation, and durable publication each
carry their own costs. Physical sharing grants no new authority. The
[deletion contract](deletion_and_erasure.md) keeps backing hidden and preserves
independent references. Sharing must honor encryption and retention obligations;
this contract picks no cross-realm cryptographic scheme.

## Names and media types are hierarchy metadata

Names live on entries in the parent hierarchy. Declared media or content type
also lives on the entry's hierarchy metadata, not as a global property of shared
content backing. Independent entries can label the same bytes differently, and
changing a name or declared type updates hierarchy state without altering the
file content. Because hierarchy records may be hashed and stored, metadata edits
can change their hashes.

Content type is a structured field that the database can index and filter, so
finding entries by media type never requires parsing every filename or opening
every content body. That enables efficient type queries inside the caller's
authorized view without promising latency bounds, an index layout, or a query
language. Query results and counts must obey metadata visibility; indexes must
never let callers enumerate other realms.

Filename extensions are conventions, not the source of truth for declared type.
Importers, downloaders, and explorers may infer a type from an extension or
content and write metadata when authorized. Keeping extensions and type metadata
in sync is program policy, not an implicit storage rename. An unknown or missing
type never makes an extension authoritative. This contract freezes neither the
type vocabulary nor the unknown-value encoding.

Declared type states intended interpretation; it never proves the bytes are
valid or grants execution or other authority. Consumers still validate formats
and operations. Entries may hold both content and children: media type imposes
no file-versus-folder split, and a matrix is an ordinary program rather than a
special storage kind.

## Paths and copied configuration

Ordinary persisted references, including matrix startup configuration, use paths
resolved within a supplied authorized storage view. The consuming interface
defines the path's base; path resolution can never escape the granted view or
fall back to an ancestor or global namespace.

Copying preserves path strings as written, and a copied environment resolves
them inside its own supplied view. Copying one file never pulls in every target
its contents mention, rewrites its paths, or grants access outside the
destination view. If a target is absent there, lookup fails. Copy does not parse
arbitrary payloads or repair their dependencies.

A path names a location, not a permanent object identity. Moving or renaming its
target can break a saved reference; the owner or application must update the
path to follow the move. A later lookup at that path resolves whatever entry now
sits there, subject to access and operation checks. Already-open handles need
not retarget when a path changes.

A granted realm exposes no enclosing parent or universal root, though the
service may keep private reverse links internally.
[Change watches](change_watches.md) bind to the authorized object instance
rather than a path. Moving the watched root itself is invisible inside its
rooted view; old and new parents see only edges they are authorized to observe.
Independent copies stay independent watch subjects even when sharing backing.

Stable persisted IDs or GUIDs that follow moved objects are deferred and are not
needed for this path model. Internal object numbers and transient handles are
implementation details that grant no ambient access.

## Replacement, exclusive use and reclamation

The initial implementation direction uses immutable backing with replacement
writes. In-place reuse for exclusively held backing is optional, never required
copy behavior. Any in-place reuse must preserve all retained views and crash
consistency. A single visible namespace reference does not prove exclusive use:
snapshots, retained history, and active readers may still depend on the old
state, and concurrent acquisition must stay safe. Modified content must never
keep its previous content digest.

Backing becomes eligible for reclamation only when no retained view or live
consumer needs it. This contract chooses neither reference counting nor
reachability tracing. An unreachable record awaiting cleanup is not a promised
recycle bin; recoverable trash must explicitly retain the state it promises to
recover.

## Exclusions

Stable identity across views, aliases, and cross-realm mutable sharing are
deferred. This contract requires neither fresh internal IDs for every copied
descendant nor unchanged IDs scoped to each view. It introduces no live
inherited view with local overrides and no automatic managed-update policy. Any
future managed updates need separate authorized enrollment and editing rules;
ordinary clones do not enroll themselves.

Metadata encoding, type vocabulary, exact path syntax and name comparison,
encryption domains, retention budgets, and full snapshot and reclamation
protocols fall outside this partial contract.

## Implementation evidence

The [Rust object store](../../../source-rs/platform/libraries/database-objects/README.md)
implements independent copies sharing immutable manifests and chunks. Subtree
copy allocates new numbered objects and metadata per descendant rather than
sharing hierarchy roots. It implements bounded exact names and media types on
edges, atomic index updates, scoped relative-path lookup, and indexed
direct-child type filtering. The Rust wire protocol exposes these operations,
and extensions supply neither types nor execution authority. Named creation
publishes initial content, hierarchy metadata, and indexes in one transaction
and refuses the whole operation on name collision. Callers reconcile an
ambiguous reply by path inside the same authorized view before taking further
action; ambiguity never grants authority to overwrite whatever occupies that
name. Host tests cover independent edits, shared content, subtree copies, index
rollback, and bounded reclamation with retained pins. Pins retain content
revisions, not complete historical hierarchy metadata. The desktop proof uses
names and a persisted launcher path: renaming the launcher works once the path
is updated, and a missing path falls back to user selection.

The [storage protocol](../../../source-rs/platform/contracts/storage.rs) exposes
these bounded operations. The [storage proposal](../../proposals/0002_dbfs_storage_foundation.md)
and [filesystem design](../../design/part_4_storage/00_filesystem_as_database.md)
hold the broader candidate representation and design.
