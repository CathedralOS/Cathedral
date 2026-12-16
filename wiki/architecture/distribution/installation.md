# Desktop upgrades

[Distribution guide](index.md) · [Specification](../../spec/README.md)

## Existing desktop upgrades

[Source](../../../source/distribution/migrations/)

The stock [profile](../../../source/distribution/profile.json) explicitly selects `label_migration`.
The [installer](../../../tools/storage/installer/commands.omg) seeds the
current template and applies the [label upgrade](../../../tools/storage/installer/labels.omg).
F5 and desktop tests use the same path.

`readable-labels.txt` identifies verified old stock content by its exact
BLAKE3 content-layout manifest. It records the boot-test receipts those bytes
came from; it does not identify programs by title, ELF-looking bytes or object
position. Retained template revision events also identify stock copies. The
upgrader validates the content digest before any replacement.

In the original label-only mode, only direct program children of existing users
in the stock Users folder are considered. Recognized launcher copies receive the current template launcher.
Recognized Notes/Colors receive a display-title footer while retaining their
original executable bytes. The user matrices, object identities, tree edges,
saved notes/colors, other roots and customized/unrecognized programs remain
unchanged. Thus old app features remain old; this upgrade fixes their labels.

The full install holds the image lock while it publishes heads, revision
events, chunks and quota changes. Backup failure, corruption or insufficient
space prevents installation. Repeating a completed migration preserves
object identities.

A custom launcher may keep its own UI, including numeric labels.
Only add verified stock bytes to the allowlist.

The profile also opts into `app_close_migration`. This subsequent upgrade
refreshes recognized stock Notes/Colors as well as the launcher so existing
users receive app-owned X buttons and Notes' save/discard/cancel interaction.
It additionally recognizes the previous migration's title-only copies by
hashing the original bytes without that exact footer and matching the legacy
allowlist or retained template history. A matching title alone never authorizes
replacement. Saved objects and customized programs still remain untouched.
This stage also refreshes the stock user Matrix when its manifest matches
retained template history or a verified legacy digest.

After program upgrades, [hierarchy migration](../../../tools/storage/installer/hierarchy.omg)
adds names/type indexes and a `Matrix` configuration to the stock template and
recognized users. It preserves object numbers, saved Notes/Colors, existing
nonempty metadata and existing configurations. The host applies these changes
in one scratch transaction. Custom programs may need explicit metadata
to appear in the executable-only chooser. Initial configuration values
come from [matrix.conf](../../../source/distribution/matrix.conf).

[Budget migration](../../../tools/storage/installer/realms.omg) recognizes
specific historical stock configurations. It raises launcher pages from
48 or 64 to 96. For matching application budgets it sets 384 pages,
768 readers and 64 surfaces. It preserves other choices, the launcher
path, geometry and key policy.

### Named realm programs

`startup.realm_programs` adds **Split** and **Split/Notes** by local path to the
template and recognized existing stock users. Unlike the original six bootstrap
objects, these additions allocate fresh object numbers. The same transaction
covers names, code and budget changes.

The native installer applies each named addition to the template and to every
recognized stock user. It recognizes a user by a direct child of the stock
Users folder whose Matrix manifest matches retained template history. Missing
programs receive new object numbers. Existing siblings keep their numbers and
chooser order. Named additions skip users with a private Matrix manifest.

The `volume-cli install` command accepts a previous manifest for each named
program. It accepts already-current content and replaces older bytes only when
they match that manifest. A conflicting program in the template blocks
that path and its descendants. A conflicting copy in an individual user stays
pinned. The [F5 receipt](../../../tools/boot/harness/image/stock_receipt.omg)
beside the saved image (`cathedral-storage.raw.stock`) records the last
successful installer report. Keep it with the disk. On a reused volume F5
passes each previously selected template digest by exact path. A fresh
image ignores old receipts. A missing receipt or new path leaves differing
bytes untouched. To establish a baseline on an older disk, reinstall the
matching build first or supply verified prior digests to the volume CLI.

`REALM_PROGRAM` identifies a candidate. [Selection checks](../../../tools/storage/installer/selections.omg)
resolve each name again after staging. `STOCK_SELECTED` gives the manifest
chosen by the template and matching users. Diagnostics name the root, path
and retained manifest of an override, or explain why a subtree was skipped.
Treat the selections as published only after the installer verifies the
disk and exits successfully. Receipt persistence failure is reported
separately because the disk may already have advanced.

### Activation

F5 works offline with an exclusive disk lock. There are no running guest
targets to notify. The next launch resolves the selected revision. An
updater with an active owner connection uses the [Matrix update protocol](../../../source/distribution/matrix/process/children/forward/updates.omg)
separately. A submitted notice alone establishes neither readiness nor a
restart. See the [activation contract](../../spec/execution/updates.md).

The [desktop upgrade workload](../../../tools/boot/harness/workloads/stock_upgrade.omg)
changes two paths between boots. It uses different stock programs as
versions so the test can distinguish the launched behavior, even if an
installer printed an incorrect digest.

### Complete F5 installation

F5 keeps the saved image locked, writes a content-named
`.before-compact-<digest>.raw` backup and stages programs and migrations
together on a private scratch image. The desktop profile uses a 32 MiB
volume with a separate 8 MiB logical quota. See the
[volume commands](../../tools/storage/volume.md) for inspection and growth.

[Compaction](../../../tools/storage/installer/compact.omg) rebuilds and
cold-compares every prepared record, refusing a result that exceeds the original
extent. Publication starts only after comparison succeeds and includes a
second verification. A failed preparation leaves the source bytes and
receipt unchanged. Publication errors trigger a rollback attempt.
Restoring the synced backup may be necessary after power loss during
the offline copy.

Named additions now use the same head/pin reachability collector as stock-copy
refresh when their staged records exceed the logical quota. Live/pinned excess
still refuses the entire installation. This resolves the case where enough old
revisions remained for Split's addition to cross the quota after the earlier
stock-copy stage had already finished below it.
