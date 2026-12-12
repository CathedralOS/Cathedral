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
the fourth byte, and the driver classifies that settled byte directly instead
of issuing a redundant status read and clock check when the phase is already
ready or failed. Kernels that reject the selector with INVALID_ARGUMENT use
the four scalar reads and return the fourth byte identically. The volume lab
checks grant denial, byte-width results and rejection of adjacent selectors
and writes.

## Deadline sampling

Initial settled-status checks classify at elapsed 0 without reading the clock;
only a `Wait` status anchors the clock and enters the retry loop. Each retry
poll reads the clock before reading the alternate-status register. If the
process loses the CPU after reading BSY, its next poll reads the clock and the
device again before reporting a timeout. Data phases still have a 50-tick
deadline and FLUSH CACHE has 250 ticks. Ready and device-error status keep
their existing precedence.

A matched q35/OVMF test limited the writeback disk to 80 write IOPS.
Both traced providers parked for 56 ticks immediately after a real BSY
sample during final WRITE completion. No disk status or clock value was
fabricated. The old polling order retired storage during the first user's
creation after 16 sectors written and zero flushes. With clock-first
sampling, the request wrote 136 sectors, flushed twice and returned to the
Matrix. All 43 fresh-boot desktop steps passed. The uninstrumented driver
also passed the 43-step fresh and 39-step cold workloads on the ordinary
disk. The host checked the guard sectors of both passing volumes.
