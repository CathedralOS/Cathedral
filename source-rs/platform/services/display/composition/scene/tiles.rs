//! Small retained matrix surfaces. Clipping/authority live in the matrix provider;
//! the compositor retains flattened primitives and uses its ordinary scanout.
use super::Rect;
#[derive(Clone, Copy, PartialEq, Eq)]
enum Paint {
    Solid(u32),
    Image(u64),
    Cursor(u32),
}
pub struct Tiles {
    entries:
        [Option<(Rect, Paint)>; cathedral_platform_contracts::display::composition::MATRIX_TILES],
}
impl Tiles {
    pub const fn empty() -> Self {
        Self {
            entries: [None; cathedral_platform_contracts::display::composition::MATRIX_TILES],
        }
    }
    pub fn set(&mut self, index: usize, rect: Rect, color: u32) -> Rect {
        self.replace(index, rect, Paint::Solid(color))
    }
    pub fn cursor(&mut self, index: usize, rect: Rect, color: u32) -> Rect {
        self.replace(index, rect, Paint::Cursor(color))
    }
    pub fn image(&mut self, index: usize, rect: Rect, stride: u64) -> Rect {
        // A new backing may have different pixels despite identical geometry.
        let old = self.entries[index].map_or(Rect::default(), |(r, _)| r);
        self.replace(index, rect, Paint::Image(stride));
        old.union(rect)
    }
    fn replace(&mut self, index: usize, rect: Rect, paint: Paint) -> Rect {
        let next = rect.valid().then_some((rect, paint));
        if self.entries[index] == next {
            return Rect::default();
        }
        let before = self.entries[index].map_or(Rect::default(), |(r, _)| r);
        self.entries[index] = next;
        before.union(rect)
    }
    pub fn paint_row(&self, x: u64, y: u64, row: &mut [u32]) {
        self.paint_images(
            x,
            y,
            row,
            &[&[]; cathedral_platform_contracts::display::composition::MATRIX_TILES],
        );
    }
    pub fn paint_images(
        &self,
        x: u64,
        y: u64,
        row: &mut [u32],
        images: &[&[u8]; cathedral_platform_contracts::display::composition::MATRIX_TILES],
    ) {
        // Matrices reserve disjoint contiguous stacking ranges for subtrees.
        for (index, entry) in self.entries.iter().enumerate() {
            let Some((rect, paint)) = *entry else {
                continue;
            };
            if let Paint::Image(stride) = paint
                && !cathedral_platform_contracts::display::composition::valid_image(
                    rect.w,
                    rect.h,
                    stride,
                    images[index].len(),
                )
            {
                continue;
            }
            if y < rect.y || y - rect.y >= rect.h {
                continue;
            }
            let start = x.max(rect.x);
            let end = x.saturating_add(row.len() as u64).min(rect.x + rect.w);
            if start >= end {
                continue;
            }
            let target = &mut row[(start - x) as usize..(end - x) as usize];
            match paint {
                Paint::Solid(color) => target.fill(color),
                Paint::Cursor(color) => {
                    let dy = y - rect.y;
                    for (i, pixel) in target.iter_mut().enumerate() {
                        let dx = start + i as u64 - rect.x;
                        // Fixed arrow: clipping never rescales or shifts its origin.
                        if (dy < 9 && dx <= dy / 2)
                            || ((9..12).contains(&dy) && (2..4).contains(&dx))
                        {
                            *pixel = color;
                        }
                    }
                }
                Paint::Image(stride) => {
                    let byte_start = ((y - rect.y) * stride + (start - rect.x)) as usize * 4;
                    let byte_end = byte_start + target.len() * 4;
                    if let Some(src) = images[index].get(byte_start..byte_end) {
                        for (dst, bytes) in target.iter_mut().zip(src.chunks_exact(4)) {
                            *dst = u32::from_le_bytes([bytes[0], bytes[1], bytes[2], bytes[3]])
                                & 0xffffff;
                        }
                    }
                }
            }
        }
    }
}

impl Default for Tiles {
    fn default() -> Self {
        Self::empty()
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn cursor_transparency_clipping_damage_and_occlusion() {
        let mut tiles = Tiles::empty();
        let full = Rect {
            x: 0,
            y: 0,
            w: 20,
            h: 20,
        };
        let cursor = Rect {
            x: 2,
            y: 3,
            w: 7,
            h: 12,
        };
        tiles.set(0, full, 9);
        assert_eq!(tiles.cursor(1, cursor, 4), cursor);
        assert_eq!(tiles.cursor(1, cursor, 4), Rect::default());
        let mut row = [0; 12];
        tiles.paint_row(0, 3, &mut row);
        assert_eq!(row, [9, 9, 4, 9, 9, 9, 9, 9, 9, 9, 9, 9]);
        tiles.paint_row(0, 11, &mut row);
        assert_eq!(row, [9, 9, 4, 4, 4, 4, 4, 9, 9, 9, 9, 9]);
        let clipped = Rect {
            w: 2,
            h: 3,
            ..cursor
        };
        assert_eq!(tiles.cursor(1, clipped, 4), cursor);
        tiles.paint_row(0, 5, &mut row);
        assert_eq!(row, [9, 9, 4, 4, 9, 9, 9, 9, 9, 9, 9, 9]);
        tiles.paint_row(0, 6, &mut row);
        assert_eq!(row, [9; 12]);
        tiles.set(2, clipped, 7);
        tiles.paint_row(0, 3, &mut row);
        assert_eq!(row, [9, 9, 7, 7, 9, 9, 9, 9, 9, 9, 9, 9]);
        tiles.set(2, Rect::default(), 0);
        assert_eq!(tiles.cursor(1, Rect::default(), 0), clipped);
        tiles.paint_row(0, 3, &mut row);
        assert_eq!(row, [9; 12]);
    }
    #[test]
    fn image_stride_clipping_z_order_and_invalid_backing() {
        let mut tiles = Tiles::default();
        let rect = Rect {
            x: 2,
            y: 3,
            w: 2,
            h: 2,
        };
        tiles.set(0, rect, 9);
        tiles.image(1, rect, 4);
        let mut pixels = [0u8; 24];
        for (i, pixel) in pixels.chunks_exact_mut(4).enumerate() {
            pixel.copy_from_slice(&(0xff000000u32 | i as u32).to_le_bytes());
        }
        let mut images =
            [&[][..]; cathedral_platform_contracts::display::composition::MATRIX_TILES];
        images[1] = &pixels;
        let mut row = [0; 6];
        tiles.paint_images(0, 4, &mut row, &images);
        assert_eq!(row, [0, 0, 4, 5, 0, 0]);
        tiles.set(
            2,
            Rect {
                x: 3,
                y: 4,
                w: 1,
                h: 1,
            },
            7,
        );
        tiles.paint_images(0, 4, &mut row, &images);
        assert_eq!(row, [0, 0, 4, 7, 0, 0]);
        tiles.image(1, rect, u64::MAX);
        tiles.paint_images(0, 4, &mut row, &images);
        assert_eq!(row, [0, 0, 9, 7, 0, 0]);
        tiles.image(1, rect, 4);
        images[1] = &pixels[..23];
        tiles.paint_images(0, 4, &mut row, &images);
        assert_eq!(row, [0, 0, 9, 7, 0, 0]);
    }
    #[test]
    fn sibling_z_order_and_removal_restore_underlying_subtree() {
        let mut tiles = Tiles::default();
        let rect = Rect {
            x: 2,
            y: 3,
            w: 4,
            h: 2,
        };
        tiles.set(5, rect, 1);
        tiles.set(8, rect, 2);
        let mut row = [0; 8];
        tiles.paint_row(0, 3, &mut row);
        assert_eq!(row, [0, 0, 2, 2, 2, 2, 0, 0]);
        assert_eq!(tiles.set(8, rect, 2), Rect::default());
        assert_eq!(tiles.set(8, Rect::default(), 0), rect);
        tiles.paint_row(0, 3, &mut row);
        assert_eq!(row, [0, 0, 1, 1, 1, 1, 0, 0]);
    }
}
