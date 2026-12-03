# Bootstrap bitmap font (Omega)

Pure-Omega port of `source-rs/platform/libraries/bitmap-font`. Owns the
original hand-authored 5-by-7 pixel diagnostic font for printable ASCII
(`0x20..=0x7e`). Only the low 5 bits of each row byte are used; lowercase
shares uppercase shapes, and out-of-range inputs map to `'?'`.

Allocation-free with zero device, kernel, or distribution dependencies.
