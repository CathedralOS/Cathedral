# Display Composition Service

Pure-Omega port of the pure composition policy in
`source-rs/platform/services/display/composition/`:

- `geometry.omg`: overflow-safe `Rect` operations and bounded disjoint `DamageList`.
- `labels.omg`: bounded 32-slot retained control labels rendered via `cathedral_bitmap_font`.
- `tiles.omg`: 64-slot retained matrix tiles (`Solid`, `Cursor`, `Image`) with exact damage and clipping.
- `scene.omg`: retained scene snapshot validator, clip-bounded pixel/hit queries, damage diffing, and span rasterizer.
- `hosting.omg`: 3-client fixed-stack-order parent/grant clip tree.
