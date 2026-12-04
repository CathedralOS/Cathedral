# Reference deletion, retention and scoped erasure

| Field | Value |
| --- | --- |
| Contract status | Current |
| Specification coverage | Partial |
| Implementation coverage | None |
| Last reviewed | 2026-10-25 |

## Service boundary

Deletion is a storage-service operation with an explicit retention policy, not a
kernel syscall or new Omega construct. Conceptually it has the shape
`delete(reference, retention_policy)`, though this fixes neither wire encoding
nor source syntax. The caller needs authority over the reference and over any
requested removal of its retained recovery paths; an address, object number, or
content hash grants neither.

The operation acts only on the specified authorized reference and its declared
retention scope. It never searches for and destroys every occurrence of the same
bytes. Independent copies stay independent under the
[copy-on-write contract](realms_and_objects.md).

## Hidden backing and independent ownership

Physical backing is an implementation detail. Two independently owned files can
share immutable bytes without either owner managing or learning that fact:

```text
A deletes its reference -> deletion can succeed
B retains its independent reference -> B remains usable
last retained consumer releases backing -> backing becomes reclaimable
```

Writing through A never changes B. Sharing backing grants no extra access, and
deleting A cannot revoke B. Identical bytes never imply shared mutable identity
or permission to act on another realm. Each reference can carry its own access
and retention rules even over shared physical storage.

Deduplication needs no user-visible sharing-domain object, but internally it
must still honor encryption, authority, retention, and funding rules. This
contract neither chooses a cross-realm key scheme nor promises universal
deduplication. Hash lookup and placement must never become ambient access APIs.
No new timing-side-channel guarantee is added here.

## Retention policies and success

The operation offers three distinct guarantees:

- **Ordinary deletion:** remove the reference while honoring the realm's history
  policy. Retained history may deliberately allow recovery. This does not
  promise cryptographic destruction.
- **Deletion without history:** also remove managed recovery paths covered by
  the request. Independent copies remain outside its scope. Logical removal
  alone does not promise immediate physical overwrite or cryptographic
  destruction of residual storage.
- **Cryptographic erasure:** also render the reference's covered cryptographic
  access and recovery paths unusable. Success requires real key machinery that
  enforces this, not just removing a directory entry or checking that no visible
  file points to the bytes.

These are policy options on one service boundary, not three separate storage
subsystems. Default history durations and thinning schedules belong to separate
policy; none is fixed here. The service must state the exact scope of an erasure
promise instead of presenting a scoped operation as global destruction.

An independently owned surviving file does not break scoped erasure. On the
other hand, if a managed copy of the erased reference or its key material can
still restore the covered path, the service cannot claim cryptographic success.
The advertised scope must account for managed snapshots, recovery records, key
backups, and cached material. Plaintext or independent copies already taken
outside that scope cannot be recalled by deleting this reference.

If the service cannot uphold the requested guarantee, it must refuse explicitly
and never silently downgrade cryptographic erasure to ordinary deletion. It must
check support and authority before destructive work, and report uncertain or
incomplete results honestly instead of claiming success. Request identity and
outcome reconciliation follow the
[storage commit boundary](atomic_batches.md#outcomes-and-retry).

## Realm encryption is not per-reference erasure

Realm locking and unlocking control access to encrypted storage. The
[realm-sealing design](../../design/part_1_authority/04_secrets_and_keys.md#realm-sealing-envelope-encryption-with-n-wrapped-keys)
describes one realm data key with multiple wrapped unlock paths, which by itself
does not give every file reference a separately destroyable cryptographic path.
Deleting an entry while keeping a key that can still recover it is logical
deletion, not cryptographic erasure.

This contract requires the guarantee, not a specific per-file or per-reference
key hierarchy. A provider without the needed key machinery must reject that
policy. Independent owners may keep their own authorized paths to shared backing
so long as the erased path cannot be restored within its scope. Erasing a whole
realm and erasing one reference are different scopes; neither authorizes
destroying another owner's copy.

## Retained readers, audit and reclamation

Deletion cannot silently invalidate independently held live readers or retained
views. Backing stays funded until its live consumers release it. If a requested
erasure scope conflicts with a retention obligation the caller cannot remove,
the service must refuse that guarantee instead of destroying another consumer's
storage.

[Mandatory change capture](change_watches.md) stays in force. Deleting a file
never erases the audit record of its deletion, though change records themselves
need not keep old file bytes. Removing audit history requires its own
administrative authority and policy. Storage reclamation and cryptographic
erasure are separate: neither successful deletion nor key destruction guarantees
immediate return of physical space.

## Implementation boundary

The [object storage service](../../../source-rs/platform/services/storage/README.md)
implements deletion and bounded reclamation, not this full retention-policy
interface or cryptographic erasure. The current Rust implementation has neither
encrypted realms nor per-reference key destruction. The
[deletion outcome](../../../TASKS_RUST.md#reference-deletion-and-scoped-erasure)
tracks the remaining service behavior and honest refusal of unsupported
policies. Key hierarchy, persistent encoding, and device-specific erasure are
engineering work; raise concrete new semantic or trust questions in
[owner questions](../../../OWNER_QUESTIONS.md).
