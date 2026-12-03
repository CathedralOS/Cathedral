# Kernel & Display Contracts Hosted Verification Suite

Exercises:
- `source/kernel/contracts` (`cathedral_kernel_contracts`): page-object slot spacing and bounds (`memory.omg`), framebuffer geometry validation, `DISPLAY_INFO` record encoding, and RGB/BGR pixel conversion (`framebuffer.omg`).
- `source/platform/contracts/display` (`cathedral_display_contracts`): six-word request codec, rectangle bounds, full text-packet validation (`display.omg`), retained-scene snapshot encoding and RGBX image bounds (`composition.omg`), packed 4-report `SourceBatch` and signed `Event` codecs (`pointer.omg`), and interaction/capture helpers.

```bash
omega run --target linux_x86_64 tools/ports/kernel-and-display-contracts/build.omg
omega --build-dir /tmp/kd_build --target linux_x86_64 tools/ports/kernel-and-display-contracts/build.omg
/tmp/kd_build/omega-program
```
