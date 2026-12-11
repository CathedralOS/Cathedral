# ATA PIO LBA28 pure driver protocol (Omega)

Pure-Omega port of the protocol, phase-classification, IDENTIFY validation,
and LBA28 register-encoding logic from `source-rs/platform/drivers/ata-pio`.

- `status.omg`: bounded ATA status classification (`Ready`, `Wait`, `Failed`,
  `Timeout`) and per-operation polling deadlines.
- `identify.omg`: LBA28 + FLUSH CACHE capability checks, byte-swapped 20-byte
  `"CATHEDRAL-LAB-DATA  "` serial verification, and LBA28 sector range bounds.
- `command.omg`: overflow-checked LBA28 register encoding over
  `cathedral_block_device::validate_range` and `DISK_BATCH_SECTORS = 32`.

The runtime settles the selected device with four consecutive 8-bit reads
from the ATA alternate-status port. The dedicated disk read selector returns
the fourth byte. Kernels that reject the selector with INVALID_ARGUMENT use
the existing four scalar reads. The volume lab checks grant denial, byte-width
results and rejection of adjacent selectors and writes.
