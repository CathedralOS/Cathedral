# Shared libraries

[Platform guide](index.md) · [Specification](../../spec/README.md)

## Matrix Bootstrap and Resource-Offer Library

[Source](../../../source/platform/libraries/bootstrap/)

Reusable platform library implementing the client and broker sides of
launch-established Matrix bootstrap and bounded resource offers:

- `connector.omg`: process-local `MatrixClient` singleton over
  `Kernel::matrix_connector`, unidirectional ring framing (`ring_init`,
  `ring_publish`, `ring_read_wait`), permanent close/revocation with no
  revival, explicit partial-acceptance cleanup (`accept_duplex_offer`), direct
  `SubsystemClient` calls without broker lookups, and parent-side `BrokerLink`.
- `offers.omg`: bounded zero-heap `OfferQueue` (`MAX_OFFERS = 8`) with
  `ST_QUEUE_FULL` overflow backpressure, offer-before-wait staging,
  `(recipient_slot, recipient_incarnation)` binding, foreign/stale/replay
  refusal, cancel-vs-accept settlement, and declared import ceiling resolution.

## Bootstrap bitmap font

[Source](../../../source/platform/libraries/bitmap-font/)

The library owns the
original hand-authored 5-by-7 pixel diagnostic font for printable ASCII
(`0x20..=0x7e`). Only the low 5 bits of each row byte are used; lowercase
shares uppercase shapes, and out-of-range inputs map to `'?'`.

Allocation-free with zero device, kernel, or distribution dependencies.

## BLAKE3 cryptographic hash

[Source](../../../source/platform/libraries/blake3/)

Allocation-free, pure-Omega implementation of the BLAKE3 256-bit hash
specification with streaming multi-chunk Merkle-tree hashing (`Hasher::init`,
`update_byte`, `update_slice`, `finalize`).

Used by `source/platform/libraries/storage-volume` (and future storage/layout
packages) to stay byte-for-byte compatible with the Rust reference OS's
`blake3`-authenticated envelopes and content manifests.

Storage page seals update the hash first with a domain string, then with the
4,064-byte page body. Once that prefix fills the buffered block, the hasher
compresses subsequent complete blocks directly from the input slice and
retains the last block for finalization. The volume CLI self-test checks
split-update digests at 128, 129, 1,024 and 2,065 bytes.

## Standardized Console Byte Streams Library

[Source](../../../source/platform/libraries/console-streams/)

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

## Content Layout

[Source](../../../source/platform/libraries/content-layout/)


Encodes content-addressed chunk and manifest records authenticated with
domain-separated BLAKE3 digests (`cathedral_blake3`). Hashes authenticate
records only; they are never application authority or object identities.

## Cathedral Scoped Self-Coordination Registry

[Source](../../../source/platform/libraries/coordination/)

Reusable bounded, zero-heap self-coordination registry for admitting Matrices
and scoped coordination brokers (`wiki/spec/communication/ipc.md`):

- Records authenticated child identity (`exec_digest`, namespace-scoped
  `loc_digest`, incarnation, and grant ceiling) solely at admission time.
- Enforces `{ executable_restriction, location_restriction, endpoint }` tuples:
  refuses unrestricted endpoints, rejects restriction downgrades, ignores
  caller-claimed identity bytes, and isolates identical paths across namespaces.
- Elects one atomic first participant (`Starting` -> `Ready`), refuses rival
  first registrations even across silence/timeout, queues bounded peer
  introductions, supports discovery revocation without tearing down existing
  connections, and retires registrations only on confirmed child death.

## MARKII Platform Render Commands & Thin Layout

[Source](../../../source/platform/libraries/render-commands/)

100% Pure Omega, ZII (Zero Is Initialization), zero-heap implementation of [Proposal 0003](../../proposals/0003_markii_platform_ui_and_compositor.md).

### Modules

- `commands.omg` — Flat 32-byte `CommandHeader`, 32-byte `RenderCommand` (`OP_FILL_RECT`, `OP_FILL_ROUNDED_RECT`, `OP_STROKE_RECT`, `OP_GLYPH_RUN`, `OP_IMAGE_BLIT`, `OP_PUSH_CLIP`, `OP_POP_CLIP`, `OP_CHILD_SURFACE`), 8-byte `GlyphInstance`, bounded `CommandBuffer`, and persistent 3-slot `SlotRing` (`Writable -> SealedRead -> Released`).
- `damage.omg` — Bounded 16-rect disjoint `DamageList` (coalesces overlapping rects; bounding-union fallback on overflow).
- `font_lut.omg` — Platform-owned packed 5×7 ASCII bitmap LUT (`u64` per glyph, zero runtime hex parsing, zero per-app font atlases).
- `image_table.omg` — Bounded 4-slot 64×64 sealed bitmap table (`ImageTable` / `ImageSlot`) for `OP_IMAGE_BLIT` raw bitmap blits into 64×64 L1D tiles.
- `atlas.omg` — Compositor-owned binary direct-indexed 8 KiB `GrayscaleAtlas` (`0..=255` linear coverage, O(1) ASCII slot lookup, zero base-90 decoding or `/ 15` divisions).
- `executor.omg` — L1D-resident 64×64 (`16 KiB`) tile-based command stream executor with zero-IDIV SWAR `blend_rgb`, 16× cache-line opaque span fills, pure-interior rounded-rect tile fast path, coarse glyph-run culling, `blit_image_into_tile`, `blit_atlas_glyph_into_tile`, and 16-level `ClipStack`.
- `layout.omg` — Optional, **widget-free** thin immediate-mode layout & command emitter (`LayoutCursor`, `take_column`, `take_row`, `split_left`/`split_right`, local `hit_test`, `emit_box`, `emit_rounded_box`, `emit_stroke`, `emit_ascii_label`).
- `verify-bench/` (`verify_and_bench.omg` + `build.omg`) — Native verification suite & 4K (3840×2160) PerfAware benchmark with Omega's full verified optimizer pipeline enabled (depends on `cathedral_render_commands`).
- `window-demo/` (`window_demo.omg` + `build.omg`) — Live 100% Pure-Omega native Win32 window demo (blits 36 animated frames of a 320×192 MARKII tiled scene at 2× into a 640×384 Win32 window, zero warnings, `exit 0`).

### Measured 4K (3840×2160) Performance (`windows_x86_64`, single scalar core, 5 reps)

Workload: 24 rounded bordered cards + 96 positioned glyphs across **10× 18%-dirty 4K drag frames + 1× full 4K frame (23.3M pixels total)**, DCE-verified (`2762843647026314824` / `3054307775946224792`):

| Move | Min / Avg / Max (ms) | Implied 18%-Dirty 4K Drag Frame | % of 4.167 ms (240 Hz) |
|---|---:|---:|---:|
| Baseline (8× span fill) | 65.44 / 68.10 / 77.27 | ~4.22 ms | 101.3% |
| Move 1 (16× cache-line span fill) | 64.62 / 66.79 / 71.01 | ~4.17 ms | 100.0% |
| Move 2 (unconditional AABB in dispatch — **reverted**) | 68.73 / 73.84 / 84.75 | ~4.43 ms | 106.4% |
| Move 3 (fast glyph-run coarse Y/X cull) | 52.71 / 54.23 / 58.04 | ~3.40 ms | 81.6% |
| **Move 4 (pure-interior rounded-rect tile fast path — RETAINED)** | **45.20** / 50.01 / 55.74 | **~2.92 ms (~343 FPS)** | **70.0%** |
