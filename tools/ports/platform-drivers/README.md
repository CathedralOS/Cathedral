# Platform drivers and libraries hosted verification

Exercises the pure-Omega ports of:
- `source/platform/libraries/bitmap-font` (all 256 byte glyph bounds, `' '`, `'?'` fallback, `'A'`, lowercase aliasing, pixel bit extraction)
- `source/platform/libraries/block-device` (overflow-safe contiguous sector range validation)
- `source/platform/drivers/ata-pio` (phase status classification, IDENTIFY DEVICE parsing/validation, LBA28 command register encoding)

Run in both Psi and native Linux x86-64:

```sh
omega run --target linux_x86_64 tools/ports/platform-drivers/build.omg
omega build --target linux_x86_64 tools/ports/platform-drivers/build.omg
```
