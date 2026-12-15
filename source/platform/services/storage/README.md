# Storage service

Start with the [native build](native/build.omg) and [process entry](process/main.omg).
The [server](process/server.omg) accepts [storage requests](../../contracts/storage/storage.omg)
from its clients. [Dispatch](process/dispatch.omg) routes them to [object operations](process/store_ops.omg),
[batching](process/batch.omg), [deletion](process/deletion.omg) and [watches](process/watch.omg).
[Collection](process/collection.omg) reclaims unreachable data.

Follow the [process dependencies](process/build.omg) for the
[engine](../../libraries/storage-engine/README.md), [volume](../../libraries/storage-volume/README.md)
and [ATA driver](../../drivers/ata-pio/README.md). The [client](../../libraries/user-runtime/storage/main.omg)
owns request encoding and deadlines.

[service.omg](service.omg) is the in-memory dispatcher for hosted checks.
The [probe build](native-probes/build.omg) enables the [fault gate](process/gate.omg)
and [startup probes](process/startup_probe.omg).
