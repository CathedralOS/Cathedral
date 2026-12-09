# Standardized Console Byte Streams Library

Pure-Omega userspace implementation of Cathedral's ratified console byte-stream
formality (`wiki/spec/execution/components_and_matrices.md#standardized-console-byte-streams`).

- `channel.omg`: Bounded 16-message FIFO modeling one unidirectional 8-word IPC
  byte-stream channel with independent writer/reader close states.
- `broker.omg`: Parent-side launch broker that allocates only the requested
  stream channels, serves `ACQUIRE(CONSOLE_STREAMS, part)` with single-take and
  per-part attachment enforcement, and drives parent-side read/write/close.
- `client.omg`: Child-side console acquisition and byte-stream adapter where
  granted parts connect to the parent's IPC channels while ungranted parts
  behave cleanly as EOF on read and discarded on write.
