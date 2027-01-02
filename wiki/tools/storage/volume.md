# Volume CLI

[Tools](../index.md) · [Build](../../../tools/storage/build.omg) · [Commands](../../../tools/storage/main.omg)

Use `volume-cli` to prepare, install and inspect Cathedral CoW volumes.
To follow a boot workload, start at the [image builder](../../../tools/boot/harness/image/bundle.omg).
It writes one argument per line in `install.args`. The [argument reader](../../../tools/storage/arguments.omg)
expands a final `@file` within the same 192-argument, 32 KiB budget.

## Build and test

If this checkout already built the separate volume tool, move its generated
`build/host/volume-cli` directory aside once. Omega associates build output
with the source path, which is now `tools/storage/build.omg`.

```sh
omega build --target linux_x86_64 --build-dir build/host/volume-cli tools/storage/build.omg
build/host/volume-cli/cathedral_volume_cli --help
build/host/volume-cli/cathedral_volume_cli --self-test
```

## Volume maintenance

[Volume commands](../../../tools/storage/volume/commands.omg) handle formatting,
inspection, compaction and growth. [Fixtures](../../../tools/storage/volume/checks/fixtures.omg)
and installation use the same [CoW engine](../../../tools/storage/disk/engine.omg)
and [page cache](../../../tools/storage/disk/volume.omg). Fixtures flush
each tree page immediately to keep generated images reproducible. The installer
can defer writes until a cache eviction or commit. The
[read-only checker](../../../tools/storage/volume/checks/verify.omg) walks
guest records independently.

```text
volume-cli format-cow <NEW_IMAGE> <BYTES> <ID_HEX>
volume-cli format-guarded <NEW_IMAGE> <BYTES> <ID_HEX>
volume-cli format-lab <NEW_IMAGE> <BYTES> <ID_HEX>
volume-cli inspect <IMAGE> <OFFSET> <BYTES>
volume-cli open <IMAGE> <OFFSET> <BYTES>
volume-cli compact <IMAGE> <OFFSET> <BYTES>
volume-cli grow <IMAGE> <OFFSET> <OLD_BYTES> <NEW_BYTES>
volume-cli seed <IMAGE> <OFFSET> <BYTES> (<PARENT> <FILE>)...
volume-cli failure-fixture <IMAGE> <OFFSET> <BYTES> <TARGET> <CONTENT_FILE>
volume-cli startup-path-fixture <IMAGE> <OFFSET> <BYTES> <login|users>
volume-cli torn-fixture <DISPOSABLE_NEWER_COPY> <PRIOR_IMAGE> <OFFSET> <BYTES>
volume-cli capacity-fixture <IMAGE> <OFFSET> <BYTES>
volume-cli configure-fixture <IMAGE> <OFFSET> <BYTES> <missing|renamed>
volume-cli patch-lab <OP> <IMAGE> <BYTES>
volume-cli verify-lab-serial <KIND> <SERIAL_LOG> <BOOT_STAGE>
volume-cli verify-erasure <IMAGE> <OFFSET> <BYTES>
volume-cli verify-guards <BEFORE> <AFTER> <OFFSET> <BYTES>
volume-cli compare-exact <EXPECTED> <ACTUAL>
volume-cli verify-unchanged <BEFORE> <AFTER> <OFFSET> <BYTES>
volume-cli verify-guest <IMAGE> <OFFSET> <BYTES> <REVISION>
volume-cli verify-objects <IMAGE> <OFFSET> <BYTES> <REVISION>
volume-cli verify-retention <IMAGE> <OFFSET> <BYTES> <REVISION>
volume-cli verify-colors <IMAGE> <OFFSET> <BYTES> <LAST0> <LAST1>
volume-cli verify-notes <IMAGE> <OFFSET> <BYTES> <LAST0> <LAST1>
```

Use an offline image in a trusted directory with exclusive access. Each
volume command that writes an image takes an exclusive nonblocking
[writer lock](../../../tools/hosted/file-locks/locks.omg) on
`<image>.writer.lock` after expanding any argument file. The harness
holds the same lock while running QEMU directly on the saved disk. The
separate file allows positioned reads and writes on Windows. Leave the
file in place. The OS releases the lock when its owner closes the handle.

These locks require the same image path. Readers, external QEMU processes
and aliases can bypass them. Keep other tools away throughout a multi-step
operation, including between installer invocations. The
[repacker](../../../tools/storage/volume/objects/pack.omg) uses
`.compact-tmp`, `.compact-lvla` and `.compact-lvlb` siblings. Installation,
collection and verification use temporary siblings ending in `.tmp`.
Existing staging files are never overwritten. If a process stopped during
a write, preserve its files and verify the disk and backup before moving
the abandoned temporary files aside.

Before publishing a compacted or grown volume, the repacker compares the
backup with the entire original file. If publication fails, it attempts
restoration and checks the resize, copy, sync, file length and bytes.
The command returns failure even after successful restoration. After an
unverified restoration, keep the backup and check the disk offline.

### Verify allocation ownership

Use `open` to walk the entire selected generation. The
[tree cursor](../../../tools/storage/volume/objects/tree.omg) records
each branch, leaf and overflow page the first time it follows a reference.
A duplicate reference, a page outside the volume, a live page marked free
or an allocated page missing from the tree fails verification. Returning
to a branch to read the next child is allowed. Only the two superblocks
are reserved outside the tree. The comparison and repacking paths require
the same accounting before accepting a copy.

When the cursor moves between leaves, it checks the separator it crossed
against the two adjacent records. The last key on the left must be
strictly smaller. The first key on the right may equal the separator or
be larger after a deletion. This detects a misplaced separator even when
a sequential scan returns all the records in order. The CLI self-test
exercises equality, a valid gap and misrouting in both directions.

`inspect` reads metadata only. If it succeeds and `open` fails, preserve
the disk and check the last backup separately. A valid checksum on a
superblock cannot establish that every page has the correct owner.

### Interrupt one publication

Use `torn-fixture` on **disposable test copies only**. It overwrites one
512-byte sector of the first image under the disk writer lock. Both disks
must be offline. Keep the prior image fixed. See the
[Signal recovery test](../boot/harness.md#recover-signal-after-an-interrupted-save)
for a complete run.

The [fixture](../../../tools/storage/volume/checks/interrupted.omg)
requires matching guards, identity, extent and consecutive engine
generations. It checks both selected trees and walks the old tree on
the newer disk before writing. It replaces the final sector of the
new superblock with the bytes previously at that address, syncs, reads
back the page and requires a damaged checksum. Reopening must reproduce
every previous record. A failed write or post-write check may leave a
modified test copy. Discard it and restart from the original images.

### Grow an offline copy

A volume extent contains the 8,192-byte envelope followed by 4 KiB pages.
The largest supported extent is **128,983,040 bytes**, including 123 MiB
for the engine. The offset and the guards outside the extent are separate.
Older builds reject disks with more than 16,384 engine pages. Keep the
original image and its matching tools. The saved F5 path still uses a
32 MiB extent. Try this on a separate offline copy of a guarded desktop
test image.

```sh
volume-cli open copy.raw 4096 33554432
volume-cli grow copy.raw 4096 33554432 128983040
volume-cli open copy.raw 4096 128983040
```

The second open checks the grown tree. Compare the reported identity with
the original, and keep the verified backup until the guest has reopened
the data. Run the [two-boot growth test](../boot/harness.md#grow-the-volume-between-boots)
to exercise the installed storage service.

## Installation and upgrades

```text
volume-cli install <IMAGE> <OFFSET> <BYTES> <desktop|seed> <COUNT> (<PARENT> <FILE>)... [<PATH> <SOURCE> <PREVIOUS_MANIFEST>]...
volume-cli install @install.args
volume-cli inspect-hierarchy <IMAGE> <OFFSET> <BYTES>
volume-cli upgrade-hierarchy <IMAGE> <OFFSET> <BYTES> [<PATH> <SOURCE> <PREVIOUS_MANIFEST>]...
volume-cli verify-desktop @verify.args
volume-cli verify-stored-colors <SEED> <GUEST> <OFFSET> <BYTES>
volume-cli verify-stored-notes <SEED> <GUEST> <OFFSET> <BYTES>
```

The [installer](../../../tools/storage/installer/commands.omg) backs up the image,
[seeds programs](../../../tools/storage/installer/seed.omg) in a scratch copy
and [compacts and publishes](../../../tools/storage/installer/compact.omg) the result.
Choose `seed` for just the parent/file pairs. The `desktop` layout also
[refreshes stock copies](../../../tools/storage/installer/refresh.omg),
[prepares the hierarchy](../../../tools/storage/installer/hierarchy.omg)
and applies the named program triples. See the
[installation guide](../../architecture/distribution/installation.md)
for replacement rules. `REALM_PROGRAM` lists candidates. `STOCK_SELECTED`
identifies the template digest to pass on the next successful update.
Use it only after a verified install. Diagnostics list private overrides.

### Check the current application manifest

With the guest stopped and exclusive access to the desktop disk, run

```sh
build/host/volume-cli/cathedral_volume_cli inspect-hierarchy "$disk" 4096 33554432
```

The [inspector](../../../tools/storage/installer/inspection.omg) opens the
disk read-only, walks the committed records and checks their count before
listing the root quota and object heads. Use only a successful result.
If a read fails, discard any partial output and check the offline disk
against a known backup.

For a top-level app, find the exact name under `parent=3` (Template).
The same name under a user root can refer to a private copy. Check the
manifest against your release records. `application/x-executable` identifies
a program and `application/x-app-state` labels a retirement marker.
The revision can increase even when a rollback restores a previous
manifest. Inspection does not authenticate releases or verify guest admission.

### Update an independent app

For a single independent app use
[`--install-app`](../boot/harness.md#install-a-named-application). Its
`@app=<path>` installer directive checks the exact template selection and
[stock service compatibility](../../architecture/distribution/installation.md#checking-a-named-desktop-app).
A dash requires absence. Ordinary profile triples have different rules
for preserving private selections during distribution upgrades. The
low-level volume CLI expects a prevalidated executable.

To remove a top-level named application from the launcher, supply
`@retire` in place of the source and the exact selected manifest, for example

```sh
volume-cli install "$image" 4096 33554432 desktop 0 Signal @retire "$previous"
```

Keep the new `STOCK_SELECTED` digest for reinstallation, together with the
CXE you want to restore. The installer preserves the app's children,
history and private overrides. This operation does not erase data.
Nested paths and the Desktop, Notes and Colors slots are excluded.

Run the installer offline with exclusive access to the image and a trusted
directory. [Backup and recovery](../../../tools/storage/installer/backup.omg)
use the BLAKE3 digest of the entire input file, including bytes outside the
volume. The siblings are `IMAGE.before-compact-<digest>.raw` for install,
`IMAGE.before-hierarchy-<digest>.raw` for hierarchy changes and
`IMAGE.before-realm-programs-<digest>.raw` for named program upgrades.
Keep enough room for a full image per generation. Old fixed-name copies
are left alone. A new or reused backup must be a singly linked regular
file with the expected length and digest. A mismatch stops the operation
before editing the image.

If publication or cold verification fails during install, the installer
attempts to restore the original file and checks the resulting length and
digest. Even a successful restoration returns failure for the install.
If recovery cannot be verified, retain the backup and check the image
before launching the guest. Keep the matching stock receipt with the disk.

For the store-backed Notes test, run
`volume-cli verify-stored-notes <seed-image> <guest-image> <offset> <bytes>`.
The seed is a separate copy taken after installing the two programs and before
boot. The [verifier](../../../tools/storage/installer/verify.omg) replays both notes' expected revisions in a private scratch
copy and compares every resulting record, including object history, parent
edges, allocator state and quota.
