# Input Service Decoders

Pure-Omega port of the PS/2 keyboard, PS/2 mouse, and VMware virtual absolute
pointer decoders from `source-rs/platform/services/input/`.

- `keyboard.omg`: translated Set-1 PS/2 scancode state machine (extended `0xe0` prefix, 5-byte `0xe1` Pause skip, held-key bitmask, press/repeat/release tracking, source-restart unmatched release mode).
- `mouse.omg`: 3-byte PS/2 mouse packet decoder with sync-bit alignment, overflow reset, 9-bit signed `dx`/`dy`, and button mask.
- `absolute.omg`: VMware virtual mouse packet validation and screen-coordinate scaling.
