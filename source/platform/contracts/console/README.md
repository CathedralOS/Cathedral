# Console Byte-Stream Contract

Pure wire boundary for Cathedral's userspace console byte streams
(`wiki/spec/execution/components_and_matrices.md#standardized-console-byte-streams`).

Defines the three `CONSOLE_STREAMS` service parts (`PART_STDIN = 0`,
`PART_STDOUT = 1`, `PART_STDERR = 2`), per-stream launch attachment masks, and
the fixed 8-word (64-byte) unidirectional IPC message codec (`DATA`, `EOF`,
`CLOSED`, up to 48 payload bytes per message). This contract has zero reaches
and depends on no implementation.
