//! Rectangles shared by snapshot validation, hosting clips and raster damage.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub struct Rect {
    pub x: u64,
    pub y: u64,
    pub w: u64,
    pub h: u64,
}
impl Rect {
    pub fn valid(self) -> bool {
        self.w != 0
            && self.h != 0
            && self.x.checked_add(self.w).is_some()
            && self.y.checked_add(self.h).is_some()
    }
    pub fn contains(self, x: u64, y: u64) -> bool {
        x >= self.x && y >= self.y && x - self.x < self.w && y - self.y < self.h
    }
    pub fn intersect(self, other: Self) -> Self {
        let x = self.x.max(other.x);
        let y = self.y.max(other.y);
        Self {
            x,
            y,
            w: (self.x + self.w).min(other.x + other.w).saturating_sub(x),
            h: (self.y + self.h).min(other.y + other.h).saturating_sub(y),
        }
    }
    pub fn intersects(self, other: Self) -> bool {
        self.valid()
            && other.valid()
            && self.x < other.x + other.w
            && other.x < self.x + self.w
            && self.y < other.y + other.h
            && other.y < self.y + self.h
    }
    pub fn union(self, other: Self) -> Self {
        if !self.valid() {
            return other;
        }
        if !other.valid() {
            return self;
        }
        let x = self.x.min(other.x);
        let y = self.y.min(other.y);
        Self {
            x,
            y,
            w: (self.x + self.w).max(other.x + other.w) - x,
            h: (self.y + self.h).max(other.y + other.h) - y,
        }
    }
}

/// Bounded disjoint damage list avoiding full-screen bounding-box blowup when
/// small updates land in opposite corners of the viewport.
pub const MAX_DAMAGE_RECTS: usize = 16;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct DamageList {
    rects: [Rect; MAX_DAMAGE_RECTS],
    count: usize,
}

impl DamageList {
    pub const fn empty() -> Self {
        Self {
            rects: [Rect {
                x: 0,
                y: 0,
                w: 0,
                h: 0,
            }; MAX_DAMAGE_RECTS],
            count: 0,
        }
    }

    pub fn is_empty(&self) -> bool {
        self.count == 0
    }

    pub fn as_slice(&self) -> &[Rect] {
        &self.rects[..self.count]
    }

    pub fn bounding_union(&self) -> Rect {
        let mut out = Rect::default();
        for &r in self.as_slice() {
            out = out.union(r);
        }
        out
    }

    pub fn push(&mut self, rect: Rect) {
        if !rect.valid() {
            return;
        }
        // Coalesce with an overlapping existing rect to keep the list compact.
        for existing in &mut self.rects[..self.count] {
            if existing.intersects(rect) {
                *existing = existing.union(rect);
                return;
            }
        }
        if self.count < MAX_DAMAGE_RECTS {
            self.rects[self.count] = rect;
            self.count += 1;
        } else {
            // Bounded overflow fallback: collapse to single bounding union.
            let mut merged = rect;
            for &r in &self.rects[..self.count] {
                merged = merged.union(r);
            }
            self.rects[0] = merged;
            self.count = 1;
        }
    }
}

impl Default for DamageList {
    fn default() -> Self {
        Self::empty()
    }
}

#[cfg(test)]
mod damage_tests {
    use super::*;

    #[test]
    fn opposite_corners_stay_disjoint_instead_of_full_screen_union() {
        let mut list = DamageList::empty();
        let top_left = Rect {
            x: 0,
            y: 0,
            w: 64,
            h: 24,
        };
        let bottom_right = Rect {
            x: 3776,
            y: 2136,
            w: 64,
            h: 24,
        };
        list.push(top_left);
        list.push(bottom_right);
        assert_eq!(list.as_slice(), &[top_left, bottom_right]);
        // Overlapping rect coalesces into existing entry.
        list.push(Rect {
            x: 32,
            y: 0,
            w: 48,
            h: 24,
        });
        assert_eq!(list.as_slice().len(), 2);
        assert_eq!(
            list.as_slice()[0],
            Rect {
                x: 0,
                y: 0,
                w: 80,
                h: 24
            }
        );
    }

    #[test]
    fn overflow_falls_back_to_exact_bounding_union() {
        let mut list = DamageList::empty();
        for i in 0..=MAX_DAMAGE_RECTS as u64 {
            list.push(Rect {
                x: i * 100,
                y: 0,
                w: 10,
                h: 10,
            });
        }
        assert_eq!(list.as_slice().len(), 1);
        assert_eq!(
            list.as_slice()[0],
            Rect {
                x: 0,
                y: 0,
                w: MAX_DAMAGE_RECTS as u64 * 100 + 10,
                h: 10
            }
        );
    }
}
