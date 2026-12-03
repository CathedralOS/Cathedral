# Input Contracts & Decoders Hosted Verification Suite

Exercises:
- `source/platform/contracts/input` (`cathedral_input_contracts`): exhaustive physical-key `Event` wire codec round-trip + invalid vector rejection, and bounded UTF-8 `Description` 3-word codec with canonical NUL padding and control-char checks.
- `source/platform/services/input` (`cathedral_input_decoder`): all four Rust PS/2 Set-1 keyboard `Decoder` tests, PS/2 3-byte `Mouse` packet decoding/sign/overflow-reset tests, and VMware virtual mouse absolute coordinate scaling.

```bash
omega run --target linux_x86_64 tools/ports/input-service/build.omg
omega --build-dir /tmp/in_build --target linux_x86_64 tools/ports/input-service/build.omg
/tmp/in_build/omega-program
```
