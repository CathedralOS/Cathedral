# Phase 8: Recovery and Failure

> Boot is only reliable if every phase has a defined way to fail. An OS that bricks during an update is unusable. Part of the [boot sequence](boot_sequence.md). Planned, not yet implemented. The design contract lives in [Boot, Trust Chain & Recovery](../design/part_5_lifecycle/03_boot_and_trust_chain.md).

## Storage failures

- **Bad or missing superblock.** Because the superblock is a ring of generation-numbered slots ([phase 4](04_mounting_the_store.md)), boot skips any corrupt slot and takes the next-highest valid generation. If every slot is bad, boot enters recovery.
- **Corrupt log or half-written transaction.** Log replay stops at the last committed transaction and drops the partial one. Since the superblock only points at committed roots, the worst case is losing recent uncommitted writes, never a corrupt tree.

## Verification failures

- **Bad signature or measurement mismatch.** If a stage cannot verify the next one, it refuses to boot and enters recovery ([trust & measurement](07_trust_and_measurement.md)).
- **Downgrade protection.** Recovery must block attackers from rolling back to an older, vulnerable, still-signed version. Supporting real rollbacks while blocking malicious downgrades is the core tension to solve.

## Update failures: the one that matters most

A half-applied update must be survivable. Because the system realm is immutable and content-addressed ([filesystem](../design/part_4_storage/00_filesystem_as_database.md), [updates & hot swap](../design/part_5_lifecycle/01_updates_and_hot_swap.md)), rolling back just points the superblock's `root_ref` back to the prior system root. Nothing overwrote the old system realm, so rollback is atomic and cheap rather than a backup restore.

## The recovery image

The recovery image is a known-good fallback that ordinary updates cannot overwrite, used when the main system will not boot. The hard part is keeping it updatable enough to stay useful yet isolated enough that a bad update cannot break both copies. A fuller version mirrors the system realm across every enrolled drive (a placement class, [filesystem](../design/part_4_storage/00_filesystem_as_database.md)), so any drive can boot and the recovery image is just the single-copy case.

## Credential and user-realm failures

If the user realm will not unseal ([phase 6](06_session_and_login.md)) — lost credential or tampered boot — the machine stops at the pre-session screen and offers account recovery. On a shared device, one tenant's failure or wipe never touches another tenant's data ([multi-user & org control](../design/part_6_human_surface/04_multi_user_and_org_control.md)).

## Factory reset

Factory reset returns the machine to a clean, attested baseline: drop the user and app realms, restore a known-good measured system realm, and re-enroll. Because the store is content-addressed and split into realms, "wipe my data but keep the operating system" and "reset the operating system but keep my data" both work cleanly instead of being all-or-nothing.
