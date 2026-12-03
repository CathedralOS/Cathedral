# ATA PIO LBA28 pure driver protocol (Omega)

Pure-Omega port of the protocol, phase-classification, IDENTIFY validation,
and LBA28 register-encoding logic from `source-rs/platform/drivers/ata-pio`.

- `status.omg`: bounded ATA status classification (`Ready`, `Wait`, `Failed`,
  `Timeout`) and per-operation polling deadlines.
- `identify.omg`: LBA28 + FLUSH CACHE capability checks, byte-swapped 20-byte
  `"CATHEDRAL-LAB-DATA  "` serial verification, and LBA28 sector range bounds.
- `command.omg`: overflow-checked LBA28 register encoding over
  `cathedral_block_device::validate_range` and `DISK_BATCH_SECTORS = 32`.
