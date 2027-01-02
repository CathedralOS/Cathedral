# Desktop upgrades

[Distribution guide](index.md) · [Specification](../../spec/README.md)

## Existing desktop upgrades

The [profile](../../../source/distribution/profile.json) selects
`startup.stock_desktop`. The [installer](../../../tools/storage/installer/commands.omg)
seeds six bootstrap objects, [refreshes stock copies](../../../tools/storage/installer/refresh.omg),
prepares the [hierarchy](../../../tools/storage/installer/hierarchy.omg),
installs named programs and checks quota before publication.

The installer collects stock user Matrices by matching their manifests to
the template's revision history on that disk. Under each one it looks up
`Desktop`, `Notes` and `Colors` by name and checks the corresponding template
history before refreshing a copy. Object numbers and parents stay in place.
Renamed copies and missing entries stay as the user left them. The limit
of 64 roots includes the template. Exceeding it stops the transaction.

The hierarchy step fills missing root names, types and Matrix configurations,
preserving saved data, custom binaries and existing budgets. Matrix and
Chooser [validate](../../../source/distribution/matrix/service/children/configuration/encoding.omg)
`CTHMAT02` settings without converting earlier records. See the
[stock configuration](../../../source/distribution/matrix.conf) for defaults.

### Named realm programs

`startup.realm_programs` adds **Split** and **Split/Notes** by local path to the
template and recognized existing stock users. Unlike the original six bootstrap
objects, these additions allocate fresh object numbers. The same transaction
covers names, code and new configurations.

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
image ignores old receipts. New paths leave differing bytes untouched.

F5 requires a saved disk's receipt to end with the installer's verification
line. If the receipt is absent or incomplete, installation stops before
writing to the disk. Restore a matching disk and receipt together, or
move the disk aside for a fresh installation. F5 does not migrate
untracked disks or reformat them automatically.

`REALM_PROGRAM` identifies a candidate. [Selection checks](../../../tools/storage/installer/selections.omg)
resolve each name again after staging. `STOCK_SELECTED` gives the manifest
chosen by the template and matching users. Diagnostics name the root, path
and retained manifest of an override, or explain why a subtree was skipped.
Treat the selections as published only after the installer verifies the
disk and exits successfully. Receipt persistence failure is reported
separately because the disk may already have advanced.

### Checking a named desktop app

The [named installer](../../tools/boot/harness.md#install-a-named-application)
runs the executable validator and size check before calling the volume
tool. For the `@app=` directive, the [streaming file reader](../../../tools/storage/installer/store.omg)
passes the chunks used to compute the candidate manifest through a
[bounded declaration reader](../../../tools/storage/installer/compatibility.omg).
It captures at most 168 bytes at the start of the read-only segment,
including records split across two content chunks.

The installer asks [Matrix's launch policy](../../../source/distribution/matrix/service/children/launch/imports.omg)
to match the declaration against every service the stock desktop could
offer. Required contracts must have compatible versions, and an app
needs a compatible Interaction import. An unavailable optional service
can be omitted. A grant still depends on the launching Matrix, its
configuration and the resources available at the time. The check cannot
establish publisher identity or data-format compatibility.

Before publishing a new revision for **each** affected root, the
[realm installer](../../../tools/storage/installer/realms.omg) compares the
actual stored manifest with the one checked in the first pass. A changed
input aborts the transaction. Keep the host checkout and release files
trusted and fixed while installing.

### Activation

F5 installs updates offline. There are no running guest
targets to notify. The next launch resolves the selected revision. The
[session owner](session.md#live-update-notices) can submit an independent
notice to a live application through its Matrix. A submitted notice alone establishes neither readiness nor a
restart. See the [activation contract](../../spec/execution/updates.md).

The [desktop upgrade workload](../../../tools/boot/harness/workloads/stock_upgrade.omg)
changes the bootstrap Colors slot and two named paths between boots. It uses different stock programs as
versions so the test can distinguish the launched behavior, even if an
installer printed an incorrect digest.

### Complete F5 installation

Saved launches and named installation through the harness coordinate
through an [adjacent lock file](../../../tools/hosted/file-locks/locks.omg).
The [volume CLI](../../tools/storage/volume.md#volume-maintenance) and
direct saved guest runs also take a separate writer lock on the image
for each operation. Stop separately launched guests and other disk
writers before using these commands.

F5 writes a content-named
`.before-compact-<digest>.raw` backup and stages programs and metadata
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

## Retiring an application

[Retirement](../../../tools/storage/installer/retirement.omg) requires the
exact current executable manifest in the template. Matching copies get
a non-executable revision containing `CATHOLD1` and the previous manifest
digest. Publication changes the parent type index and head together.
The object keeps its name, identity, children and revision history. Missing
copies stay absent during retirement and differing private copies stay
launchable. A later installation against the marker digest restores the
executable type. Keep the release file for that operation. Retirement
does not guarantee erasure or revoke separately installed copies.
