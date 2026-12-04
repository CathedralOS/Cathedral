# Phase 4: Mounting the Object Store

> Crossing from raw disk reads into the content-addressed world: the superblock, the log that maps hashes to disk locations, and the root of the authority tree. Part of the [boot sequence](boot_sequence.md). Planned, not yet implemented.

Nearly everything on disk is content-addressed: you find an object by the hash of its bytes, and a directory is an object listing its children by hash ([filesystem](../design/part_4_storage/00_filesystem_as_database.md)). That creates a bootstrap cycle: to read anything you need the current root hash, which lives on the disk you cannot read yet. The superblock breaks the cycle.

## The superblock

At a fixed offset on the boot disk sits the superblock, encoded with the store's chosen layout and codec. It holds an era identity, `root_ref` (the hash of the current root object), and `log_head` (the end of the append-only log). Written as a ring of generation-numbered slots and updated atomically, it survives a crash mid-write. On mount, boot reads all slots and picks the highest valid generation. It is the only fixed-address structure in the store, playing the same role as a Git ref or a ZFS uberblock.

## A hash is not a location

`root_ref` is a hash, not a disk address. To read that object you need a `hash -> location` index, which comes from the **log**. Starting from `log_head`, the log records where every object was written, so replaying it rebuilds the index and lets boot resolve `root_ref`. The index is just a rebuilt cache, not the source of truth; a saved checkpoint lets boot replay only the log tail instead of the whole log.

## Reaching the live root

Resolving `root_ref` returns the root object at the top of the graph. Because superblock writes are batched, the superblock can lag slightly behind the log, and a crash may leave a half-written transaction. Boot replays the log forward from the superblock's position to the last committed transaction, bringing the live root up to date.

## The authority tree comes online

The root object holds the **realm registry**, the single node above every realm ([filesystem](../design/part_4_storage/00_filesystem_as_database.md)). The kernel takes authority over that registry — the root of all authority on the machine — bringing the system realm online. Capability enforcement from [phase 3](03_kernel_subsystems.md) now has its root, and the kernel can load component code from the system realm.

## Next

[Phase 5: Components and services](05_components_and_services.md).
