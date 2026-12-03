# Input Service Decoders and Coordinators

Pure-Omega port of the PS/2 keyboard, PS/2 mouse, VMware virtual absolute
pointer decoders, and pure service coordinators from
`source-rs/platform/services/input/`:

- `keyboard.omg`: translated Set-1 PS/2 scancode state machine (extended `0xe0` prefix, 5-byte `0xe1` Pause skip, held-key bitmask, press/repeat/release tracking, source-restart unmatched release mode).
- `mouse.omg`: 3-byte PS/2 mouse packet decoder with sync-bit alignment, overflow reset, 9-bit signed `dx`/`dy`, and button mask.
- `absolute.omg`: VMware virtual mouse packet validation and screen-coordinate scaling.
- `readiness.omg`: startup control readiness (`HEALTH` -> idle, memory/unknown -> `[0xff, 0]`) and legacy physical-key request classification + poll step.
- `pointer_source.omg`: compositor physical pointer/key source coordinator (`SourceBatch` motion batching, edge/exit flushing, F4/F5/F6/F7 session actions, `KEYBOARD_LOST` reset, and reconnect held-key seeding).
- `matrix_source.omg`: matrix physical input source coordinator (attenuation probes, VMware absolute sample routing + error fallback, clamped relative PS/2 motion, and 8-word `POINTER_SOURCE`/`KEY_SOURCE` packet emission).
