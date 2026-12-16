# Desktop upgrades

[Distribution guide](index.md) · [Specification](../../spec/README.md)

## Existing desktop upgrades

[Source](../../../source/distribution/migrations/)

The stock [profile](../../../source/distribution/profile.json) explicitly selects `label_migration`.
The harness installs the current template, then calls the host storage lab's
[label upgrade](../../../tools/storage/installer/labels.omg). F5 and the
desktop test use this same path. This is a bounded distribution compatibility
step, not a generic package updater or a new filesystem naming model.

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

Unknown custom launchers may keep their own UI, including numeric labels. Do
not extend the allowlist from unidentified user bytes. A future general choice
between pinned copied programs and managed updates still needs design; this
explicit migration does not settle it.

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
nonempty metadata and existing configurations. Changes commit in one transaction
in the same scratch transaction. Repeating it is a no-op. Unknown custom programs remain untouched and may
need explicit metadata before they appear in the executable-only chooser.
Initial configuration values come from [matrix.conf](../../../source/distribution/matrix.conf), encoded
by the host migration. Changing those defaults does not reset an existing
template or user's saved `Matrix` object.

The lab uses an 8 MiB volume and a 2 MiB retained-record quota. F5 backs up
and grows legacy 4 MiB images offline before installation. Physical extent and
logical quota exhaustion remain separate refusals; neither reformats the image.

See the [volume commands](../../tools/storage/volume.md) and the
[desktop suite](../../tools/boot/harness.md#desktop-and-recovery-suites) for current checks.

Host tests check exact stock matching, a custom launcher with a misleading
title, collected history, corrupt content, unchanged records outside the
upgrade, quota, backup, fixed disk extent and repeatability. The compatibility
replay opens only a copy of the old fixture, enters its existing user, checks
the actual labels, reads both saved notes, and closes/relaunches Notes through
its X button inside the old user matrix. The ordinary desktop proof still
covers fresh installs, storage attenuation and cold reboot.

The same explicit stock upgrade now refreshes recognized copied launchers to
user/app tiles. The interactive disk also has a one-time
`.before-user-tiles.raw` backup. Compatibility replay defaults to selecting the
existing user and checking saved Notes. `--fill-users` additionally creates users
up to the bounded tile limit; see TASKS_RUST.md for the older-disk storage timeout
found by that extra stress, separate from the launcher migration itself.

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

The migration raises only recognized old stock resource defaults: launcher pages
48 to 64 and app pages/readers/surfaces `(32,4,6)` to `(80,64,9)`. It preserves the
launcher path, key policy and custom resource choices. Version 1 vertical
geometry decodes as compact bottom-bar geometry; version 2 records bar height. The
outer desktop now funds a matrix-capable app slot with six channels and two child
slots. These are bounded distribution defaults, not executable privileges or a
new persistent configuration format.

Host tests cover existing-user data/IDs, custom layout, exact program replacement,
name collisions and idempotence.

### Complete F5 installation

F5 now calls [Installer](../../../tools/storage/installer/commands.omg)
with all programs and migration inputs together. It keeps the saved disk locked,
saves a content-named `.before-compact-<digest>.raw` backup, and runs the stages
above on a private host scratch image. Their individual backups are scratch-only;
the durable recovery point is the full original disk beside the saved image.

[Compaction](../../../tools/storage/installer/compact.omg) rebuilds and
cold-compares every prepared record, refusing a result that exceeds the original
extent. Only then is it published and verified again. Compaction itself does
not resize; the explicit legacy growth step precedes it.
A failed preparation leaves the source bytes and installation receipt unchanged.
Publication errors attempt rollback; process/power loss during the offline copy
requires restoring the synced backup. This is not an atomic disk-image replacement.

Named additions now use the same head/pin reachability collector as stock-copy
refresh when their staged records exceed the logical quota. Live/pinned excess
still refuses the entire installation. This resolves the case where enough old
revisions remained for Split's addition to cross the quota after the earlier
stock-copy stage had already finished below it.
