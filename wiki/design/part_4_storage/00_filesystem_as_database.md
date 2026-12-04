# Chapter 00: Filesystem as Database

> Cathedral models storage as a transactional object graph exposed through capability-rooted realms. Committed changes are permissioned and observable; history and replay depend on explicit retention guarantees.

## Design status

The [storage contract](../../spec/storage/realms_and_objects.md) requires symmetric copy-on-write, separates directory hierarchy from backing storage, and uses paths within a supplied view for stored references. Names and explicit media types are queryable directory metadata; filename extensions are not authoritative types. Stable persisted IDs and aliases are deferred, so the internal identity schemes below remain candidates.

This chapter describes product semantics, not an accepted storage engine or on-disk format. The [storage foundation proposal](../../proposals/0002_dbfs_storage_foundation.md) separates settled direction from open experiments and evidence still needed. The Rust private catalog proves a bounded transaction and recovery path, and the host chunk-layout lab measures storage costs; neither implements this full chapter. The accepted [change-watch contract](../../spec/storage/change_watches.md) governs live watches and durable capture, separate from keeping old file bytes. [Atomic batches](../../spec/storage/atomic_batches.md) define explicit revision checks and all-or-nothing writes without waiting for general query-aware isolation. [Deletion and erasure](../../spec/storage/deletion_and_erasure.md) define reference-scoped retention policies and cryptographic erasure guarantees. Physical sharing stays hidden, and Cathedral has not yet chosen a cross-realm key scheme.

## The Legacy Model

The legacy filesystem has two structural failures: one global tree, and a byte-level API.

The first failure is the global tree. Unix fuses system and user data into one hierarchy under `/`, placing `/home`, `/etc`, `/usr`, and `/bin` side by side. Users must learn which directories are theirs, a stray delete can hit system files, and the OS cannot reorganize its own layout without breaking hardcoded app paths. System files should not appear in the user's namespace at all.

The second failure is the API. Unix gives you `open`, `read`, `write`, `rename`, `stat`, `unlink`, and platform-specific watchers (`inotify`/`kqueue`/`FSEvents`). Files are opaque byte streams, directories are name lists, and metadata is a fixed `stat` struct plus best-effort xattrs. You get no cross-file transactions, no query language, no history, no durable subscriptions, no schemas, and no provenance. Apps fake atomicity with write-to-temp-then-`rename`, and lossy watchers drop events on overflow. "What changed, when, by whom, and can I replay it?" has no answer—so every serious app rebuilds SQLite, journals, watchers, and sync engines on top.

## The Cathedral Model

Cathedral treats the filesystem as a durable object graph with atomic updates, typed metadata, indexes, and capability-scoped access. Under the [change-watch contract](../../spec/storage/change_watches.md), live delivery writes into caller-funded shared buffers while optional durable capture commits alongside the mutation. Persistent administrator policy can block covered writes unless capture is active. This lives in the storage service—not in a kernel event log or an Omega primitive—and capturing or replaying events never implies keeping old file bytes. Finite funded storage requires explicit overflow or authorized backpressure, never unbounded history for disconnected watchers.

The other half of the redesign removes the global root entirely.

### Realms: there is no global root

The store is split into **realms**: independent rooted namespaces, each reachable only if you hold a capability to its root.

- **The user realm** is the user's entire visible world—"the computer" from their seat.
- **The system realm** is a separate tree the user holds no capability to. System files are absent from the user's namespace rather than merely protected, which is stronger than `chmod 700 /etc` (where you can still see and name the path).
- **Per-app realms** give each app its own private root, which is all it sees by default.
- **Shared and tenant realms** are explicitly granted spaces ([[multi_user_and_org_control]]).

Paths resolve relative to a root you hold, never a global `/`. A bare path names an object in your default realm, so the same string can point to different objects in different realms without colliding. Crossing into another realm requires both a qualified name (such as `system:/...`, telling the resolver which root to start from) and a capability to that root—naming-as-authority ([[naming_and_discovery]]) and capabilities ([[capability_model]]) applied directly to storage.

Each principal carries a small **resolution environment**: a private table mapping realm names (`system:`, `user:`, and so on) to root nodes. The vocabulary is shared, but the bindings are private. The host supplies this table in the instance's initial capability set at spawn ([[component_model]]): the host user's `system:` points to the real system root, while a sandboxed app's `system:` can point to an overlay, a filtered view, or a synthetic tree. An unmodified app that hardcodes `system://...` gets sandboxed simply by rebinding its `system:`, just as containers rebind `/`. The host owns every binding and sees where an app's view diverges from the real tree; the app sees only its own binding and cannot escape it. This is Plan 9 per-process namespaces made capability-native.

Realms are not drive letters. Drive letters got named roots right and everything else wrong: `C:` is ambient to every process, tied to a physical volume, and pushed onto the user to juggle. A realm is capability-gated, decoupled from physical disks (logical partitions over one store), and invisible to users who only ever see their own.

### One object graph underneath

Realms partition naming and authority independently of physical storage. Multiple objects or realms can share immutable content bytes without sharing identities or permissions. A content digest identifies bytes; it never grants permission to read them. The placement index stays private inside the storage provider.

An earlier design inferred an object's realm from its parent chain, which breaks as soon as aliases or shared nodes give one node multiple parents. The store must keep immutable content membership separate from namespace edges and traversal authority. Sharing mutable object identity across realms is deferred along with aliases. A privileged realm registry is a proposed management API, not a way for ordinary callers to enumerate other roots. Cross-realm physical deduplication, encryption domains, and space accounting also remain proposed.

### Copying is a reference operation

Objects share immutable content by adding a reference instead of duplicating bytes. Copying a file creates a new identity pointing at the same content version, and a directory snapshot shares immutable subtrees—though any future alias model must still guarantee independent edits on copies rather than sharing mutable cells across them. Creating a reference in O(1) describes content sharing only; authorization, identity creation, indexing, and persistence still carry their own costs.

The candidate layout is a copy-on-write Merkle DAG. Decoding hostile input still requires strict bounds on node kinds, references, and traversal depth; hashing alone does not validate structure. Writes reuse unchanged subtrees and rebuild only the modified path. Storage queries must separate logical size, unique physical bytes, and charged bytes, because shared backing does not automatically determine which realm pays for it.

Bytes actually move only when a copy belongs on a different physical device. Even during online relocation, content addressing deduplicates the transfer: any chunk the destination already holds transfers for free.

### Files, copies, and aliases (candidate semantics)

The candidate file model uses two layers: a small mutable **cell** with a stable identity pointing at the current content hash, over the immutable content itself. Content hashes name fixed bytes, while a changing file needs an identity that survives edits. That split yields three familiar operations:

- **Copy** creates a new cell pointing at the same content. Both files share bytes until a write gives one cell a new content hash and leaves the other untouched.
- **Alias** (a proposed hardlink) gives two names to one mutable cell, so writes through either name update the shared object. Reclamation must check retained versions, active readers, and other authorized references, not just the last directory entry. Cross-realm aliases remain unresolved.
- **Symlink** points to another name or path and breaks if the target moves or disappears—useful only when you want a pointer that tracks a location rather than an object.

In this candidate model, copy duplicates identity and alias shares it. Snapshots must freeze the cell-to-version map alongside content references so later writes never leak into an old snapshot. Independent edits on both sides of an ordinary copy are already required. The mutable-cell layer is only an internal candidate; accepted persisted references use paths, and aliases stay deferred.

### Version history and retention

Version history keeps references to older committed states. Garbage collection must preserve current roots, retained history, active readers, and commits in flight; copy-on-write enables sharing, not automatic safety or retention guarantees.

The accepted [deletion contract](../../spec/storage/deletion_and_erasure.md) defines one storage-service delete operation parameterized by retention policy. Ordinary deletion respects active history rules; deletion without history also clears covered managed recovery paths; cryptographic erasure destroys the covered cryptographic keys or explicitly refuses. Independently owned copies survive in all three cases. These promises are not interchangeable, and none requires overwriting another owner's shared data.

Earlier `retain`/`transient`/`wipe` labels were candidate commit-policy names, not an accepted API. Default history windows, thinning schedules, and append-stream retention are still open design work; this chapter sets no universal Time-Machine schedule or automatic per-version key scheme. Change-event retention stays separate from old file bytes.

History is a backstop to invariants, not a replacement for them. `ensures` clauses and transactional checks block structural corruption they can express. Rollback recovers what static checks cannot: valid-but-wrong document edits, user mistakes, and bad migrations.

Sealing a whole realm does not give you per-reference cryptographic erasure. A provider must keep other owners' independent access intact while rendering the erased reference unrecoverable within its declared scope. Shared backing neither blocks logical deletion nor guarantees that cryptographic erasure is possible. High-rate append streams can apply tighter history policies without weakening atomic commits or durable capture.

Patching a range inside a large file replaces only the touched chunks and affected manifest/index nodes, reusing everything else. Real cost still includes chunk rounding, metadata updates, and journal or copy-on-write overhead—not literally O(changed bytes). Atomic publication requires a crash-consistent commit protocol, never a bare root-pointer write.

### Cross-realm access and its cost

Cross-realm sharing is a capability-gated edge, not a global path. When an app needs a user's file, the file picker mints a capability into the user realm for that single object ([[human_permission_ux]]). Unlike iOS and Android, Cathedral keeps app-private storage (the app realm) cleanly separate from user documents (the user realm): a file saved "for the user" lands in the user realm through a granted capability instead of hiding inside the app's container.

Cross-realm sharing requires an authorized reference, never just a path string. Accepted durable references use paths within a supplied authorized view: copying preserves those paths unchanged, missing targets fail lookup, and moves or renames may break them. Stable identity references and aliases are deferred. Physical backing may be shared while naming and authority stay isolated, and broad backup, search, or admin access always requires explicit authority.

### Storage is relocatable

Any object or subtree can move between physical drives at runtime while apps keep running, because names resolve through the object graph rather than raw device offsets. Right-clicking a folder and choosing "move to another drive" is an ordinary online operation—even for the entire live system realm.

This falls straight out of the architecture. Realms decouple names from storage. Content-addressed bodies are identified by hash, so moving bytes never changes names. The single-level store ([[memory_and_persistence]]) already treats placement as movable, making "another drive" just another tier. Because the store is transactional, relocation is a routine online migration: copy the bytes, swap the reference, and drop the old copy in one transaction ([[transactions_and_consistency]]). A power loss mid-move leaves either the old backing or the new one intact, never a half-moved wreck.

Omega lets the running system absorb the move cleanly. Open handles are capabilities resolved through the graph rather than raw disk pointers, so the runtime re-points them atomically. Because the OS tracks the handle and lease graph, it knows which components hold the file open and can quiesce or re-point them with the same era machinery hot swap uses ([[updates_and_hot_swap]]).

Active writers add friction because they mutate bytes during the copy. Cooperative components can flush and pause briefly. Otherwise, the store uses live migration: copy the bulk while writes run, track changes from the log (change data capture, [[transactions_and_consistency]]), and take a brief cutover pause to apply the final delta and flip the reference. An uncooperative or legacy app can stall the cutover ("file in use."), but it cannot corrupt the move because the OS controls the indirection.

Large, hot files are the real ceiling. A continuously appended high-bandwidth file—like live video capture—resists migration just like a write-heavy VM: if writes outpace copy bandwidth, the delta never converges. The OS must wait for rotation or completion, force a cutover the writer tolerates, or move only the cold prefix while leaving the hot tail behind, and tell the user which it chose.

Relocation depends on stable logical references and managed backing lifetimes. Standard virtual-memory mappings do not inherently pin disk locations either—page tables and filesystem indirection can already move backing under fixed virtual addresses. Cathedral's proposed object views and lack of POSIX mmap are API and lifetime choices, not hardware prerequisites for moving storage. A borrowed resident view can still pin RAM and constrain eviction, so the store must respect its lifetime ([[memory_and_persistence]]).

### Placement and durability classes

Where an object's bytes live and how many copies exist are controlled by a **placement and durability class** attached to a subtree, separate from which realm names it. Realms govern naming and authority; placement governs physical storage. Changing how something is stored never moves it between realms. The class spans four levels:

- **Default.** The runtime picks the tier and drive, following the single-level store's normal rules ([[memory_and_persistence]]).
- **Pinned.** One copy on a named drive—say, a games folder pinned to a dedicated disk. This re-couples logical to physical only because the user asked for it.
- **Mirrored.** N copies across a set of drives. Writes hit a primary and replicate out; reads serve from the nearest copy. Content addressing makes syncing any hash a replica already holds free.
- **Erasure-coded.** Parity across drives (like RAID-Z or Reed-Solomon) for space-efficient redundancy, recovering a lost drive at roughly 1.3x overhead instead of 2x or 3x. The trade is extra write CPU and slower rebuilds, keeping mirroring for hot data and erasure coding for bulk storage.

Mirroring stays cheap when writers do not contend; contention, not mutability, is the real boundary. The immutable system realm replicates trivially, and low-rate single-writer data like OS config replicates on commit. High-rate multi-master edits—the same document changed on two machines at once—need conflict resolution ([[distributed_boundary]]) and stay outside cheap synchronous mirroring.

This also simplifies boot. Mirror the system realm and boot-critical config across enrolled drives and every drive becomes a self-contained boot drive, with the recovery image as the single-copy base case ([[boot_and_trust_chain]]). Changing a placement class runs through the same online-migration cutover as relocation, not an instant flag flip.

### Virtual realms: sandboxing and containers

A realm root is just an interface (resolve a name, list children, read or write an object), and a component only ever talks to the root capability it holds. With no global root to escape to, whatever sits behind that capability defines the component's entire world:

- **Attenuated.** The real `system://` root narrowed to read-only (a `Realm::ReadOnly` domain): the component sees real files but cannot modify them.
- **A view.** A root that forwards reads to a real realm while hiding or substituting subtrees. Because directories are already views, any realm root can mask them.
- **A copy-on-write overlay.** Reads fall through to a base realm while writes land in a private per-component layer. The component edits "system files" inside its own overlay without touching or copying the content-addressed base—`overlayfs` for free.
- **Fully synthetic.** A provider fabricates the entire tree: a fake `system://`, a fake `user://`, and synthetic apps and files. The component cannot tell it is not running on a real OS.

The component has no way to distinguish these cases because resolving against its root is the only filesystem action it can perform.

This removes the need for Docker's bolted-on stack. Linux containers pile namespaces (mount, pid, net, user), cgroups, and seccomp onto a system where everything is global by default. Cathedral has no global namespaces, so every piece already exists as a base primitive:

- the filesystem view is the root capability you hand it;
- the visible component list ("what is running") is already capability-scoped ([[observability_and_introspection]]), so listing processes shows only what the host exposes;
- networking uses flow capabilities to specific peers ([[networking]]), which a provider can back with a private or fake network;
- resource limits are budgets ([[scheduler_and_resources]]);
- syscall filtering is the reach ceiling.

A "container" is simply an app given synthetic or attenuated roots and a scoped capability set—no container runtime and no separate image format. Sandboxing is the default when you withhold real roots, and sandboxes nest automatically when a child hands further-attenuated roots to its own children. The same mechanism powers deterministic tests ([[testing_and_simulation]]) and live migration. A container, a fault-injecting simulator with a virtual clock, and a snapshot-and-move all follow one rule: "the component's world is the capabilities and roots you gave it."

You can extend this illusion all the way to root. Hand an app realm authority—the same capability the realm registry holds at the top of the real tree—and the app becomes root inside its synthetic world. It can mint, attenuate, and revoke capabilities, spawn privileged children, and carve sub-realms over its synthetic objects. One invariant keeps this safe: a realm authority can only mint capabilities inside its own realm. Every handle it mints resolves inside its synthetic graph, never to a real host object; its only exits are the real capabilities the host explicitly gave it.

Authority nests downward, and the host stays above all of it. Because the realm registry sits at the root of the entire tree, every realm is a descendant under the host's ancestor authority. Two limits remain real no matter how privileged an app feels inside its sandbox: its children spend the app's real resource budget ([[scheduler_and_resources]]), and the entire fabricated world—every minted capability included—remains one attributable subtree the host can inspect ([[observability_and_introspection]], [[audit_compliance_provenance]]).

The one boundary is a foreign ABI. Virtualizing Cathedral is free because every Cathedral interface is providable. Running a Linux binary that expects `/proc`, `fork`, signals, `mmap`, and ioctls requires emulating that OS ABI in the compatibility box ([[compatibility_and_legacy]]); realms give you namespacing for free, while foreign syscalls are the actual work.

### Portable worlds: the content-addressed closure (Docker done right)

Virtual realms confine a Matrix, and content addressing makes that confined world portable and reproducible by design. Docker exists mainly to paper over two OS failures behind "Works on my machine": ambient global dependencies (DLL hell) and non-reproducible environments. Cathedral eliminates both—there is no global root, every app has its own realm, and content hashes pin the exact bytes an app was built against.

To ship a Matrix elsewhere ("zip it into a standalone image"), serialize its config and the **content-addressed closure** reachable from its realm root. Three properties follow:

- **A slice, not the whole OS.** You ship only the libraries and services the Matrix actually references, and content addressing skips any object the destination already holds. It works like a native Nix/Guix closure packaged as a runnable world—exact and deduplicated instead of shipping "approximately the same base layer," over and over.
- **Leak-safe by confinement.** The closure covers only what is reachable from the Matrix's realm. Personal documents, trash, and sibling worlds have no capability edge from that root, so they cannot leak into the export.
- **Pin versus track is the one knob.** A Matrix either **pins** a fixed system snapshot (binding `system:` to specific hashes) or **tracks** the live system realm through an overlay. Pinning stays frozen and portable; tracking follows local updates automatically.

OS updates never silently break a Matrix. A pinned Matrix is immune because updates are additive: new hashes land while reference counts keep the pinned objects alive. The tradeoff is security freshness, which the OS can surface directly ("pinned to a system with newer fixes available; rebuild to re-pin"). A tracking Matrix receives updates, and any breaking interface change fails cleanly through versioned numbered schemas and forward-compatible codecs ([[versioned_state_and_migration]]), producing a typed `VersionMismatch` with a migration path ([[error_model_and_recovery]]) instead of silent corruption.

### Building a database on Cathedral

Writing a database on Cathedral means writing only the database half, because the OS already provides the storage engine. On conventional systems, every database reimplements a write-ahead log, buffer pool, B-tree or LSM indexes, MVCC snapshots, and checksums just to work around a bare byte-stream filesystem. On Cathedral, the store already handles cross-object transactions ([[transactions_and_consistency]]), durable logs, content-addressed integrity, snapshots, and typed-record queries. A database focuses on its upper half—query language, planner, data model, and constraints—mapping tables to typed collections, indexes to OS indexes, change feeds to durable subscriptions, migrations to schema versions ([[versioned_state_and_migration]]), and access control to capabilities and realms.

Three limits apply. Porting a legacy database unchanged still works, but wastes work running its own redundant log and cache over an opaque blob. Specialized engines—custom locking or isolation models, vector or columnar indexes, time-series layouts—still build their own structures by taking an opaque placement class or raw-device capability, trading OS integrity, dedup, and snapshots for full raw-device speed. Meanwhile, tricks like an `mmap` B-tree or fork-based copy-on-write snapshot become obsolete because borrowed views and native snapshots replace them. Giving up low-level placement under "the runtime owns placement" is offset only by placement and advice hooks, and embedded app databases like SQLite mostly disappear because app state already lives as structured objects in the store.

## Concerns & Design Space

- **Virtual realms.** Because a realm root is an interface, components accept attenuated, view, overlay, or synthetic roots transparently—providing native containers and nested sandboxes ([[security_policy_and_sandboxing]]).
- **Foreign-filesystem realms.** A translating driver ([[driver_model]]) can mount FAT, exFAT, or NTFS behind the realm interface, degrading to plain files without content addressing, checksums, typed metadata, snapshots, or sealing. Foreign drives stay for interchange and travel.
- **Realm-authority delegation.** An app given authority over its synthetic realm can mint, grant, revoke, and carve sub-realms inside it, while the host retains ancestor control over the entire tree ([[capability_model]], [[identity_and_principals]]).
- **Per-principal resolution.** Each principal binds realm names (`system:`, `user:`) privately at spawn ([[component_model]]), so sandboxes rebind names without altering the real tree.
- **Records and views.** Files are typed records and directories are views or indexes. Metadata queries ([[observability_and_introspection]]) replace `find`/`stat` walks, scoped strictly to realms the caller holds.
- **Type is queryable hierarchy metadata.** Each entry stores a declared media type separate from its filename extension and shared backing, so indexes filter by type without scanning names or opening bodies. Authorized importers and explorers may infer and set it; renames do not alter it. A declared type never proves the bytes are valid and never grants execution authority; queries see only metadata the caller may read.
- **One object kind: content and children.** Every node can hold both bytes and child edges, so "file" and "folder" are one kind of object differing only in balance—a folder has children and little or no body, a plain file has a body and no children.
- **Owned child realms.** Because any object can hold children, an executable can own a **child realm** for its mutable app state, reclaimed automatically when the executable is dropped. Copy and send become type-aware: immutable bodies share by default while private child realms stay local unless explicitly included. This generalizes resource forks and eliminates sidecar clutter like `.DS_Store` or `file.jpg.xmp`.
- **Derived metadata and previews.** A read-capable broker computes thumbnails, extracted text, and dimensions once and stores them as metadata. A gallery can get preview rights without body-read rights; previews of sealed content remain sealed.
- **No special folders; meaning is type and query.** The OS blesses no magic paths like Photos, Documents, or fonts—those are typed queries (`type: image`, `type: font`), and folders are purely human organization. Default save locations are user settings, and per-user config lives in typed records per principal ([[configuration_and_policy]]). Legacy apps expecting `~/Documents` or `~/.fonts` get views bound in their resolution environment ([[compatibility_and_legacy]]).
- **Committed change stream.** The store can publish durable change records alongside materialized state without exposing the physical recovery journal or forcing event sourcing. Snapshot IDs, log partitioning, and retention remain to be specified ([[transactions_and_consistency]]).
- **Version history and reclamation.** Retention policies remain proposed; current roots, active readers, and explicit pins constrain reclamation. Storage pressure needs clear refusal, expiry, or thinning rules instead of silently breaking retention promises ([[secrets_and_keys]], [[audit_compliance_provenance]]).
- **Change watches and durable capture.** Under the [ratified contract](../../spec/storage/change_watches.md), live delivery is object-rooted with explicit overflow, and durable capture commits with the transaction using funded retention and recoverable cursors. Collector acknowledgements never override mandatory audit retention, and consumers build their own summaries.
- **Atomic multi-object change.** Renames, config updates, and content writes commit together using the batch primitive in [[transactions_and_consistency]].
- **Content addressing and dedup.** Keying object bodies by content hash gives deduplication, integrity, and cross-realm snapshot sharing while names stay mutable references.
- **Integrity by construction.** Every content hash doubles as a checksum, catching bit rot or tampering on read. Mirrored subtrees repair bad copies from healthy replicas, and background scrubs catch latent errors early.
- **Hash algorithm (provisional).** 256-bit BLAKE3 is the current candidate. Chunks and manifest nodes need canonical encoding and distinct node-kind tags; verifying a sub-range requires the matching authenticated tree proof, not just the root hash. BLAKE3's internal 1 KiB blocks do not dictate DBFS chunk size. Persistent addresses wait on an algorithm-ID and migration contract; the current lab implements no alternate hashes.
- **Inline hashing under vertical integration.** Content addressing hashes nearly all I/O. On custom silicon, computing hashes inline in the storage/DMA path avoids extra memory passes and slashes power—just as Apple does for inline encryption. Because a fixed BLAKE3 block would lock out future hash migrations, a programmable hash engine (or hardware fast path with software fallback) is safer. Hardware speeds hashing, not index RAM usage.
- **Compression.** The runtime can transparently compress object bodies (lz4 for speed, zstd for ratio), composing cleanly with content-addressed deduplication.
- **Placement-index design remains open.** Hash-to-location maps need bounded RAM and explicit metadata costs; copy-on-write trees, journaled B-trees, and LSMs are all candidates. Bloom filters and caches reduce flash reads but cannot guarantee one read per cold lookup. Partitioning must match sharing and authority domains (cross-realm dedup rules out isolated per-realm indexes), and full digests remain authoritative over any shortened lookup key.
- **Realm membership by ancestry.** An object's realm comes from the root its parent chain reaches, not a per-file tag. An optional cached `realm_root_id` is purely a cache and invalidates on cross-realm moves.
- **The system realm is swappable.** Making the system realm immutable and content-addressed lets the OS version, roll back, or reinstall it without touching the user realm ([[versioned_state_and_migration]], [[updates_and_hot_swap]]).
- **Online relocation.** Because names resolve through the graph and bodies are content-addressed, any subtree can move between drives live via a transaction and cutover ([[transactions_and_consistency]], [[updates_and_hot_swap]]).
- **Placement and durability classes.** Subtrees carry physical storage policies (default, pinned, mirrored) independent of their realm. Mirroring stays cheap only without write contention, class changes run as managed cutovers ([[memory_and_persistence]], [[distributed_boundary]]), and mirroring the system realm makes every drive bootable ([[boot_and_trust_chain]]).
- **Sealed subtrees.** Any subtree can encrypt at rest behind a content key sealed to a credential and unsealed on demand—hiding bodies only or both bodies and names ([[sessions_and_login]], [[secrets_and_keys]]).
- **Two protection axes: metadata and content.** Directory nodes, names, search indexes, and previews sit on one axis; object bytes sit on another. You can hide a subtree from search and gate listing behind re-auth without encrypting bodies, or encrypt bodies while leaving names visible—because content encryption alone still leaks names, sizes, and types. Login sealing protects both layers at rest ([[sessions_and_login]]); per-subtree controls defend against an unlocked session or someone who knows the main password.
- **Internal file identity.** Mutable cells remain a candidate over immutable content. Independent copies and path-based stored references are accepted; public stable IDs, aliases, and symlinks stay deferred.
- **Object views rather than a POSIX mmap API (proposed).** The runtime owns placement and view lifetimes. Conventional mappings do not inherently pin disk offsets, and object views still need explicit residency and quiescence rules ([[memory_and_persistence]], [[ipc_and_service_invocation]]).
- **Per-object capabilities.** Holding a handle grants authority over that object; a directory view attenuates it ([[capability_model]]), and a realm root sits at the top.
- **Capabilities are database-shaped.** Grants scope by operation and projection, not just subtree: listing names is weaker than reading bodies, and a grant can filter by record type (such as images only) like a database view. Listing names, reading previews, and reading bodies are distinct capabilities ([[capability_model]]).
- **`private`: opt out of bulk grants, not out of your own view.** Marking an object `private` excludes it from bulk folder or realm grants. Apps given a folder skip `private` entries unless they hold `Enumerate(private)` or a direct per-object grant (like double-clicking "open this", [[human_permission_ux]]). Unlike Windows or macOS "hidden" files, `private` hides nothing from the owner—your file browser simply holds `Enumerate(private)`. It defends against over-privileged apps, complementing the "left-open laptop" defenses above.
- **`private` composes with sealing.** `private` blocks bulk listing while sealing blocks decryption; sensitive files can use both.
- **Provenance.** Every record tracks who wrote it, with what component, and when ([[audit_compliance_provenance]]).
- **Schema evolution.** Records carry typed, versioned schemas that migrate cleanly ([[versioned_state_and_migration]]).
- **The on-disk format is a selected durable codec over ordinary data.** Core metadata (directories, file records, log entries, superblock) uses versioned numbered schemas so old nodes always decode across OS versions with a complete migration chain ([[versioned_state_and_migration]]). The superblock is frozen tightest—a small self-describing header (format version, root hash, log head) read early in boot. Rebuildable derived structures like the `hash -> location` index carry version tags and regenerate on mismatch instead of migrating.
- **Offline/online sync and conflict resolution.** Causal history detects conflicts; real merges require a separate, type-aware replication design.
- **Zero value.** A proposed inert zero file handle acts as a null API handle without granting access or inventing a valid object—distinct from a content digest, since the all-zero hash is not the BLAKE3 digest of empty bytes ([[omega_substrate]]).

## Key Questions

- What should a "record" be (a whole file, a sub-object, or a typed fragment), and how should that handle huge opaque blobs like video or disk images?
- What is the right realm granularity—one per app or coarser—and who can mint realms before fragmentation sets in ([[governance_and_extension_boundaries]])?
- How should physical event logs be partitioned under the [change-watch contract](../../spec/storage/change_watches.md) to keep commit grouping intact without leaking activity across realms?
- Can mutable object identity cross realms, and what authorizes each traversal when shared bytes alone never imply shared identity or access?
- What thinning schedule should govern retained history, and how should per-realm history storage be billed?
- Above what write rate does live relocation fail to converge, leaving a hot subtree pinned until it cools, and how should the UI report that?
- What does a synthetic or overlay realm cost at lookup time, and is a fully fake `system://` fast enough for long-lived sandboxes or only for tests?

## Omega Leverage

- **Capabilities as values plus authority flow** turn realm roots into held capabilities, directory views into attenuated capabilities, and provenance into recorded grant edges. Authority comes from authorized traversal, never from inferring a single realm for shared bytes.
- **Immutable historical `data` shapes plus checked conversions** let on-disk file records evolve safely and let the system realm roll back. See Omega [Historical Data And Component Replacement](https://github.com/CathedralOS/Omega/blob/main/wiki/language_guide/chapter_14_traits.md#versioned-data).
- **Ordinary numbered schemas plus selected codecs** keep stored records and old log entries decodable across versions. See Omega [Wire Protocols](https://github.com/CathedralOS/Omega/blob/main/wiki/language_guide/chapter_14_traits.md#wire-protocols).
- **Domains** track permission and lifecycle states (`Object::Readable`, `Object::Committed`, `Snapshot::Sealed`) on one handle type. See Omega [Domains](https://github.com/CathedralOS/Omega/blob/main/wiki/language_guide/chapter_8_domains.md).
- **Ordinary boundary services and libraries** implement [change watches](../../spec/storage/change_watches.md). No language-level log or cursor primitive is needed: the storage service owns capture and retention, and consumers own summaries.

## Open Questions

- Can the log serve as the sole event-sourced source of truth at OS scale, or do we need a materialized object store with the log as a journal?
- A disconnected durable collector does not stop capture: [subscription funding and retention](../../spec/storage/change_watches.md#durable-capture-and-recovery) govern reclamation, and mandatory policies survive collector and service restarts.
- Which engine and recovery protocol guarantee that committed references always point to durable bytes while keeping old bytes alive for active readers and retained versions?
- How does a stored cross-realm reference survive a system-realm upgrade that moves its target?
- How does the runtime re-point an open handle across a relocation atomically, with no gap where a read sees neither old nor new backing?
- For a tiered placement index, what is the minimum RAM footprint, and how does it behave under random reads that defeat the hot-set cache?

## Related
- [[capability_model]] — per-object capabilities, realm roots, and attenuated directory views.
- [[naming_and_discovery]] — realm-qualified names and resolution as a security primitive.
- [[human_permission_ux]] — the file picker as the cross-realm capability mint.
- [[multi_user_and_org_control]] — tenants as realms.
- [[transactions_and_consistency]] — the atomic-commit primitive this chapter consumes.
- [[versioned_state_and_migration]] — schema evolution and the swappable system realm.
- [[memory_and_persistence]] — the single-level store, tiered placement, and why there are no memory-mapped files.
- [[security_policy_and_sandboxing]] — virtual realms as the native container/sandbox.
- [[compatibility_and_legacy]] — synthetic realms vs. the foreign-ABI box.
- [[audit_compliance_provenance]] — provenance recorded per change.
